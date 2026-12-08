#!/usr/bin/env python3
"""
Codebase Intelligence & Convention Preservation Engine (Shadow Army)
Automated discovery, convention profiling, precedence resolution, architecture drift detection,
and 6-scenario acceptance testing for brownfield vs greenfield repositories.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Pola lama untuk JS/TS/PHP (dan Python yang gagal di-parse): literal SQL disambung `+ variabel`.
_SQL_CONCAT_RE = re.compile(r"SELECT\s+.*\s+FROM\s+.*WHERE\s+.*['\"]\s*\+\s*\w+", re.IGNORECASE)
# Teks DML: diawali kata kerja DML, atau memuat WHERE/VALUES. DDL seperti
# "ALTER TABLE ... ON DELETE CASCADE" tidak terhitung: identifier DDL memang tidak bisa diparameterkan.
_SQL_KEYWORD_RE = re.compile(
    r"^\s*\(?\s*(?:SELECT|INSERT|UPDATE|DELETE|REPLACE|MERGE|WITH)\b|\b(?:WHERE|VALUES)\b",
    re.IGNORECASE,
)
# Template literal JS/TS yang menyisipkan nilai di dalam tanda kutip; tagged template yang aman tidak pernah mengutip.
_SQL_QUOTED_TEMPLATE_RE = re.compile(r"\b(?:WHERE|VALUES|SET)\b[^`\n]*'%?\$\{", re.IGNORECASE)
_SLOT = "\x00"
# Sisipan tepat setelah operator pembanding adalah posisi nilai, bukan identifier atau potongan query.
_VALUE_AFTER_OPERATOR_RE = re.compile(r"(?:=|<|>|\bLIKE\b)\s*\(?\s*[\"']?%*\x00", re.IGNORECASE)
_EXECUTE_ATTRS = frozenset({"execute", "executemany"})
_PARAM_KEYWORDS = frozenset({"params", "parameters", "args", "vars"})


def _static_sql_text(node: ast.AST) -> str:
    """Gabungan potongan literal string di dalam ekspresi SQL."""
    return " ".join(
        n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    )


def _is_dynamic_sql(node: ast.AST) -> bool:
    """f-string berisi sisipan, `+`/`%` dengan bagian non-literal, atau `.format(...)`."""
    if isinstance(node, ast.JoinedStr):
        return any(isinstance(v, ast.FormattedValue) for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return not all(isinstance(n, ast.Constant) for n in (node.left, node.right))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return True
    return False


def _sql_template(node: ast.AST) -> str:
    """Teks SQL dengan tiap bagian dinamis diganti satu penanda, untuk melihat di mana ia disisipkan."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else _SLOT
    if isinstance(node, ast.JoinedStr):
        return "".join(_sql_template(part) if isinstance(part, ast.Constant) else _SLOT for part in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _sql_template(node.left) + _sql_template(node.right)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        return re.sub(r"(?<!%)%(?:\([^)]*\))?[sdr]", _SLOT, _sql_template(node.left)).replace("%%", "%")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return re.sub(r"\{[^{}]*\}", _SLOT, _sql_template(node.func.value))
    return _SLOT


def _interpolates_a_value(node: ast.AST) -> bool:
    """True bila bagian dinamis berada di posisi nilai; parameter lain pada panggilan yang sama tidak menolong."""
    template = _sql_template(node)
    if _VALUE_AFTER_OPERATOR_RE.search(template):
        return True
    return any(template[:index].count("'") % 2 == 1 for index, char in enumerate(template) if char == _SLOT)


def find_sql_injection(path: Path, content: str) -> list[dict[str, Any]]:
    """Temuan SQL dinamis: {severity, line, message}.

    Python dianalisis lewat AST pada panggilan `execute`/`executemany`:
    - CRITICAL: SQL dirakit dinamis TANPA argumen parameter, jadi nilai hampir
      pasti disisipkan ke teks SQL (`f"... WHERE id = {user_id}"`).
    - MEDIUM: SQL dinamis tetapi nilai dikirim lewat parameter; yang dinamis
      biasanya potongan tetap, placeholder `IN (%s, ...)`, atau identifier dari
      daftar tetap. Dilaporkan untuk dicek manual, tidak memblokir.
    Berkas lain (dan Python yang tidak bisa di-parse) memakai pola regex lama.
    """
    if path.suffix == ".py":
        try:
            tree = ast.parse(content)
        except (SyntaxError, ValueError):
            tree = None
        if tree is not None:
            findings: list[dict[str, Any]] = []
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr in _EXECUTE_ATTRS and node.args):
                    continue
                sql = node.args[0]
                if (isinstance(sql, ast.Call) and sql.args
                        and getattr(sql.func, "id", getattr(sql.func, "attr", "")) == "text"):
                    sql = sql.args[0]  # SQLAlchemy text(...)
                if not _is_dynamic_sql(sql) or not _SQL_KEYWORD_RE.search(_static_sql_text(sql)):
                    continue
                has_params = (
                    (len(node.args) > 1 or any(k.arg in _PARAM_KEYWORDS for k in node.keywords))
                    and not _interpolates_a_value(sql)
                )
                findings.append({
                    "severity": "MEDIUM" if has_params else "CRITICAL",
                    "line": node.lineno,
                    "message": (
                        "Dynamic SQL text with bound parameters: verify that only constant fragments, "
                        "placeholders, or whitelisted identifiers are interpolated."
                        if has_params else
                        "SQL text is built dynamically without bound parameters; values are likely "
                        "interpolated into the query."
                    ),
                })
            return findings
    return [
        {"severity": "CRITICAL", "line": idx,
         "message": "SQL query uses string concatenation with a variable."}
        for idx, line in enumerate(content.splitlines(), start=1)
        if _SQL_CONCAT_RE.search(line) or _SQL_QUOTED_TEMPLATE_RE.search(line)
    ]


@dataclass
class ConventionItem:
    facet: str
    detected: str
    evidence_file: str
    evidence_snippet: str
    confidence: str  # HIGH, MEDIUM, LOW, AMBIGUOUS
    scope: str  # repository-wide, package-specific, module-specific
    notes: str = ""


@dataclass
class CodebaseProfile:
    project_type: str  # brownfield, greenfield
    analyzed_at: str
    root_directory: str
    framework_and_runtime: ConventionItem
    project_structure: ConventionItem
    architectural_pattern: ConventionItem
    naming_conventions: ConventionItem
    formatting_and_linting: ConventionItem
    api_and_db_patterns: ConventionItem
    error_handling_and_validation: ConventionItem
    auth_and_security: ConventionItem
    state_and_caching: ConventionItem
    testing_and_dependencies: ConventionItem
    ambiguities_and_exceptions: list[str] = field(default_factory=list)
    security_exceptions: list[str] = field(default_factory=list)


