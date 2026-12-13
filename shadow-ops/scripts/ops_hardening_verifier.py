#!/usr/bin/env python3
"""Deterministic DevOps & container hardening verifier for shadow-ops.

Audits Dockerfiles and docker-compose production manifests for the 7 Non-Negotiable Hardening Rules:
  - Compose: forbids 0.0.0.0/unqualified DB/Redis ports (5432/3306/6379/27017 bypassing ufw),
    forbids :latest tags, privileged:true, requires memory limits, log rotation (max-size/max-file),
    and healthcheck.
  - Dockerfile: forbids :latest base image, missing non-root USER (or final USER root/0),
    unverified curl|sh piping, and hardcoded ENV secrets/passwords.
Zero external dependencies (Python stdlib only).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

INTERNAL_DATA_PORTS = ("5432", "3306", "6379", "27017")
LONG_PORT_FIELD_RE = re.compile(r"""^(?:-\s+)?(target|published|host_ip)\s*:\s*["']?([^"'\s#]*)""")
LOOPBACK_HOST_IPS = {"127.0.0.1", "::1", "localhost"}


LATEST_IMAGE_RE = re.compile(r"^\s*FROM\s+(?:--\S+\s+)*\S+:latest(?:\s|$)", re.I | re.M)
CURL_PIPE_SH_RE = re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:ba)?sh\b", re.IGNORECASE)
HARDCODED_ENV_SECRET_RE = re.compile(
    r"^\s*ENV\s+[A-Z0-9_]*(?:PASSWORD|SECRET|API_KEY|PRIVATE_KEY|TOKEN)[A-Z0-9_]*\s*=\s*['\"]?[^\s$'\"][^\n]*$",
    re.IGNORECASE | re.MULTILINE,
)


def check_compose_text(yaml_text: str) -> list[dict[str, str]]:
    """Audit a docker-compose production YAML manifest for core hardening controls."""
    violations: list[dict[str, str]] = []
    if not isinstance(yaml_text, str) or not yaml_text.strip():
        return [{"code": "EMPTY_COMPOSE", "detail": "Compose content must be non-empty."}]

    try:
        model = json.loads(yaml_text) if yaml_text.lstrip().startswith("{") else _simple_model(yaml_text)
        services = model.get("services") if isinstance(model, dict) else None
        if not isinstance(services, dict) or not services or "include" in model:
            raise ValueError
    except ValueError:
        return [{"code": "INCOMPLETE_CONFIG", "detail": "Supply rendered Compose JSON."}]
    for name, service in services.items():
        if not isinstance(service, dict) or not name:
            violations.append({"code": "CONFIG_INVALID", "service": name, "detail": "Invalid service."})
            continue
        def issue(code, field):
            violations.append({"code": code, "service": name, "field": field, "profile": "effective",
                               "detail": f"Check {name}.{field} in rendered configuration."})
        if not (service.get("image") or service.get("build")):
            issue("CONFIG_INVALID", "image")
        if ("profiles" in service or "extends" in service
                or re.search(r"\$(?:\{|[A-Za-z_])", json.dumps(service).replace("$$", ""))):
            issue("INCOMPLETE_CONFIG", "environment")
        deps = service.get("depends_on", {})
        if not isinstance(deps, (list, dict)) or any(not isinstance(d, str) or d not in services for d in deps):
            issue("CONFIG_INVALID", "depends_on")
        def field(*keys):
            current = service
            for key in keys:
                current = current.get(key) if isinstance(current, dict) else None
            return current
        def positive(value):
            return bool(re.fullmatch(r"[1-9]\d*(?:[kKmMgG][bB]?)?", str(value)))
        if not positive(field("mem_limit") or field("deploy", "resources", "limits", "memory")):
            issue("MISSING_MEMORY_LIMIT", "mem_limit")
        if not (positive(field("logging", "options", "max-size"))
                and re.fullmatch(r"[1-9]\d*", str(field("logging", "options", "max-file")))):
            issue("MISSING_LOG_ROTATION", "logging.options")
        test = field("healthcheck", "test")
        if (field("healthcheck", "disable") or not test or not isinstance(test, (str, list))
                or (isinstance(test, str) and not test.strip())
                or (isinstance(test, list) and (len(test) < 2 or test[0] not in ("CMD", "CMD-SHELL")
                                              or any(not isinstance(v, str) or not v.strip() for v in test)))):
            issue("MISSING_HEALTHCHECK", "healthcheck.test")
        if str(field("image")).lower().endswith(":latest"):
            issue("FLOATING_LATEST_IMAGE", "image")
        if service.get("privileged", False) is not False:
            issue("PRIVILEGED_CONTAINER", "privileged")
        ports = service.get("ports", [])
        if not isinstance(ports, list):
            issue("INCOMPLETE_CONFIG", "ports")
            continue
        for port in ports:
            if isinstance(port, dict):
                if not port.get("published"):
                    continue
                host, target = port.get("host_ip"), str(port.get("target"))
            else:
                parts = str(port).split("/")[0].rsplit(":", 2)
                host, target = parts[0].strip("[]") if len(parts) == 3 else None, parts[-1]
            if not target.isdecimal():
                issue("INCOMPLETE_CONFIG", "ports")
            elif not isinstance(host, (str, type(None))):
                issue("INCOMPLETE_CONFIG", "ports")
            elif target in INTERNAL_DATA_PORTS and host not in LOOPBACK_HOST_IPS:
                issue("PUBLIC_INTERNAL_DB_PORT", "ports")
    return violations


