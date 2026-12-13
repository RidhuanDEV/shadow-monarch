#!/usr/bin/env python3
"""Deterministic API Contract, RFC 9457, Pagination, Idempotency & Breaking-Diff Verifier (L0/L1 offline CLI).

Zero third-party dependencies (Python 3 stdlib only).
Validates:
  - RFC 9457 application/problem+json error envelopes & zero stack/SQL leaks (--check-problem-json)
  - OpenAPI 3.x contract hygiene: operationId, pagination bounds, Idempotency-Key, Deprecation/Sunset (--check-openapi-contract)
  - Backward-compatibility breaking-diff detection between v1 and v2 specs (--check-breaking-diff)
  - Built-in precision & recall self-test probes (--self-test)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

LEAK_PATTERNS = re.compile(
    r"(?:Traceback \(most recent call last\)|at\s+[A-Za-z0-9_$.]+\s+\([^)]+:\d+:\d+\)|"
    r"SELECT\s+.+\s+FROM\s+|SQLSTATE\[|psycopg2|PrismaClientKnownRequestError|pg_catalog)",
    re.IGNORECASE,
)


def check_problem_json(payload: dict[str, Any], *, project_problem_profile: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    wrapped = isinstance(payload.get("body"), dict) or "content_type" in payload or "http_status" in payload
    body = payload.get("body") if wrapped else payload
    if not isinstance(body, dict):
        return {"check": "problem_json", "passed": False, "errors": ["Body must be a JSON object."], "warnings": []}
    observed = payload.get("http_status") if wrapped else None
    if "content_type" in payload:
        if str(payload["content_type"]).split(";")[0].strip().lower() != "application/problem+json":
            errors.append("Unexpected Content-Type.")
    else:
        warnings.append("Content-Type not measured.")
    if observed is None:
        warnings.append("HTTP status not measured.")
    elif type(observed) is not int or not 100 <= observed <= 599 or body.get("status", observed) != observed:
        errors.append("Invalid or inconsistent HTTP status.")
    for field in ("type", "title", "instance", "detail"):
        if field in body and not isinstance(body[field], str):
            errors.append(f"Invalid string member {field}.")
    status = body.get("status")
    if "status" in body and (type(status) is not int or not 100 <= status <= 599):
        errors.append("Invalid problem status.")
    if project_problem_profile:
        if not body.get("type") or not body.get("title") or type(status) is not int or not 400 <= status <= 599:
            errors.append("project_problem_profile requires type, title and a 4xx/5xx status.")

    serialized = json.dumps(body)
    if LEAK_PATTERNS.search(serialized):
        errors.append("Internal stack trace or raw SQL/ORM error leaked inside API error response.")

    if "stack" in body or "stackTrace" in body:
        errors.append("Forbidden 'stack'/'stackTrace' field exposed in API error response.")

    if "instance" not in body and "requestId" not in body and "traceId" not in body:
        warnings.append("Include 'instance' or 'requestId'/'traceId' for log correlation.")

    return {"check": "problem_json", "profile": "project_problem_profile" if project_problem_profile else "member_types",
            "passed": len(errors) == 0, "errors": errors, "warnings": warnings}


METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


def resolve(spec: dict, value: object) -> dict:
    seen: set[str] = set()
    while isinstance(value, dict) and "$ref" in value:
        ref = value["$ref"]
        if len(value) != 1 or not isinstance(ref, str) or not ref.startswith("#/components/") or ref in seen:
            raise ValueError("Unsupported, cyclic or external reference")
        seen.add(ref)
        value = spec
        for token in ref[2:].split("/"):
            if not isinstance(value, dict):
                raise ValueError("Unsupported reference target")
            value = value.get(token.replace("~1", "/").replace("~0", "~"))
    if not isinstance(value, dict):
        raise ValueError("Unresolved reference or malformed object")
    return value


def required(value: dict) -> bool:
    flag = value.get("required", False)
    if type(flag) is not bool:
        raise ValueError("Invalid required flag")
    return flag


def parameters(spec: dict, item: dict, op: dict) -> dict[tuple[str, str], dict]:
    merged = {}
    for source in (item, op):
        seen = set()
        if not isinstance(source.get("parameters", []), list):
            raise ValueError("Invalid parameter collection")
        for param in source.get("parameters", []):
            param = resolve(spec, param)
            name, location = param.get("name"), param.get("in")
            if not isinstance(name, str) or not name.strip() or location not in ("query", "path", "cookie", "header"):
                raise ValueError("Invalid parameter")
            key = (location, name.lower() if location == "header" else name)
            if key in seen or (not required(param) and location == "path"):
                raise ValueError("Duplicate or optional path parameter")
            seen.add(key)
            merged[key] = param
    return merged


def check_openapi_contract(spec: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(spec, dict):
        return {"check": "openapi_contract", "passed": False, "errors": ["Expected object."], "warnings": []}
    openapi_ver = str(spec.get("openapi", ""))
    if not re.fullmatch(r"3\.[01]\.[0-9]+", openapi_ver):
        errors.append(f"Expected OpenAPI 3.0.x or 3.1.x specification (got '{openapi_ver}').")

    paths = spec.get("paths", {})
    if not isinstance(paths, dict) or len(paths) == 0:
        errors.append("OpenAPI spec must declare at least 1 path.")
        return {"check": "openapi_contract", "passed": False, "errors": errors, "warnings": warnings}

    seen_op_ids: set[str] = set()
    for path, path_item in paths.items():
        if not isinstance(path_item, dict) or "$ref" in path_item:
            errors.append(f"Unsupported path item {path}")
            continue
        for method, op in path_item.items():
            m = method.lower()
            if m not in METHODS:
                continue
            if not isinstance(op, dict):
                errors.append(f"Invalid {m} operation")
                continue

            op_id = op.get("operationId")
            if not isinstance(op_id, str) or not op_id.strip():
                errors.append(f"{m.upper()} {path}: missing 'operationId'.")
            elif op_id in seen_op_ids:
                errors.append(f"{m.upper()} {path}: duplicate operationId '{op_id}'.")
            else:
                seen_op_ids.add(op_id)

            try:
                params = parameters(spec, path_item, op)
            except ValueError as exc:
                errors.append(f"{m} {path}: {exc}")
                continue

            # Check bounded pagination on collection GET endpoints
            if m == "get" and op.get("x-collection", False):
                limit_param = params.get(("query", "limit")) or params.get(("query", "page_size"))
                if not limit_param:
                    errors.append(f"GET {path}: collection endpoint missing bounded 'limit'/'page_size' parameter.")
                else:
                    schema = limit_param.get("schema", {})
                    max_val = schema.get("maximum") if isinstance(schema, dict) else None
                    if type(max_val) is not int or not 1 <= max_val <= 100:
                        errors.append(f"GET {path}: pagination maximum must be explicitly bounded <= 100 (got {max_val!r}).")

            # Check Idempotency-Key on non-idempotent payment/order creation POST routes
            if op.get("x-requires-idempotency", False):
                if not required(params.get(("header", "idempotency-key"), {})):
                    errors.append(f"{m.upper()} {path}: missing required 'Idempotency-Key' header parameter.")

            # Check RFC 9745 Deprecation / Sunset metadata when deprecated: true
            if op.get("deprecated") is True:
                responses = op.get("responses", {})
                has_deprecation_header = False
                if isinstance(responses, dict):
                    for resp in responses.values():
                        if isinstance(resp, dict) and isinstance(resp.get("headers", {}), dict):
                            hdrs = {str(k).lower() for k in resp.get("headers", {}).keys()}
                            if "deprecation" in hdrs and "sunset" in hdrs:
                                has_deprecation_header = True
                if not has_deprecation_header:
                    errors.append(f"{m.upper()} {path}: deprecated operation must document RFC 9745 'Deprecation' and RFC 8594 'Sunset' headers.")

    if not seen_op_ids:
        errors.append("No supported named operation.")
    return {"check": "openapi_contract", "passed": len(errors) == 0, "errors": errors, "warnings": warnings}


def schema_shape(spec: dict, raw: object, depth: int = 0) -> dict:
    if depth > 24:
        raise ValueError("Recursive or too deep schema")
    node = resolve(spec, raw)
    supported = {"type", "description", "title", "example", "examples", "deprecated", "properties",
                 "required", "additionalProperties", "enum", "nullable", "items", "format"}
    if set(node) - supported:
        raise ValueError(f"Unsupported schema keywords: {sorted(set(node) - supported)}")
    kind = node.get("type", "object" if "properties" in node else None)
    nullable = node.get("nullable", False)
    if "nullable" in node and not spec["openapi"].startswith("3.0."):
        raise ValueError("Use a null union in OpenAPI 3.1")
    if isinstance(kind, list) and len(kind) == 2 and "null" in kind and spec["openapi"].startswith("3.1."):
        kind, nullable = next((x for x in kind if x != "null"), None), True
    extra = node.get("additionalProperties", True)
    if kind not in ("object", "array", "string", "number", "integer", "boolean") or type(nullable) is not bool or type(extra) is not bool:
        raise ValueError("Unsupported type, nullability or additionalProperties")
    properties, mandatory = node.get("properties", {}), node.get("required", [])
    if (not isinstance(properties, dict) or not isinstance(mandatory, list)
            or not all(isinstance(k, str) for k in mandatory) or not set(mandatory) <= properties.keys()
            or len(set(mandatory)) != len(mandatory)
            or kind != "object" and {"properties", "required", "additionalProperties"} & node.keys()
            or (kind == "array") != ("items" in node)):
        raise ValueError("Invalid object, required properties or array items")
    enum = node.get("enum")
    if "enum" in node:
        if not isinstance(enum, list) or not enum or any(isinstance(x, (dict, list)) for x in enum):
            raise ValueError("Unsupported enum")
        enum = {json.dumps(x, allow_nan=False) for x in enum}
    children = {"[]": node["items"]} if kind == "array" else properties
    return {"type": (kind, node.get("format")), "nullable": nullable, "extra": extra, "enum": enum,
            "mandatory": set(mandatory), "children": {k: schema_shape(spec, v, depth + 1) for k, v in children.items()}}


def operations(spec: dict) -> dict:
    if not re.fullmatch(r"3\.[01]\.[0-9]+", str(spec.get("openapi"))) or not isinstance(spec.get("paths"), dict):
        raise ValueError("Expected OpenAPI 3.0.x or 3.1.x paths")
    result = {}
    for path, item in spec["paths"].items():
        if not path.startswith("/") or not isinstance(item, dict) or "$ref" in item:
            raise ValueError("Unsupported path item")
        if any(k not in METHODS | {"description", "summary", "parameters", "servers"} and not k.startswith("x-")
               for k in item):
            raise ValueError("Unsupported path method")
        for method in sorted(METHODS & item.keys()):
            op = item[method]
            if not isinstance(op, dict) or not isinstance(op.get("responses"), dict) or not op["responses"]:
                raise ValueError("Missing operation responses")
            if "request_required_fields" in op or "response_fields" in op:
                raise ValueError("Synthetic operation summaries are unsupported")
            inputs, outputs = {}, {}
            for key, param in parameters(spec, item, op).items():
                inputs[key] = (required(param), schema_shape(spec, param.get("schema")))
            if "requestBody" in op:
                body = resolve(spec, op["requestBody"])
                if not body.get("content"):
                    raise ValueError("Missing request content")
                for media, detail in body["content"].items():
                    inputs[("body", media)] = (required(body), schema_shape(spec, detail.get("schema")))
            for code, raw in op["responses"].items():
                response = resolve(spec, raw)
                if not re.fullmatch(r"[1-5](?:[0-9]{2}|XX)|default", code):
                    raise ValueError("Unsupported response code")
                if "content" not in response:
                    outputs[(code, "")] = None
                elif not response["content"]:
                    raise ValueError("Empty response content")
                else:
                    for media, detail in response["content"].items():
                        outputs[(code, media)] = schema_shape(spec, detail.get("schema"))
            result[(path, method)] = (inputs, outputs)
    return result


def check_breaking_diff(old_spec: dict[str, Any], new_spec: dict[str, Any]) -> dict[str, Any]:
    breaking: list[str] = []
    additive: list[str] = []
    report = {"check": "breaking_diff", "breaking_changes": breaking, "additive_changes": additive,
              "versions": [s.get("openapi") if isinstance(s, dict) else None for s in (old_spec, new_spec)],
              "scope": "paths, methods, parameters, body, status, media, local refs, object/array/primitive, "
                       "required, enum, format, nullable, boolean additionalProperties",
              "not_measured": ["authentication", "response headers", "serialization", "runtime", "full OAS validity"]}

    def compare(left: dict, right: dict, label: str, request: bool) -> None:
        source, target = (left, right) if request else (right, left)
        if source["type"] != target["type"]:
            breaking.append(f"CHANGED_TYPE: {label}")
            return
        for flag in ("nullable", "extra"):
            if source[flag] and not target[flag]:
                breaking.append(f"INCOMPATIBLE_{flag.upper()}: {label}")
        if target["enum"] and (not source["enum"] or source["enum"] - target["enum"]):
            breaking.append(f"INCOMPATIBLE_ENUM: {label}")
        missing = target["mandatory"] - source["mandatory"]
        if missing and request:
            breaking.append(f"NEW_REQUIRED_REQUEST_FIELD: {label} {sorted(missing)}")
        elif missing & source["children"].keys():
            breaking.append(f"OPTIONAL_RESPONSE_FIELD: {label} {sorted(missing)}")
        before, after = left["children"], right["children"]
        for key in sorted(before.keys() - after.keys()):
            side = "REQUEST" if request else "RESPONSE"
            breaking.append(f"REMOVED_{side}_FIELD: {label}.{key}")
        for key in sorted(after.keys() - before.keys()):
            if not request and not left["extra"]:
                breaking.append(f"CLOSED_RESPONSE_FIELD: {label}.{key}")
            elif not request or key not in missing:
                additive.append(f"ADDITIVE_FIELD: {label}.{key}")
        for key in sorted(before.keys() & after.keys()):
            compare(before[key], after[key], f"{label}.{key}", request)

    try:
        old, new = operations(old_spec), operations(new_spec)
        if not old:
            raise ValueError("No baseline operations")
        for endpoint, (inputs, outputs) in old.items():
            path, method = endpoint
            label = f"{method.upper()} {path}"
            if endpoint not in new:
                kind = "REMOVED_OPERATION" if path in new_spec["paths"] else "REMOVED_PATH"
                breaking.append(f"{kind}: {label}")
                continue
            candidates, responses = new[endpoint]
            for key in sorted(inputs.keys() - candidates.keys()):
                breaking.append(f"REMOVED_INPUT: {label} {key}")
            for key, (mandatory, schema) in candidates.items():
                if mandatory and (key not in inputs or not inputs[key][0]):
                    if key[0] != "body" or not any(k[0] == "body" and v[0] for k, v in inputs.items()):
                        breaking.append(f"NEW_REQUIRED_INPUT: {label} {key}")
                if key in inputs:
                    compare(inputs[key][1], schema, f"{label} {key}", True)
            for key in sorted(outputs.keys() ^ responses.keys()):
                breaking.append(f"CHANGED_RESPONSE_VARIANT: {label} {key}")
            for key in sorted(outputs.keys() & responses.keys()):
                if outputs[key] is not None:
                    compare(outputs[key], responses[key], f"{label} {key}", False)
    except (ValueError, TypeError, AttributeError, KeyError, RecursionError) as exc:
        return {**report, "status": "INCOMPLETE", "passed": False, "errors": [str(exc)]}
    return {**report, "status": "FAIL" if breaking else "PASS", "passed": not breaking}


def example_contract(required_names: list[str], fields: list[str], path: str = "/orders") -> dict:
    def content(names: list[str], mandatory: list[str]) -> dict:
        properties = {name: {"type": "string"} for name in names}
        schema = {"type": "object", "properties": properties, "required": mandatory}
        return {"application/json": {"schema": schema}}

    op = {"requestBody": {"content": content(["sku", "tax_id"], required_names)},
          "responses": {"200": {"description": "OK", "content": content(fields, [])}}}
    return {"openapi": "3.1.0", "info": {"title": "Example", "version": "1"}, "paths": {path: {"post": op}}}


def run_self_test() -> dict[str, Any]:
    probes: list[tuple[str, bool]] = []

    # PRECISION-1: Clean RFC 9457 error response passes
    r1 = check_problem_json(
        {
            "content_type": "application/problem+json",
            "body": {
                "type": "https://api.example.com/problems/idempotency-conflict",
                "title": "Idempotency Key Payload Mismatch",
                "status": 422,
                "detail": "The Idempotency-Key was previously used with a different request payload.",
                "instance": "/api/v1/orders",
                "requestId": "req_01J9XYZ",
            },
        }
    )
    probes.append(("PRECISION-1: Clean RFC 9457 application/problem+json passes", r1["passed"] is True))

    # RECALL-1: Stack trace + SQL leak + wrong content-type rejected
    r2 = check_problem_json(
        {
            "content_type": "application/json",
            "body": {
                "status": 500,
                "detail": "PrismaClientKnownRequestError: SELECT * FROM users WHERE id = 1",
                "stack": "Error at handler (src/orders.ts:42:11)",
            },
        }
    )
    probes.append(("RECALL-1: Stack trace, SQL leak & wrong Content-Type rejected", r2["passed"] is False and len(r2["errors"]) >= 3))

    # PRECISION-2: Compliant OpenAPI 3.1 contract passes
    r3 = check_openapi_contract(
        {
            "openapi": "3.1.0",
            "paths": {
                "/api/v1/orders": {
                    "get": {
                        "operationId": "listOrders",
                        "x-collection": True,
                        "parameters": [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 50}}],
                    },
                    "post": {
                        "operationId": "createOrder",
                        "x-requires-idempotency": True,
                        "parameters": [{"name": "Idempotency-Key", "in": "header", "required": True}],
                    },
                },
                "/api/v1/legacy-orders": {
                    "get": {
                        "operationId": "listLegacyOrders",
                        "deprecated": True,
                        "responses": {"200": {"headers": {"Deprecation": {}, "Sunset": {}}}},
                    }
                },
            },
        }
    )
    probes.append(("PRECISION-2: Compliant OpenAPI 3.1 with bounded pagination, Idempotency-Key & Sunset passes", r3["passed"] is True))

    # RECALL-2: Missing Idempotency-Key, unbounded limit=500, missing Sunset on deprecated route rejected
    r4 = check_openapi_contract(
        {
            "openapi": "3.1.0",
            "paths": {
                "/api/v1/orders": {
                    "get": {
                        "operationId": "listOrders",
                        "x-collection": True,
                        "parameters": [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 500}}],
                    },
                    "post": {"operationId": "createOrder", "x-requires-idempotency": True, "parameters": []},
                },
                "/api/v1/legacy": {"get": {"deprecated": True, "responses": {"200": {}}}},
            },
        }
    )
    probes.append(("RECALL-2: Unbounded pagination, missing Idempotency-Key & missing Sunset rejected", r4["passed"] is False and len(r4["errors"]) >= 4))

    # PRECISION-3: Additive-only v1 -> v2 diff passes
    baseline = example_contract(["sku"], ["id", "status"])
    r5 = check_breaking_diff(baseline, example_contract(["sku"], ["id", "status", "currency"]))
    probes.append(("PRECISION-3: Additive-only evolution diff passes", r5["passed"] and len(r5["additive_changes"]) == 1))
    r6 = check_breaking_diff(baseline, example_contract(["sku", "tax_id"], ["id"]))
    probes.append(("RECALL-3: New required request and removed response fields", len(r6["breaking_changes"]) == 2))
    r7 = check_breaking_diff(baseline, example_contract(["sku"], ["id"], "/v2/orders"))
    probes.append(("RECALL-4: Removed endpoint path flagged as breaking", r7["passed"] is False and any("REMOVED_PATH" in b for b in r7["breaking_changes"])))

    passed = sum(1 for _, ok in probes if ok)
    return {
        "tool": "api_contract_verifier.py",
        "total_probes": len(probes),
        "passed": passed,
        "failed": len(probes) - passed,
        "all_passed": passed == len(probes),
        "results": [{"probe": n, "passed": ok} for n, ok in probes],
    }


def _load_json(path_str: str) -> dict[str, Any]:
    raw = json.loads(Path(path_str).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected JSON object in {path_str}")
    return raw


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline API Contract, RFC 9457 & Breaking-Diff Verifier")
    parser.add_argument("--project-problem-profile", action="store_true")
    parser.add_argument("--self-test", action="store_true", help="Run built-in precision & recall probes")
    parser.add_argument("--check-problem-json", metavar="PATH", help="Validate RFC 9457 error envelope JSON")
    parser.add_argument("--check-openapi-contract", metavar="PATH", help="Validate OpenAPI 3.x contract hygiene JSON")
    parser.add_argument("--check-breaking-diff", nargs=2, metavar=("OLD_PATH", "NEW_PATH"), help="Check breaking contract diff")
    args = parser.parse_args(argv)

    if args.self_test:
        res = run_self_test()
        print(json.dumps(res, indent=2))
        return 0 if res["all_passed"] else 1
    if args.check_problem_json:
        res = check_problem_json(_load_json(args.check_problem_json), project_problem_profile=args.project_problem_profile)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.check_openapi_contract:
        res = check_openapi_contract(_load_json(args.check_openapi_contract))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.check_breaking_diff:
        res = check_breaking_diff(_load_json(args.check_breaking_diff[0]), _load_json(args.check_breaking_diff[1]))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