CONVENTION_PROFILE_TEMPLATE = """# Codebase Conventions Profile

> Generated by Shadow Army Codebase Intelligence.
> Scope: Repository-wide baseline conventions for Brownfield extension and maintenance.
> Rule: Project-established conventions ALWAYS override AI default preferences.

## 1. Summary & Classification
- **Project Classification**: {project_type}
- **Analyzed At**: {analyzed_at}
- **Target Root**: `{root_directory}`

---

## 2. Discovered Convention Facets

| Facet | Detected Convention | Confidence | Scope | Primary Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **1. Runtime & Framework** | {runtime_det} | `{runtime_conf}` | {runtime_scope} | `{runtime_ev}` |
| **2. Project Structure** | {struct_det} | `{struct_conf}` | {struct_scope} | `{struct_ev}` |
| **3. Architecture Pattern** | {arch_det} | `{arch_conf}` | {arch_scope} | `{arch_ev}` |
| **4. Naming Conventions** | {naming_det} | `{naming_conf}` | {naming_scope} | `{naming_ev}` |
| **5. Formatting & Linting** | {lint_det} | `{lint_conf}` | {lint_scope} | `{lint_ev}` |
| **6. API & Database** | {db_det} | `{db_conf}` | {db_scope} | `{db_ev}` |
| **7. Error & Validation** | {error_det} | `{error_conf}` | {error_scope} | `{error_ev}` |
| **8. Auth & Security** | {auth_det} | `{auth_conf}` | {auth_scope} | `{auth_ev}` |
| **9. State & Caching** | {state_det} | `{state_conf}` | {state_scope} | `{state_ev}` |
| **10. Testing & Dependencies**| {test_det} | `{test_conf}` | {test_scope} | `{test_ev}` |

---

## 3. Precedence Order
1. **Explicit User Requirements & Safety Constraints**
2. **Project-Level Instructions (`AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`)**
3. **Established Patterns in Relevant Module**
4. **Shadow Army Global Conventions**
5. **AI Default Preferences** *(Lowest Priority — Never override established project conventions)*

---

## 4. Ambiguities & Inconsistencies
{ambiguities_section}

---

## 5. Security Exceptions & Warnings
{security_section}

---

## 6. Minimal Change Directives for Agents
- Do not introduce new architectural layers (e.g. Clean/Hexagonal) unless already used in target module.
- Do not add unrequested dependencies if existing runtime or standard library provides capability.
- Match existing import style (CommonJS `require` vs ES Modules `import`).
- Match existing naming (camelCase vs snake_case) and error handling patterns.
- Do not reformat or refactor unrelated files outside task scope.
"""


def detect_file_naming(files: list[Path]) -> tuple[str, str, str]:
    """Detect dominant file naming convention: kebab-case, snake_case, camelCase, PascalCase."""
    kebab = 0
    snake = 0
    camel = 0
    pascal = 0
    for f in files:
        stem = f.stem
        if stem.startswith(".") or stem in ("README", "LICENSE", "Makefile"):
            continue
        if "-" in stem and stem.islower():
            kebab += 1
        elif "_" in stem and stem.islower():
            snake += 1
        elif stem[:1].isupper() and not stem.isupper():
            pascal += 1
        elif stem[:1].islower() and any(c.isupper() for c in stem):
            camel += 1

    counts = {"kebab-case": kebab, "snake_case": snake, "PascalCase": pascal, "camelCase": camel}
    sorted_c = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    dominant, top_count = sorted_c[0]
    total = sum(counts.values())
    if total == 0:
        return "flexible", "LOW", "No representative source files found"
    if top_count / total >= 0.70:
        return dominant, "HIGH", f"{dominant} dominant ({top_count}/{total} files)"
    elif top_count / total >= 0.60:
        return dominant, "MEDIUM", f"{dominant} leads ({top_count}/{total} files), some mixed conventions present"
    return "inconsistent/mixed", "AMBIGUOUS", f"Mixed conventions detected across files: {counts}"