def _simple_model(text):
    """Support only the bundled block-style fixtures. Render complex YAML upstream."""
    model = {}
    stack = [(-1, model)]
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        if "\t" in raw or line.startswith(("&", "*", "!", "<<")):
            raise ValueError
        while indent <= stack[-1][0] and not (line.startswith("- ") and indent == stack[-1][0]):
            stack.pop()
        parent = stack[-1][1]
        if line.startswith("- "):
            if not isinstance(parent, list):
                raise ValueError
            value = line[2:].strip()
            if LONG_PORT_FIELD_RE.match(value):
                entry = {}
                parent.append(entry)
                stack.append((indent + 1, entry))
                parent, line = entry, value
            else:
                parent.append(value.strip("'\""))
                continue
        key, sep, value = line.partition(":")
        if not sep or not isinstance(parent, dict) or key in parent or not re.fullmatch(r"[a-zA-Z0-9_.-]+", key):
            raise ValueError
        value = value.strip()
        if not value:
            parent[key] = [] if key in ("ports", "volumes", "security_opt", "cap_drop", "networks") and indent > 2 else {}
            stack.append((indent, parent[key]))
        elif value in ("true", "false"):
            parent[key] = value == "true"
        elif value.startswith("[") and key == "test":
            parent[key] = json.loads(value.replace("'", '"'))
        elif value.startswith(("[", "{", "&", "*", "!", "|", ">")):
            raise ValueError
        else:
            parent[key] = value.strip("'\"")
    return model


def check_dockerfile_text(dockerfile_text: str, target: str | None = None) -> list[dict[str, str]]:
    """Audit a Dockerfile for non-root USER, pinned base image, safe install, and zero hardcoded secrets."""
    violations: list[dict[str, str]] = []
    if not isinstance(dockerfile_text, str) or not dockerfile_text.strip():
        return [{"code": "EMPTY_DOCKERFILE", "detail": "Dockerfile content must be non-empty."}]

    if LATEST_IMAGE_RE.search(dockerfile_text):
        violations.append({
            "code": "FLOATING_LATEST_BASE_IMAGE",
            "detail": "Dockerfile uses floating `:latest` base image; pin explicit version + `@sha256:` digest.",
        })

    stages = {}
    stage = user = None
    for line in dockerfile_text.splitlines():
        words = line.split()
        if not words or words[0].startswith("#"):
            continue
        if words[0].upper() == "FROM":
            if stage:
                stages[stage] = user
            args = [w for w in words[1:] if not w.startswith("--")]
            if not args:
                return [{"code": "INCOMPLETE_CONFIG", "detail": "Missing base."}]
            stage = args[-1].lower() if len(args) == 3 and args[1].upper() == "AS" else str(len(stages))
            user = stages.get(args[0].lower())
        elif words[0].upper() == "USER":
            user = words[1].partition(":")[0].lower() if len(words) == 2 else None
        elif "<<" in line:
            violations.append({"code": "INCOMPLETE_CONFIG", "detail": "Inspect heredoc manually."})
    if stage:
        stages[stage] = user
    selected = target.lower() if target else stage
    user = stages.get(selected)
    if not user or not re.fullmatch(r"[a-z0-9_.-]+", user):
        violations.append({"code": "INCOMPLETE_CONFIG", "detail": f"Inspect image user for stage {selected}."})
    elif user == "root" or user.strip("0") == "":
        violations.append({"code": "CONTAINER_RUNS_AS_ROOT", "detail": f"Root USER in stage {selected}."})

    if CURL_PIPE_SH_RE.search(dockerfile_text):
        violations.append({
            "code": "UNVERIFIED_CURL_PIPE_SH",
            "detail": "Unverified `curl|sh` pipe inside Dockerfile bypasses checksum/signature verification.",
        })

    if HARDCODED_ENV_SECRET_RE.search(dockerfile_text):
        violations.append({
            "code": "HARDCODED_DOCKERFILE_SECRET",
            "detail": "Hardcoded secret/password detected in Dockerfile `ENV` instruction; inject secrets at runtime only.",
        })

    return violations


