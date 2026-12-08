# 05 — Kubernetes (K8s), Helm & Terraform / OpenTofu Infrastructure-as-Code

Pair with [`vendor/OWASP_Kubernetes_Security_Cheat_Sheet.md`](vendor/OWASP_Kubernetes_Security_Cheat_Sheet.md).

---

## 1. Production Kubernetes Manifest Bundle (`Deployment` + `PDB` + `HPA` + `NetworkPolicy`)

Every production Kubernetes workload MUST define:
- Separate `startupProbe`, `livenessProbe` (process-only, NEVER querying external DB), and `readinessProbe` (checks DB/Redis readiness).
- `preStop` lifecycle hook (`sleep 5`) + `terminationGracePeriodSeconds: 30` so kube-proxy/Ingress drains in-flight requests before `SIGTERM`.
- Strict `securityContext` (`runAsNonRoot: true`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`).
- `PodDisruptionBudget` below the minimum replica count, and a `HorizontalPodAutoscaler` (leave `spec.replicas` out, the HPA owns it).
- Default-deny `NetworkPolicy` plus explicit ingress and egress. It only works when the cluster CNI enforces policies.
- Image pinned by `@sha256:` digest. Replace every `<...>` placeholder before applying.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-server
  namespace: prod
spec:
  revisionHistoryLimit: 5
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: api-server
  template:
    metadata:
      labels:
        app: api-server
    spec:
      automountServiceAccountToken: false
      terminationGracePeriodSeconds: 30
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        runAsGroup: 1000
        fsGroup: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: api
          image: registry.example.com/app/api@sha256:<64-hex-digest-from-ci>
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 3000
              name: http
          envFrom:
            - secretRef:
                name: api-env-secrets
          resources:
            requests:
              cpu: "250m"
              memory: "512Mi"
            limits:
              memory: "512Mi"
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          lifecycle:
            preStop:
              exec:
                command: ["/bin/sh", "-c", "sleep 5"]
          startupProbe:
            httpGet:
              path: /healthz
              port: http
            failureThreshold: 15
            periodSeconds: 2
          livenessProbe:
            httpGet:
              path: /healthz
              port: http
            periodSeconds: 15
            timeoutSeconds: 3
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /readyz
              port: http
            periodSeconds: 10
            timeoutSeconds: 3
            failureThreshold: 2
          volumeMounts:
            - name: tmp-dir
              mountPath: /tmp
      volumes:
        - name: tmp-dir
          emptyDir: {}
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: api-server-pdb
  namespace: prod
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: api-server
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: api-server
  namespace: prod
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: api-server
  minReplicas: 3
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: prod
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-server
  namespace: prod
spec:
  podSelector:
    matchLabels:
      app: api-server
  policyTypes: [Ingress, Egress]
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: <ingress-namespace>
      ports:
        - port: http
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - port: 53
          protocol: UDP
        - port: 53
          protocol: TCP
    - to:
        - ipBlock:
            cidr: <database-cidr>
      ports:
        - port: 5432
```

---

## 2. Terraform / OpenTofu Module Hygiene

- Always separate `versions.tf`, `variables.tf`, `main.tf`, and `outputs.tf`.
- Use remote state with locking and encryption, and set `prevent_destroy` on stateful databases and buckets.
- Review a saved plan, then apply exactly that plan. `apply` is `L4`; never use `-auto-approve` on shared environments.

```hcl
terraform {
  required_version = ">= 1.10"
  backend "s3" {
    bucket       = "<state-bucket>"
    key          = "prod/app.tfstate"
    region       = "<region>"
    encrypt      = true
    use_lockfile = true
  }
}
```

```bash
terraform plan -out=tfplan        # L0: check for replace/destroy before asking for approval
terraform show tfplan
terraform apply tfplan            # L4: only after explicit approval
```

Scope: this covers state, locking and the plan gate. Provider modules, Helm charts and drift automation are not templated here; use the official provider documentation for the installed version.