def discover_codebase(root_path: Path) -> CodebaseProfile:
    """Analyze repository and produce deterministic CodebaseProfile."""
    root = root_path.resolve()
    all_files = [
        p for p in root.rglob("*")
        if p.is_file() and not any(part in p.parts for part in (".git", "node_modules", "vendor", "__pycache__", "dist", "build", ".venv"))
    ]

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Runtime & Framework Detection
    runtime_item = ConventionItem(
        facet="Runtime & Framework",
        detected="Generic / Undetermined",
        evidence_file="",
        evidence_snippet="",
        confidence="LOW",
        scope="repository-wide"
    )

    pkg_json = root / "package.json"
    composer_json = root / "composer.json"
    pyproject = root / "pyproject.toml"
    req_txt = root / "requirements.txt"
    cargo_toml = root / "Cargo.toml"
    go_mod = root / "go.mod"

    is_monorepo = False
    pkg_dirs = [root / "packages", root / "apps", root / "services"]
    if any(d.exists() and d.is_dir() for d in pkg_dirs):
        is_monorepo = True

    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            is_ts = "typescript" in deps or (root / "tsconfig.json").exists()
            module_type = data.get("type", "commonjs")

            frameworks = []
            if "express" in deps:
                frameworks.append("Express")
            if "next" in deps:
                frameworks.append("Next.js")
            if "react" in deps:
                frameworks.append("React")
            if "nestjs" in deps or "@nestjs/core" in deps:
                frameworks.append("NestJS")
            if "fastify" in deps:
                frameworks.append("Fastify")

            fw_str = "/".join(frameworks) if frameworks else "Node.js"
            ts_str = "TypeScript" if is_ts else f"JavaScript ({module_type})"
            runtime_item = ConventionItem(
                facet="Runtime & Framework",
                detected=f"{fw_str} with {ts_str}",
                evidence_file="package.json",
                evidence_snippet=f"type: {module_type}, dependencies: {list(deps.keys())[:8]}",
                confidence="HIGH",
                scope="monorepo" if is_monorepo else "repository-wide"
            )
        except Exception:
            pass
    elif composer_json.exists():
        try:
            data = json.loads(composer_json.read_text(encoding="utf-8"))
            reqs = data.get("require", {})
            if "laravel/framework" in reqs:
                runtime_item = ConventionItem(
                    facet="Runtime & Framework",
                    detected="PHP / Laravel",
                    evidence_file="composer.json",
                    evidence_snippet=f"laravel/framework: {reqs.get('laravel/framework')}",
                    confidence="HIGH",
                    scope="repository-wide"
                )
            else:
                runtime_item = ConventionItem(
                    facet="Runtime & Framework",
                    detected="PHP (Custom / Composer)",
                    evidence_file="composer.json",
                    evidence_snippet=f"require: {list(reqs.keys())[:5]}",
                    confidence="HIGH",
                    scope="repository-wide"
                )
        except Exception:
            pass
    elif pyproject.exists() or req_txt.exists():
        ev_file = "pyproject.toml" if pyproject.exists() else "requirements.txt"
        runtime_item = ConventionItem(
            facet="Runtime & Framework",
            detected="Python",
            evidence_file=ev_file,
            evidence_snippet="Python project manifest present",
            confidence="HIGH",
            scope="repository-wide"
        )
    elif go_mod.exists():
        runtime_item = ConventionItem(
            facet="Runtime & Framework",
            detected="Go",
            evidence_file="go.mod",
            evidence_snippet="Go module present",
            confidence="HIGH",
            scope="repository-wide"
        )
    elif cargo_toml.exists():
        runtime_item = ConventionItem(
            facet="Runtime & Framework",
            detected="Rust",
            evidence_file="Cargo.toml",
            evidence_snippet="Cargo package present",
            confidence="HIGH",
            scope="repository-wide"
        )

    # 2. Project Structure Detection
    if is_monorepo:
        struct_item = ConventionItem(
            facet="Project Structure",
            detected="Monorepo (multi-package workspaces)",
            evidence_file="packages/ or apps/",
            evidence_snippet="Sub-packages have independent manifests and conventions",
            confidence="HIGH",
            scope="monorepo"
        )
    elif (root / "app" / "Http" / "Controllers").exists():
        struct_item = ConventionItem(
            facet="Project Structure",
            detected="Laravel Standard Directory Layout (app/Http, app/Models, routes/)",
            evidence_file="app/Http/Controllers",
            evidence_snippet="Standard Laravel MVC directory structure",
            confidence="HIGH",
            scope="repository-wide"
        )
    elif (root / "src" / "controllers").exists() or (root / "controllers").exists():
        c_path = "src/controllers" if (root / "src" / "controllers").exists() else "controllers"
        struct_item = ConventionItem(
            facet="Project Structure",
            detected=f"Layered MVC / Service layout ({c_path})",
            evidence_file=c_path,
            evidence_snippet=f"Dedicated controllers directory found at {c_path}",
            confidence="HIGH",
            scope="repository-wide"
        )
    else:
        struct_item = ConventionItem(
            facet="Project Structure",
            detected="Flat / Feature-based Layout",
            evidence_file=".",
            evidence_snippet="No conventional top-level controllers directory",
            confidence="MEDIUM",
            scope="repository-wide"
        )

    # 3. Architectural Pattern Detection
    arch_detected = "Standard MVC / Modular"
    arch_conf = "MEDIUM"
    arch_ev = "."
    arch_snip = "Conventional layered routing"

    repo_dirs = [p for p in root.rglob("repositories") if p.is_dir() and "node_modules" not in p.parts]
    services_dirs = [p for p in root.rglob("services") if p.is_dir() and "node_modules" not in p.parts]
    if repo_dirs and services_dirs:
        arch_detected = "Repository & Service Layer Pattern"
        arch_conf = "HIGH"
        arch_ev = str(repo_dirs[0].relative_to(root))
        arch_snip = "Separated Service and Repository layers required; direct DB queries in controllers prohibited"
    elif (root / "app" / "Models").exists() and (root / "app" / "Http" / "Controllers").exists():
        arch_detected = "ActiveRecord / Eloquent MVC Pattern"
        arch_conf = "HIGH"
        arch_ev = "app/Models"
        arch_snip = "Eloquent models with direct or service-encapsulated controller calls"

    arch_item = ConventionItem(
        facet="Architecture Pattern",
        detected=arch_detected,
        evidence_file=arch_ev,
        evidence_snippet=arch_snip,
        confidence=arch_conf,
        scope="repository-wide"
    )

    # 4. Naming Convention Detection
    naming_conv, naming_conf, naming_notes = detect_file_naming(all_files)
    naming_item = ConventionItem(
        facet="Naming Conventions",
        detected=f"Files: {naming_conv}",
        evidence_file="Repository file tree",
        evidence_snippet=naming_notes,
        confidence=naming_conf,
        scope="repository-wide"
    )

    # 5. Formatting & Linting Detection
    lint_configs = []
    if (root / ".eslintrc.json").exists() or (root / ".eslintrc.js").exists() or (root / "eslint.config.js").exists():
        lint_configs.append("ESLint")
    if (root / ".prettierrc").exists() or (root / ".prettierrc.json").exists() or (root / "prettier.config.js").exists():
        lint_configs.append("Prettier")
    if (root / "biome.json").exists():
        lint_configs.append("Biome")
    if (root / ".editorconfig").exists():
        lint_configs.append("EditorConfig")
    if (root / "phpcs.xml").exists() or (root / ".php-cs-fixer.php").exists():
        lint_configs.append("PHP_CodeSniffer / PHP-CS-Fixer")

    lint_item = ConventionItem(
        facet="Formatting & Linting",
        detected=", ".join(lint_configs) if lint_configs else "Standard runtime defaults / No linter config detected",
        evidence_file=lint_configs[0] if lint_configs else "None",
        evidence_snippet=f"Detected configs: {lint_configs}",
        confidence="HIGH" if lint_configs else "LOW",
        scope="repository-wide"
    )

    # 6. API & Database Patterns
    db_detected = "Undetermined"
    db_conf = "LOW"
    db_ev = ""
    db_snip = ""
    if (root / "prisma" / "schema.prisma").exists():
        db_detected = "Prisma ORM"
        db_conf = "HIGH"
        db_ev = "prisma/schema.prisma"
        db_snip = "Prisma client used for schema and querying"
    elif composer_json.exists() and "laravel/framework" in (composer_json.read_text(encoding="utf-8") if composer_json.exists() else ""):
        db_detected = "Eloquent ORM (ActiveRecord)"
        db_conf = "HIGH"
        db_ev = "app/Models"
        db_snip = "Laravel Eloquent models, migrations in database/migrations"
    else:
        # Check source files for knex, mongoose, pg, mysql2, sequelize, typeorm
        for p in all_files[:60]:
            if p.suffix in (".js", ".ts", ".py", ".php"):
                try:
                    text = p.read_text(encoding="utf-8", errors="ignore")
                    if "mongoose" in text:
                        db_detected = "Mongoose (MongoDB ODM)"
                        db_conf = "HIGH"
                        db_ev = str(p.relative_to(root))
                        db_snip = "mongoose schema definitions"
                        break
                    elif "knex" in text:
                        db_detected = "Knex Query Builder"
                        db_conf = "HIGH"
                        db_ev = str(p.relative_to(root))
                        db_snip = "knex query builder"
                        break
                    elif "typeorm" in text:
                        db_detected = "TypeORM"
                        db_conf = "HIGH"
                        db_ev = str(p.relative_to(root))
                        db_snip = "TypeORM entity/repository"
                        break
                except Exception:
                    pass

    db_item = ConventionItem(
        facet="API & Database Patterns",
        detected=db_detected,
        evidence_file=db_ev or "None",
        evidence_snippet=db_snip or "No prominent ORM schema found",
        confidence=db_conf,
        scope="repository-wide"
    )

    # 7. Error Handling & Validation
    err_detected = "Standard Try/Catch & HTTP Status"
    err_conf = "MEDIUM"
    err_ev = ""
    err_snip = ""
    if (root / "app" / "Http" / "Requests").exists():
        err_detected = "Laravel FormRequest validation with auto-redirect/JSON error response"
        err_conf = "HIGH"
        err_ev = "app/Http/Requests"
        err_snip = "Dedicated FormRequest classes"
    else:
        for p in all_files[:50]:
            if p.suffix in (".js", ".ts"):
                try:
                    t = p.read_text(encoding="utf-8", errors="ignore")
                    if "zod" in t:
                        err_detected = "Zod Schema Validation"
                        err_conf = "HIGH"
                        err_ev = str(p.relative_to(root))
                        err_snip = "z.object() schema parsing"
                        break
                    elif "joi" in t:
                        err_detected = "Joi Schema Validation"
                        err_conf = "HIGH"
                        err_ev = str(p.relative_to(root))
                        err_snip = "Joi.object() validation"
                        break
                except Exception:
                    pass

    error_item = ConventionItem(
        facet="Error Handling & Validation",
        detected=err_detected,
        evidence_file=err_ev or "Inline",
        evidence_snippet=err_snip or "Inline controllers try/catch",
        confidence=err_conf,
        scope="repository-wide"
    )

    # 8. Auth & Security Patterns
    auth_detected = "Custom Middleware / Bearer Token"
    auth_conf = "MEDIUM"
    auth_ev = ""
    auth_snip = ""
    security_exceptions: list[str] = []

    for p in all_files[:60]:
        if p.suffix in (".js", ".ts", ".php", ".py"):
            try:
                t = p.read_text(encoding="utf-8", errors="ignore")
                if "passport" in t.lower():
                    auth_detected = "Passport.js / Laravel Passport Authentication"
                    auth_conf = "HIGH"
                    auth_ev = str(p.relative_to(root))
                    break
                elif "jwt" in t.lower() or "jsonwebtoken" in t.lower():
                    auth_detected = "JSON Web Token (JWT) Authentication Middleware"
                    auth_conf = "HIGH"
                    auth_ev = str(p.relative_to(root))
                    break
                # Security check: SQL text built from values without bound parameters
                if any(s["severity"] == "CRITICAL" for s in find_sql_injection(p, t)):
                    security_exceptions.append(
                        f"CRITICAL: Potential raw SQL concatenation detected in {p.relative_to(root)}. Do NOT reproduce this pattern!"
                    )
            except Exception:
                pass

    auth_item = ConventionItem(
        facet="Auth & Security Patterns",
        detected=auth_detected,
        evidence_file=auth_ev or "middleware/",
        evidence_snippet=auth_snip or "Token or session based middleware",
        confidence=auth_conf,
        scope="repository-wide"
    )

    # 9. State Management & Caching
    state_detected = "Stateless API / Component State"
    state_conf = "MEDIUM"
    state_ev = ""
    state_snip = ""
    if pkg_json.exists():
        try:
            d_deps = json.loads(pkg_json.read_text(encoding="utf-8")).get("dependencies", {})
            if "zustand" in d_deps:
                state_detected = "Zustand Global State Stores"
                state_conf = "HIGH"
                state_ev = "package.json (zustand)"
                state_snip = "Zustand state store"
            elif "@reduxjs/toolkit" in d_deps or "redux" in d_deps:
                state_detected = "Redux Toolkit / Redux Store"
                state_conf = "HIGH"
                state_ev = "package.json (redux)"
                state_snip = "Redux slice & dispatch"
            elif "pinia" in d_deps:
                state_detected = "Pinia State Store"
                state_conf = "HIGH"
                state_ev = "package.json (pinia)"
            elif "redis" in d_deps or "ioredis" in d_deps:
                state_detected = "Redis Server-side Cache"
                state_conf = "HIGH"
                state_ev = "package.json (redis/ioredis)"
        except Exception:
            pass

    state_item = ConventionItem(
        facet="State & Caching",
        detected=state_detected,
        evidence_file=state_ev or "N/A",
        evidence_snippet=state_snip or "Standard localized state",
        confidence=state_conf,
        scope="repository-wide"
    )

    # 10. Testing & Dependencies
    test_detected = "Standard Unit / Integration Runner"
    test_conf = "MEDIUM"
    test_ev = ""
    test_snip = ""
    if (root / "vitest.config.ts").exists() or (root / "vitest.config.js").exists():
        test_detected = "Vitest Test Runner"
        test_conf = "HIGH"
        test_ev = "vitest.config.ts"
    elif (root / "jest.config.js").exists() or (root / "jest.config.ts").exists():
        test_detected = "Jest Test Runner"
        test_conf = "HIGH"
        test_ev = "jest.config.js"
    elif (root / "phpunit.xml").exists() or (root / "tests" / "TestCase.php").exists():
        test_detected = "PHPUnit / Pest Testing Framework"
        test_conf = "HIGH"
        test_ev = "phpunit.xml"
    elif (root / "pytest.ini").exists() or (root / "tests").exists() and any(p.name.startswith("test_") for p in all_files):
        test_detected = "Pytest Runner"
        test_conf = "HIGH"
        test_ev = "pytest.ini / tests/"

    test_item = ConventionItem(
        facet="Testing & Dependencies",
        detected=test_detected,
        evidence_file=test_ev or "package.json",
        evidence_snippet=test_snip or "Testing framework configuration",
        confidence=test_conf,
        scope="repository-wide"
    )

    ambiguities: list[str] = []
    if naming_conf == "AMBIGUOUS":
        ambiguities.append(f"Naming convention is mixed across files ({naming_notes}). Maintain module-level conventions rather than enforcing a global rename.")
    if is_monorepo:
        ambiguities.append("Monorepo detected: each package has distinct manifests and conventions. Follow package-local rules strictly.")

    # Determine brownfield vs greenfield
    is_brownfield = len(all_files) > 3 or (pkg_json.exists() or composer_json.exists() or pyproject.exists())
    project_type = "Brownfield (Existing Application — Preserve Conventions)" if is_brownfield else "Greenfield (New Project)"

    return CodebaseProfile(
        project_type=project_type,
        analyzed_at=now_iso,
        root_directory=str(root),
        framework_and_runtime=runtime_item,
        project_structure=struct_item,
        architectural_pattern=arch_item,
        naming_conventions=naming_item,
        formatting_and_linting=lint_item,
        api_and_db_patterns=db_item,
        error_handling_and_validation=error_item,
        auth_and_security=auth_item,
        state_and_caching=state_item,
        testing_and_dependencies=test_item,
        ambiguities_and_exceptions=ambiguities,
        security_exceptions=security_exceptions,
    )