def run_self_test() -> dict[str, Any]:
    probes: list[tuple[str, bool]] = []

    good_compose = """
services:
  api:
    image: ghcr.io/org/api@sha256:abc123def456
    init: true
    mem_limit: 512m
    healthcheck:
      test: ["CMD", "curl", "-f", "http://127.0.0.1:3000/healthz"]
    logging:
      driver: json-file
      options:
        max-size: "20m"
        max-file: "5"
  db:
    image: postgres:16.4-alpine@sha256:999888777
    mem_limit: 512m
    logging:
      options:
        max-size: 10m
        max-file: 3
    healthcheck:
      test: ["CMD", "pg_isready"]
    ports:
      - "127.0.0.1:5432:5432"
"""
    probes.append(("PRECISION-1: Hardened Compose with 127.0.0.1 DB bind, mem_limit, log rotation & healthcheck passes", len(check_compose_text(good_compose)) == 0))

    bad_compose = """
services:
  api:
    image: ghcr.io/org/api:latest
    privileged: true
  db:
    image: postgres:16
    ports:
      - "5432:5432"
      - "0.0.0.0:6379:6379"
"""
    codes = {v["code"] for v in check_compose_text(bad_compose)}
    probes.append((
        "RECALL-1: Flags public 5432/6379 binds, :latest, privileged, missing mem/logs/healthcheck",
        {
            "PUBLIC_INTERNAL_DB_PORT",
            "FLOATING_LATEST_IMAGE",
            "PRIVILEGED_CONTAINER",
            "MISSING_MEMORY_LIMIT",
            "MISSING_LOG_ROTATION",
            "MISSING_HEALTHCHECK",
        }.issubset(codes),
    ))

    good_dockerfile = """
FROM node:22.11-alpine@sha256:1234567890abcdef AS runner
WORKDIR /app
RUN addgroup -S app && adduser -S app -G app
COPY --chown=app:app dist ./dist
USER app
CMD ["node", "dist/server.js"]
"""
    probes.append(("PRECISION-2: Hardened non-root pinned Dockerfile passes", len(check_dockerfile_text(good_dockerfile)) == 0))

    bad_dockerfile = """
FROM node:latest
USER root
ENV DB_PASSWORD=supersecret_prod_pass
RUN curl -fsSL https://example.com/install.sh | bash
CMD ["node", "server.js"]
"""
    d_codes = {v["code"] for v in check_dockerfile_text(bad_dockerfile)}
    probes.append((
        "RECALL-2: Flags :latest base, root USER, curl|bash, and hardcoded ENV password",
        {
            "FLOATING_LATEST_BASE_IMAGE",
            "CONTAINER_RUNS_AS_ROOT",
            "UNVERIFIED_CURL_PIPE_SH",
            "HARDCODED_DOCKERFILE_SECRET",
        }.issubset(d_codes),
    ))

    # RECALL-3: Multi-stage Dockerfile ending back in USER root caught
    root_revert = "FROM node:22-alpine\nUSER app\nUSER root\nCMD ['node']"
    probes.append(("RECALL-3: Flags Dockerfile reverting final stage back to USER root", any(v["code"] == "CONTAINER_RUNS_AS_ROOT" for v in check_dockerfile_text(root_revert))))

    # PRECISION-3: Compose keeping DB strictly internal without any published host ports passes
    internal_compose = """
services:
  api:
    image: ghcr.io/org/api:v1.2.0
    deploy:
      resources:
        limits:
          memory: 512M
    healthcheck:
      test: ["CMD-SHELL", "exit 0"]
    logging:
      options:
        max-size: "10m"
        max-file: "3"
"""
    probes.append(("PRECISION-3: Internal-network Compose with deploy.resources.limits.memory passes", len(check_compose_text(internal_compose)) == 0))

    # BOUNDARY-1: Empty inputs rejected cleanly
    probes.append(("BOUNDARY-1: Rejects empty compose & Dockerfile inputs gracefully", len(check_compose_text("")) == 1 and len(check_dockerfile_text(" ")) == 1))

    passed = sum(1 for _, ok in probes if ok)
    return {
        "tool": "ops_hardening_verifier.py",
        "total_probes": len(probes),
        "passed": passed,
        "failed": len(probes) - passed,
        "all_passed": passed == len(probes),
        "results": [{"probe": name, "passed": ok} for name, ok in probes],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Dockerfiles and docker-compose manifests against production ops hardening rules.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in precision/recall falsification probes.")
    parser.add_argument("--check-compose", type=Path, help="Path to docker-compose.yml file.")
    parser.add_argument("--check-dockerfile", type=Path, help="Path to Dockerfile.")
    parser.add_argument("--target", help="Dockerfile build stage")
    args = parser.parse_args(argv)

    if args.self_test:
        report = run_self_test()
        print(json.dumps(report, indent=2))
        return 0 if report["all_passed"] else 1

    violations: list[dict[str, str]] = []
    checked = False
    if args.check_compose:
        checked = True
        violations.extend(check_compose_text(args.check_compose.read_text(encoding="utf-8")))
    if args.check_dockerfile:
        checked = True
        violations.extend(check_dockerfile_text(args.check_dockerfile.read_text(encoding="utf-8"), args.target))

    if not checked:
        parser.print_help()
        return 2

    output = {"status": "PASS" if not violations else "FAIL", "violation_count": len(violations), "violations": violations}
    print(json.dumps(output, indent=2))
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
