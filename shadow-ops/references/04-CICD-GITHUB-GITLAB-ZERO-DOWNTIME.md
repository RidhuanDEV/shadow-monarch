# 04 — CI/CD Pipelines (GitHub Actions & GitLab CI) with Zero-Downtime Rollback

Pair with [`vendor/OWASP_CI_CD_Security_Cheat_Sheet.md`](vendor/OWASP_CI_CD_Security_Cheat_Sheet.md) and [`vendor/OWASP_Secrets_Management_Cheat_Sheet.md`](vendor/OWASP_Secrets_Management_Cheat_Sheet.md).

---

## 1. Mandatory CI/CD Security & Reliability Gates

1. **Least-Privilege `permissions` Block**: Always set `permissions: contents: read` at the top of GitHub Actions workflows.
2. **Pin Third-Party Actions & Lockfiles**: Pin every action to a 40-character commit SHA with a version comment, and use `npm ci` / `pip install --require-hashes` / `composer install --no-dev --prefer-dist` and cache dependencies cleanly.
3. **Gate Order**: `Install -> Lint & Typecheck -> Unit & Integration Tests -> Security Audit -> Build and Push Image -> Deploy by Digest -> Post-Deploy Smoke Check -> Auto-Rollback on Failure`.
4. **Backward-Compatible DB Migrations**: Run expand-only migrations before switching application traffic so rolling back the container never breaks against the database schema.

---

## 2. GitHub Actions template: build once, promote the digest

The image is built and pushed once. Deploy and rollback only move between `@sha256:` digests, so the server never builds, pulls source or resets a checkout. Verify the action SHAs against upstream (`git ls-remote https://github.com/actions/checkout refs/tags/<version>`) before adopting or updating them.

```yaml
name: ci-cd

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

permissions: {}

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}

jobs:
  verify:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
        with:
          persist-credentials: false
      - uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020 # v4.4.0
        with:
          node-version: 22
          cache: npm
      - run: npm ci
      - run: npm run typecheck
      - run: npm run lint
      - run: npm test
      - run: npm audit --omit=dev --audit-level=high

  build:
    needs: verify
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    timeout-minutes: 20
    permissions:
      contents: read
      packages: write
    outputs:
      image: ${{ steps.push.outputs.image }}
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
        with:
          persist-credentials: false
      - id: push
        env:
          REGISTRY_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          set -euo pipefail
          name="ghcr.io/${GITHUB_REPOSITORY,,}/api"
          printf '%s' "$REGISTRY_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
          docker build --pull -t "$name:$GITHUB_SHA" .
          docker push "$name:$GITHUB_SHA"
          image="$(docker inspect --format '{{index .RepoDigests 0}}' "$name:$GITHUB_SHA")"
          [[ "$image" =~ @sha256:[0-9a-f]{64}$ ]]
          echo "image=$image" >> "$GITHUB_OUTPUT"

  deploy:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 15
    environment: production # add required reviewers: this is the L4 approval gate
    permissions: {}
    steps:
      - name: Deploy the digest
        env:
          SSH_PRIVATE_KEY: ${{ secrets.PROD_SSH_KEY }}
          SSH_KNOWN_HOSTS: ${{ secrets.PROD_SSH_KNOWN_HOSTS }} # verified out of band
          SSH_TARGET: ${{ secrets.PROD_SSH_TARGET }}
          IMAGE: ${{ needs.build.outputs.image }}
        run: |
          set -euo pipefail
          umask 077
          trap 'rm -f key known_hosts' EXIT
          printf '%s\n' "$SSH_PRIVATE_KEY" > key
          printf '%s\n' "$SSH_KNOWN_HOSTS" > known_hosts
          ssh -i key -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes \
            -o UserKnownHostsFile=known_hosts "$SSH_TARGET" "/srv/app/deploy.sh '$IMAGE'"
```

---

## 3. Server script: deploy by digest, roll back by digest

Install once as `/srv/app/deploy.sh`, owned by root. The deploy user needs a read-only registry login. Run expand-only migrations as a separate job before this step, so the previous image still works after a rollback.

```bash
#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/srv/app}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:3000/readyz}"
ATTEMPTS="${ATTEMPTS:-30}"
IMAGE="${1:-}"

if [[ ! "$IMAGE" =~ ^[a-z0-9.-]+(/[a-z0-9._-]+)+@sha256:[0-9a-f]{64}$ ]]; then
  echo "REFUSED: expected registry/name@sha256:<64 hex>" >&2
  exit 2
fi

cd "$APP_DIR"
mkdir .deploy.lock 2>/dev/null || { echo "REFUSED: another deploy holds .deploy.lock" >&2; exit 3; }
trap 'rmdir "$APP_DIR/.deploy.lock"' EXIT

activate() {
  API_IMAGE="$1" docker compose -f docker-compose.prod.yml pull api || return 1
  API_IMAGE="$1" docker compose -f docker-compose.prod.yml up -d --no-deps --no-build api || return 1
  for ((i = 0; i < ATTEMPTS; i++)); do
    curl -fsS --max-time 3 "$HEALTH_URL" >/dev/null && return 0
    sleep 2
  done
  return 1
}

PREVIOUS="$(cat .release-image 2>/dev/null || true)"
if activate "$IMAGE"; then
  printf '%s\n' "$IMAGE" > .release-image.new
  mv .release-image.new .release-image
  echo "DEPLOYED $IMAGE"
  exit 0
fi

echo "FAILED $IMAGE" >&2
if [[ -z "$PREVIOUS" ]]; then
  echo "NO_PREVIOUS_RELEASE: manual recovery needed" >&2
  exit 4
fi
if activate "$PREVIOUS"; then
  echo "ROLLED_BACK $PREVIOUS" >&2
  exit 1
fi
echo "ROLLBACK_FAILED $PREVIOUS: page the incident owner" >&2
exit 5
```

`.release-image` holds the last healthy digest. Export it as `API_IMAGE` for any manual `docker compose` command. If the host dies during a deploy, remove the stale `.deploy.lock` only after checking that no deploy is running.

## 4. Limits of this template

- **Not zero-downtime on its own.** `docker compose up` recreates the container, so requests fail for a few seconds. Real zero downtime needs two slots behind the proxy (start green, check `/readyz`, switch the upstream, drain blue) or a Kubernetes rolling update ([05](05-KUBERNETES-TERRAFORM-IAC.md)).
- **GitLab CI** is not templated. Keep the same stages: verify, build and push once, pass the digest as a `dotenv` artifact, then a protected `environment` with manual approval calls `deploy.sh`.
- SBOM, signing and provenance belong to `/shadow-supplychain`; canary and release gates to `/shadow-release`.