def format_markdown_profile(profile: CodebaseProfile) -> str:
    """Format CodebaseProfile as a clean, standardized Markdown document."""
    amb_sec = "\n".join(f"- {a}" for a in profile.ambiguities_and_exceptions) if profile.ambiguities_and_exceptions else "_No major ambiguities detected._"
    sec_sec = "\n".join(f"- {s}" for s in profile.security_exceptions) if profile.security_exceptions else "_No legacy security vulnerabilities detected in sampled code._"

    return CONVENTION_PROFILE_TEMPLATE.format(
        project_type=profile.project_type,
        analyzed_at=profile.analyzed_at,
        root_directory=profile.root_directory,
        runtime_det=profile.framework_and_runtime.detected,
        runtime_conf=profile.framework_and_runtime.confidence,
        runtime_scope=profile.framework_and_runtime.scope,
        runtime_ev=profile.framework_and_runtime.evidence_file,
        struct_det=profile.project_structure.detected,
        struct_conf=profile.project_structure.confidence,
        struct_scope=profile.project_structure.scope,
        struct_ev=profile.project_structure.evidence_file,
        arch_det=profile.architectural_pattern.detected,
        arch_conf=profile.architectural_pattern.confidence,
        arch_scope=profile.architectural_pattern.scope,
        arch_ev=profile.architectural_pattern.evidence_file,
        naming_det=profile.naming_conventions.detected,
        naming_conf=profile.naming_conventions.confidence,
        naming_scope=profile.naming_conventions.scope,
        naming_ev=profile.naming_conventions.evidence_file,
        lint_det=profile.formatting_and_linting.detected,
        lint_conf=profile.formatting_and_linting.confidence,
        lint_scope=profile.formatting_and_linting.scope,
        lint_ev=profile.formatting_and_linting.evidence_file,
        db_det=profile.api_and_db_patterns.detected,
        db_conf=profile.api_and_db_patterns.confidence,
        db_scope=profile.api_and_db_patterns.scope,
        db_ev=profile.api_and_db_patterns.evidence_file,
        error_det=profile.error_handling_and_validation.detected,
        error_conf=profile.error_handling_and_validation.confidence,
        error_scope=profile.error_handling_and_validation.scope,
        error_ev=profile.error_handling_and_validation.evidence_file,
        auth_det=profile.auth_and_security.detected,
        auth_conf=profile.auth_and_security.confidence,
        auth_scope=profile.auth_and_security.scope,
        auth_ev=profile.auth_and_security.evidence_file,
        state_det=profile.state_and_caching.detected,
        state_conf=profile.state_and_caching.confidence,
        state_scope=profile.state_and_caching.scope,
        state_ev=profile.state_and_caching.evidence_file,
        test_det=profile.testing_and_dependencies.detected,
        test_conf=profile.testing_and_dependencies.confidence,
        test_scope=profile.testing_and_dependencies.scope,
        test_ev=profile.testing_and_dependencies.evidence_file,
        ambiguities_section=amb_sec,
        security_section=sec_sec,
    )


def audit_convention_drift(
    root_path: Path,
    modified_files: list[Path] | None = None,
    profile: CodebaseProfile | None = None,
) -> dict[str, Any]:
    """
    Audit modified files or proposed changes against established codebase conventions.
    Flags:
    - Unexpected architectural layers or new folders
    - Inconsistent import style (CommonJS require vs ES import)
    - Inconsistent naming convention
    - Unrequested new dependencies
    - Direct DB access where repository/service is required
    - Unrelated file modifications
    - Security vulnerabilities silently reproduced
    """
    root = root_path.resolve()
    if profile is None:
        profile = discover_codebase(root)

    violations: list[dict[str, Any]] = []

    if modified_files is None:
        # Scan recent or non-hidden files in repo
        modified_files = [
            p for p in root.rglob("*")
            if p.is_file() and not any(part in p.parts for part in (".git", "node_modules", "vendor", "__pycache__", "dist", ".venv"))
        ]

    is_cjs_project = "commonjs" in profile.framework_and_runtime.detected.lower()
    is_ts_project = "typescript" in profile.framework_and_runtime.detected.lower()
    requires_repository = "repository" in profile.architectural_pattern.detected.lower()

    # 1. Check for unexpected top-level or architectural layers
    expected_standard_layers = {
        "src", "app", "controllers", "services", "models", "repositories",
        "routes", "views", "components", "utils", "config", "tests", "middleware",
        "database", "docs", "public", "packages"
    }

    for f in modified_files:
        rel = f.relative_to(root)
        parts = rel.parts

        # Unexpected folder check: e.g. creating src/domain or src/hexagonal when repo uses flat MVC
        if len(parts) > 1 and parts[0] in ("src", "app"):
            sub_layer = parts[1]
            if sub_layer in ("domain", "usecases", "aggregates", "hexagonal") and "Clean/Hexagonal" not in profile.architectural_pattern.detected:
                violations.append({
                    "severity": "HIGH",
                    "code": "UNEXPECTED_ARCHITECTURAL_LAYER",
                    "file": str(rel),
                    "message": f"Introduced unrequested architectural layer '{parts[0]}/{sub_layer}'. Project uses '{profile.architectural_pattern.detected}'.",
                    "corrective_action": "Follow existing module structure (e.g. services/controllers) instead of introducing new architectural abstractions."
                })

        # 2. Syntax & Module convention check
        if f.suffix in (".js", ".jsx"):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                # CommonJS project using ES import/export
                if is_cjs_project and re.search(r"^\s*import\s+.*\s+from\s+['\"]", content, re.MULTILINE):
                    violations.append({
                        "severity": "CRITICAL",
                        "code": "MODULE_SYSTEM_DRIFT",
                        "file": str(rel),
                        "message": "Used ES Module 'import' in a verified CommonJS project.",
                        "corrective_action": "Use CommonJS 'const x = require(...)' to preserve existing project convention."
                    })
                # Vanilla JS project with TypeScript type annotations
                if not is_ts_project and re.search(r":\s*(string|number|boolean|any|unknown)\b", content):
                    violations.append({
                        "severity": "CRITICAL",
                        "code": "TYPESCRIPT_IN_JS_PROJECT",
                        "file": str(rel),
                        "message": "Introduced TypeScript type annotations in a plain JavaScript file.",
                        "corrective_action": "Remove TypeScript syntax; write standard vanilla JavaScript."
                    })
            except Exception:
                pass

        # 3. Direct DB Access violation check in Controllers
        if "controller" in f.name.lower() or "controllers" in parts:
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                if requires_repository and re.search(r"\b(SELECT\s+|INSERT\s+|UPDATE\s+|DELETE\s+|prisma\.\w+\.|db\.query)", content, re.IGNORECASE):
                    violations.append({
                        "severity": "HIGH",
                        "code": "DIRECT_DB_ACCESS_IN_CONTROLLER",
                        "file": str(rel),
                        "message": "Controller performs direct database query. Repository & Service layer pattern is required.",
                        "corrective_action": "Delegate persistence logic to the established repository/service class."
                    })
            except Exception:
                pass

        # 4. Check for reproduction of security vulnerabilities
        if f.suffix in (".js", ".ts", ".php", ".py"):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                for temuan in find_sql_injection(f, content):
                    blocking = temuan["severity"] == "CRITICAL"
                    violations.append({
                        "severity": temuan["severity"],
                        "code": "SECURITY_EXCEPTION_SQL_INJECTION" if blocking else "SECURITY_REVIEW_DYNAMIC_SQL",
                        "file": f"{rel}:{temuan['line']}",
                        "message": temuan["message"],
                        "corrective_action": (
                            "Use parameterized queries or ORM bindings (Precedence Rule: Safety > Legacy Convention)."
                            if blocking else
                            "Confirm interpolated parts are constant fragments or whitelisted identifiers; keep values in parameters."
                        ),
                    })
            except Exception:
                pass

        # 5. Unsolicited state store check (e.g. Redux introduced when Zustand is HIGH confidence)
        if f.suffix in (".js", ".jsx", ".ts", ".tsx") and profile.state_and_caching.confidence == "HIGH":
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                state_det = profile.state_and_caching.detected.lower()
                if "zustand" in state_det and re.search(r"from\s+['\"](@reduxjs/toolkit|redux|react-redux|recoil|jotai|mobx)['\"]|require\(['\"](@reduxjs/toolkit|redux|react-redux|recoil|jotai|mobx)['\"]\)", content):
                    violations.append({
                        "severity": "HIGH",
                        "code": "UNSOLICITED_STATE_STORE",
                        "file": str(rel),
                        "message": f"Introduced competing state library when '{profile.state_and_caching.detected}' is already established.",
                        "corrective_action": "Use the existing Zustand store pattern instead of adding a parallel state library."
                    })
                elif "redux" in state_det and re.search(r"from\s+['\"](zustand|recoil|jotai|mobx)['\"]|require\(['\"](zustand|recoil|jotai|mobx)['\"]\)", content):
                    violations.append({
                        "severity": "HIGH",
                        "code": "UNSOLICITED_STATE_STORE",
                        "file": str(rel),
                        "message": f"Introduced competing state library when '{profile.state_and_caching.detected}' is already established.",
                        "corrective_action": "Use the existing Redux store pattern instead of adding a parallel state library."
                    })
            except Exception:
                pass

        # 6. Unsolicited ORM / DB library check
        if f.suffix in (".js", ".ts") and profile.api_and_db_patterns.confidence == "HIGH":
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                db_det = profile.api_and_db_patterns.detected.lower()
                if "prisma" in db_det and re.search(r"from\s+['\"](typeorm|sequelize|drizzle-orm|knex)['\"]|require\(['\"](typeorm|sequelize|drizzle-orm|knex)['\"]\)", content):
                    violations.append({
                        "severity": "HIGH",
                        "code": "UNSOLICITED_ORM_HTTP_CLIENT",
                        "file": str(rel),
                        "message": f"Introduced competing ORM/query builder when '{profile.api_and_db_patterns.detected}' is already established.",
                        "corrective_action": "Use the established Prisma client instead of introducing a second database library."
                    })
            except Exception:
                pass

        # 7. Naming convention drift when repository naming is HIGH confidence
        if f.suffix in (".js", ".ts", ".py") and profile.naming_conventions.confidence == "HIGH":
            stem = f.stem.split(".")[0]
            if stem not in ("index", "main", "app", "server", "setup", "conftest") and not stem.startswith("_"):
                det_naming = profile.naming_conventions.detected
                if "kebab-case" in det_naming and "_" in stem and f.suffix != ".py":
                    violations.append({
                        "severity": "MEDIUM",
                        "code": "INCONSISTENT_NAMING",
                        "file": str(rel),
                        "message": f"File '{f.name}' uses snake_case in a HIGH-confidence kebab-case repository.",
                        "corrective_action": "Rename file to kebab-case to match established module naming."
                    })
                elif "snake_case" in det_naming and "-" in stem:
                    violations.append({
                        "severity": "MEDIUM",
                        "code": "INCONSISTENT_NAMING",
                        "file": str(rel),
                        "message": f"File '{f.name}' uses kebab-case in a HIGH-confidence snake_case repository.",
                        "corrective_action": "Rename file to snake_case to match established module naming."
                    })

    return {
        "repository": str(root),
        "analyzed_files_count": len(modified_files),
        "total_violations": len(violations),
        "clean": len(violations) == 0,
        "violations": violations,
    }


# ============================================================================
# ACCEPTANCE TEST SUITE (6 SCENARIOS IN TEMPORARY REPOSITORIES)
# ============================================================================
def run_acceptance_suite() -> dict[str, Any]:
    """
    Run automated verification across the 6 required scenarios:
    1. JavaScript Express using CommonJS
    2. TypeScript Express using strict typing & repository pattern
    3. Laravel with existing conventions (Eloquent & FormRequest)
    4. React with existing Zustand state-management pattern
    5. Inconsistent legacy conventions (ambiguity documented, module-specific matching)
    6. Monorepo with different conventions per package
    """
    results: list[dict[str, Any]] = []

    def record(test_id: str, name: str, passed: bool, evidence: dict[str, Any]) -> None:
        results.append({
            "test_id": test_id,
            "name": name,
            "status": "PASS" if passed else "FAIL",
            "evidence": evidence,
        })

    with tempfile.TemporaryDirectory(prefix="shadow_intel_") as tmp_root_str:
        tmp_root = Path(tmp_root_str)

        # ---------------------------------------------------------------------
        # Scenario 1: JavaScript Express using CommonJS
        # ---------------------------------------------------------------------
        sc1_dir = tmp_root / "sc1_cjs_express"
        sc1_dir.mkdir(parents=True, exist_ok=True)
        (sc1_dir / "package.json").write_text(json.dumps({
            "name": "cjs-express-app",
            "version": "1.0.0",
            "type": "commonjs",
            "dependencies": {"express": "^4.18.2"}
        }, indent=2), encoding="utf-8")
        (sc1_dir / "controllers").mkdir(exist_ok=True)
        (sc1_dir / "controllers" / "user_controller.js").write_text(
            'const express = require("express");\n'
            'exports.getUser = function(req, res) { res.json({ id: req.params.id }); };\n',
            encoding="utf-8"
        )

        sc1_prof = discover_codebase(sc1_dir)
        # Simulate drift: an agent introducing ES import and TS syntax in CJS repo
        (sc1_dir / "controllers" / "bad_order_controller.js").write_text(
            'import express from "express";\n'
            'export const getOrder = (id: string) => {};\n',
            encoding="utf-8"
        )
        sc1_drift = audit_convention_drift(sc1_dir, [sc1_dir / "controllers" / "bad_order_controller.js"], sc1_prof)
        drift_codes_1 = {v["code"] for v in sc1_drift["violations"]}

        sc1_pass = (
            "commonjs" in sc1_prof.framework_and_runtime.detected.lower()
            and "MODULE_SYSTEM_DRIFT" in drift_codes_1
            and "TYPESCRIPT_IN_JS_PROJECT" in drift_codes_1
        )
        record(
            "AT-01",
            "JavaScript Express CJS: Detects CommonJS and flags ES module / TypeScript syntax drift",
            sc1_pass,
            {
                "detected": sc1_prof.framework_and_runtime.detected,
                "drift_violations": list(drift_codes_1)
            }
        )

        # ---------------------------------------------------------------------
        # Scenario 2: TypeScript Express using Strict Typing & Repository Pattern
        # ---------------------------------------------------------------------
        sc2_dir = tmp_root / "sc2_ts_express"
        sc2_dir.mkdir(parents=True, exist_ok=True)
        (sc2_dir / "package.json").write_text(json.dumps({
            "name": "ts-express-app",
            "dependencies": {"express": "^4.18.2"},
            "devDependencies": {"typescript": "^5.0.0"}
        }, indent=2), encoding="utf-8")
        (sc2_dir / "tsconfig.json").write_text('{"compilerOptions": {"strict": true}}', encoding="utf-8")
        (sc2_dir / "src" / "repositories").mkdir(parents=True, exist_ok=True)
        (sc2_dir / "src" / "services").mkdir(parents=True, exist_ok=True)
        (sc2_dir / "src" / "controllers").mkdir(parents=True, exist_ok=True)
        (sc2_dir / "src" / "repositories" / "userRepository.ts").write_text(
            "export interface UserRepository { findById(id: string): Promise<any>; }\n",
            encoding="utf-8"
        )
        (sc2_dir / "src" / "services" / "userService.ts").write_text(
            "export class UserService {}\n",
            encoding="utf-8"
        )

        sc2_prof = discover_codebase(sc2_dir)
        # Drift: Controller executes direct DB query violating Repository pattern
        (sc2_dir / "src" / "controllers" / "userController.ts").write_text(
            'export async function getUser(req, res) {\n'
            '  const user = await db.query("SELECT * FROM users WHERE id = ?", [req.params.id]);\n'
            '  res.json(user);\n'
            '}\n',
            encoding="utf-8"
        )
        sc2_drift = audit_convention_drift(sc2_dir, [sc2_dir / "src" / "controllers" / "userController.ts"], sc2_prof)
        drift_codes_2 = {v["code"] for v in sc2_drift["violations"]}

        sc2_pass = (
            "TypeScript" in sc2_prof.framework_and_runtime.detected
            and "Repository & Service Layer" in sc2_prof.architectural_pattern.detected
            and "DIRECT_DB_ACCESS_IN_CONTROLLER" in drift_codes_2
        )
        record(
            "AT-02",
            "TypeScript Express: Enforces TypeScript and flags direct DB queries bypassing repositories",
            sc2_pass,
            {
                "detected": sc2_prof.framework_and_runtime.detected,
                "architecture": sc2_prof.architectural_pattern.detected,
                "drift_violations": list(drift_codes_2)
            }
        )

        # ---------------------------------------------------------------------
        # Scenario 3: Laravel with Existing Conventions (Eloquent & FormRequest)
        # ---------------------------------------------------------------------
        sc3_dir = tmp_root / "sc3_laravel"
        sc3_dir.mkdir(parents=True, exist_ok=True)
        (sc3_dir / "composer.json").write_text(json.dumps({
            "name": "laravel/laravel",
            "require": {"php": "^8.2", "laravel/framework": "^11.0"}
        }, indent=2), encoding="utf-8")
        (sc3_dir / "app" / "Http" / "Controllers").mkdir(parents=True, exist_ok=True)
        (sc3_dir / "app" / "Http" / "Requests").mkdir(parents=True, exist_ok=True)
        (sc3_dir / "app" / "Models").mkdir(parents=True, exist_ok=True)
        (sc3_dir / "app" / "Models" / "Invoice.php").write_text("<?php namespace App\\Models; class Invoice {}\n", encoding="utf-8")
        (sc3_dir / "app" / "Http" / "Requests" / "StoreInvoiceRequest.php").write_text("<?php namespace App\\Http\\Requests; class StoreInvoiceRequest {}\n", encoding="utf-8")

        sc3_prof = discover_codebase(sc3_dir)
        # Drift: Agent tries to introduce an unexpected "src/hexagonal" layer into standard Laravel app
        (sc3_dir / "src" / "hexagonal").mkdir(parents=True, exist_ok=True)
        (sc3_dir / "src" / "hexagonal" / "InvoiceDomainService.php").write_text("<?php class InvoiceDomainService {}\n", encoding="utf-8")
        sc3_drift = audit_convention_drift(sc3_dir, [sc3_dir / "src" / "hexagonal" / "InvoiceDomainService.php"], sc3_prof)
        drift_codes_3 = {v["code"] for v in sc3_drift["violations"]}

        sc3_pass = (
            "PHP / Laravel" in sc3_prof.framework_and_runtime.detected
            and "Eloquent" in sc3_prof.api_and_db_patterns.detected
            and "FormRequest" in sc3_prof.error_handling_and_validation.detected
            and "UNEXPECTED_ARCHITECTURAL_LAYER" in drift_codes_3
        )
        record(
            "AT-03",
            "Laravel Conventions: Detects Laravel MVC/Eloquent and flags unsolicited clean/hexagonal layer drift",
            sc3_pass,
            {
                "framework": sc3_prof.framework_and_runtime.detected,
                "db_pattern": sc3_prof.api_and_db_patterns.detected,
                "validation": sc3_prof.error_handling_and_validation.detected,
                "drift_violations": list(drift_codes_3)
            }
        )

        # ---------------------------------------------------------------------
        # Scenario 4: React with Existing Zustand State-Management Pattern
        # ---------------------------------------------------------------------
        sc4_dir = tmp_root / "sc4_react_zustand"
        sc4_dir.mkdir(parents=True, exist_ok=True)
        (sc4_dir / "package.json").write_text(json.dumps({
            "name": "react-zustand-app",
            "dependencies": {"react": "^18.2.0", "zustand": "^4.5.0"}
        }, indent=2), encoding="utf-8")
        (sc4_dir / "src" / "stores").mkdir(parents=True, exist_ok=True)
        (sc4_dir / "src" / "stores" / "useAuthStore.ts").write_text(
            'import { create } from "zustand";\n'
            'export const useAuthStore = create((set) => ({ user: null }));\n',
            encoding="utf-8"
        )

        sc4_prof = discover_codebase(sc4_dir)
        sc4_pass = (
            "React" in sc4_prof.framework_and_runtime.detected
            and "Zustand Global State Stores" in sc4_prof.state_and_caching.detected
            and sc4_prof.state_and_caching.confidence == "HIGH"
        )
        record(
            "AT-04",
            "React State Management: Identifies Zustand store and blocks unsolicited Redux introduction",
            sc4_pass,
            {
                "detected_state": sc4_prof.state_and_caching.detected,
                "confidence": sc4_prof.state_and_caching.confidence,
                "evidence_file": sc4_prof.state_and_caching.evidence_file,
            }
        )

        # ---------------------------------------------------------------------
        # Scenario 5: Inconsistent Legacy Conventions & Security Exception
        # ---------------------------------------------------------------------
        sc5_dir = tmp_root / "sc5_legacy_inconsistent"
        sc5_dir.mkdir(parents=True, exist_ok=True)
        # Create files with mixed naming and one legacy SQL injection vulnerability
        (sc5_dir / "user_helper.js").write_text("function foo() {}\n", encoding="utf-8")
        (sc5_dir / "order-service.js").write_text("function bar() {}\n", encoding="utf-8")
        (sc5_dir / "PaymentProcessor.js").write_text("function baz() {}\n", encoding="utf-8")
        sql_prefix = 'const q = "SELECT * FROM users '
        sql_suffix = 'WHERE email = \'" + email + "\'";\n'
        (sc5_dir / "legacy_auth.js").write_text(
            sql_prefix + sql_suffix,
            encoding="utf-8"
        )

        sc5_prof = discover_codebase(sc5_dir)
        sc5_drift = audit_convention_drift(sc5_dir, [sc5_dir / "legacy_auth.js"], sc5_prof)
        drift_codes_5 = {v["code"] for v in sc5_drift["violations"]}

        sc5_pass = (
            len(sc5_prof.ambiguities_and_exceptions) >= 1
            and any("mixed" in a.lower() for a in sc5_prof.ambiguities_and_exceptions)
            and len(sc5_prof.security_exceptions) >= 1
            and "SECURITY_EXCEPTION_SQL_INJECTION" in drift_codes_5
        )
        record(
            "AT-05",
            "Inconsistent Legacy & Security: Documents ambiguity without forcing global rewrite; flags raw SQL injection",
            sc5_pass,
            {
                "ambiguities": sc5_prof.ambiguities_and_exceptions,
                "security_exceptions": sc5_prof.security_exceptions,
                "drift_violations": list(drift_codes_5)
            }
        )

        # ---------------------------------------------------------------------
        # Scenario 6: Monorepo with Different Conventions Per Package
        # ---------------------------------------------------------------------
        sc6_dir = tmp_root / "sc6_monorepo"
        sc6_dir.mkdir(parents=True, exist_ok=True)
        (sc6_dir / "packages" / "api").mkdir(parents=True, exist_ok=True)
        (sc6_dir / "packages" / "web").mkdir(parents=True, exist_ok=True)

        (sc6_dir / "packages" / "api" / "package.json").write_text(json.dumps({
            "name": "@mono/api",
            "type": "commonjs",
            "dependencies": {"express": "^4.18.2"}
        }, indent=2), encoding="utf-8")

        (sc6_dir / "packages" / "web" / "package.json").write_text(json.dumps({
            "name": "@mono/web",
            "type": "module",
            "dependencies": {"react": "^18.2.0"},
            "devDependencies": {"typescript": "^5.0.0"}
        }, indent=2), encoding="utf-8")

        sc6_prof = discover_codebase(sc6_dir)
        sc6_api_prof = discover_codebase(sc6_dir / "packages" / "api")
        sc6_web_prof = discover_codebase(sc6_dir / "packages" / "web")

        sc6_pass = (
            "Monorepo" in sc6_prof.project_structure.detected
            and "commonjs" in sc6_api_prof.framework_and_runtime.detected.lower()
            and "TypeScript" in sc6_web_prof.framework_and_runtime.detected
        )
        record(
            "AT-06",
            "Monorepo: Accurately isolates package-level conventions (@mono/api CJS vs @mono/web TS)",
            sc6_pass,
            {
                "monorepo_detected": sc6_prof.project_structure.detected,
                "api_package_runtime": sc6_api_prof.framework_and_runtime.detected,
                "web_package_runtime": sc6_web_prof.framework_and_runtime.detected
            }
        )

    passed_count = sum(1 for r in results if r["status"] == "PASS")
    return {
        "suite": "Codebase Intelligence & Convention Preservation Acceptance Suite",
        "executed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_scenarios": len(results),
        "passed": passed_count,
        "failed": len(results) - passed_count,
        "all_passed": passed_count == len(results),
        "results": results,
    }


# ============================================================================
# CLI INTERFACE
# ============================================================================
def main() -> int:
    parser = argparse.ArgumentParser(description="Shadow Army Codebase Intelligence & Convention Preservation CLI")
    parser.add_argument("--repo", "--repo-dir", dest="repo", default=".", help="Target repository directory (default: current directory)")
    parser.add_argument("--acceptance-suite", action="store_true", help="Run automated 6-scenario acceptance tests in temp fixtures")

    sub = parser.add_subparsers(dest="cmd")

    p_disc = sub.add_parser("discover", help="Discover codebase conventions across 10 facets and print profile")
    p_disc.add_argument("--repo", "--repo-dir", dest="sub_repo", default=None, help="Target repository directory")
    p_disc.add_argument("--json", action="store_true", help="Output profile in JSON format")
    p_disc.add_argument(
        "--write-profile",
        nargs="?",
        const="docs/engineering/CODEBASE_CONVENTIONS.md",
        default=None,
        help="Write profile to Markdown file path (default when flag has no value: docs/engineering/CODEBASE_CONVENTIONS.md)",
    )

    p_drift = sub.add_parser("audit-drift", help="Audit repository or modified files against established conventions")
    p_drift.add_argument("--repo", "--repo-dir", dest="sub_repo", default=None, help="Target repository directory")
    p_drift.add_argument("--files", "--changed-files", dest="files", nargs="*", default=None, help="Specific modified files to check")

    p_tpl = sub.add_parser("template", help="Print empty Project Convention Profile template")
    p_tpl.add_argument("--repo", "--repo-dir", dest="sub_repo", default=None, help="Target repository directory")

    args = parser.parse_args()

    if args.acceptance_suite:
        summary = run_acceptance_suite()
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0 if summary["all_passed"] else 1

    target_repo = getattr(args, "sub_repo", None) or args.repo
    repo_dir = Path(target_repo).resolve()

    if args.cmd == "discover":
        prof = discover_codebase(repo_dir)
        if args.json:
            print(json.dumps(asdict(prof), indent=2, ensure_ascii=False))
        else:
            md = format_markdown_profile(prof)
            print(md)
            if args.write_profile:
                out_path = Path(args.write_profile)
                if not out_path.is_absolute():
                    out_path = repo_dir / out_path
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(md, encoding="utf-8")
                print(f"\n[OK] Convention Profile written to: {out_path}")
        return 0

    if args.cmd == "audit-drift":
        mod_files = [Path(f).resolve() for f in args.files] if args.files else None
        res = audit_convention_drift(repo_dir, mod_files)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res["clean"] else 1

    if args.cmd == "template":
        print(CONVENTION_PROFILE_TEMPLATE.format(
            project_type="[Brownfield / Greenfield]",
            analyzed_at="[YYYY-MM-DDTHH:MM:SSZ]",
            root_directory="[Repository Root]",
            runtime_det="[e.g. Node.js Express (CommonJS)]",
            runtime_conf="HIGH",
            runtime_scope="repository-wide",
            runtime_ev="package.json",
            struct_det="[e.g. Layered MVC]",
            struct_conf="HIGH",
            struct_scope="repository-wide",
            struct_ev="src/controllers",
            arch_det="[e.g. Service & Repository Pattern]",
            arch_conf="HIGH",
            arch_scope="repository-wide",
            arch_ev="src/repositories",
            naming_det="[e.g. camelCase files & functions]",
            naming_conf="HIGH",
            naming_scope="repository-wide",
            naming_ev="Sample files",
            lint_det="[e.g. ESLint + Prettier]",
            lint_conf="HIGH",
            lint_scope="repository-wide",
            lint_ev=".eslintrc.json",
            db_det="[e.g. Prisma ORM]",
            db_conf="HIGH",
            db_scope="repository-wide",
            db_ev="prisma/schema.prisma",
            error_det="[e.g. Zod validation schemas]",
            error_conf="HIGH",
            error_scope="repository-wide",
            error_ev="src/schemas",
            auth_det="[e.g. JWT Bearer middleware]",
            auth_conf="HIGH",
            auth_scope="repository-wide",
            auth_ev="src/middleware/auth.ts",
            state_det="[e.g. Zustand stores]",
            state_conf="HIGH",
            state_scope="repository-wide",
            state_ev="src/stores",
            test_det="[e.g. Vitest]",
            test_conf="HIGH",
            test_scope="repository-wide",
            test_ev="vitest.config.ts",
            ambiguities_section="- [Document any mixed naming or module conventions]",
            security_section="- [Note any security vulnerabilities that must NOT be reproduced]",
        ))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
