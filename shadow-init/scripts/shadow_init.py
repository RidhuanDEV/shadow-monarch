#!/usr/bin/env python3
"""Write project rules, an optional Shadow Monarch block and missing docs/ for a repository (stdlib only).

    python shadow_init.py <project-dir> [--dry-run] [--json] [--update] [--only AGENTS.md] [--skip-docs]

Nothing already written is changed. AGENTS.md gets the project sections it lacks (Project Overview, Tech Stack,
Development Rules, Commands, Security, Documentation), inserted above the optional Shadow Monarch block, which is
added once. A section the file already has is left alone; the rules it is missing are printed as suggestions for the
agent to merge. CLAUDE.md imports AGENTS.md. Each docs/ file is created only when no file of that name exists.
--update also replaces the text between the block markers, after saving a copy beside the file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shadow-monarch" / "scripts"))
from atomic_publish import publish, snapshot

BEGIN = "<!-- BEGIN shadow-init (optional) -->"
END = "<!-- END shadow-init -->"
TARGETS = ("AGENTS.md", "CLAUDE.md")
DOCS = ("PRD.md", "SRS.md", "ARCHITECTURE.md", "ERD.md", "API.md", "SECURITY.md", "TESTING.md", "DEPLOYMENT.md")
TODO = "TODO(shadow-init)"
SKILL_DIR = Path(__file__).resolve().parents[1]
RULES_FILE = SKILL_DIR / "references" / "stack-rules.json"
DOC_TEMPLATES = SKILL_DIR / "templates" / "docs"
SNIPPETS = SKILL_DIR / "templates" / "snippets"
FENCES = {".ts": "ts", ".js": "js", ".py": "python", ".go": "go", ".rs": "rust", ".php": "php", ".java": "java",
          ".kt": "kotlin", ".cs": "csharp", ".dart": "dart"}
SKIP_DIRS = {"node_modules", "vendor", ".git", "dist", "build", "target", ".venv", "venv", "__pycache__", ".next", "references"}
ALWAYS = ("shadow-monarch", "shadow-quality", "shadow-git", "shadow-sec", "shadow-test")
CATEGORIES = ("Language", "Frontend", "Backend", "Mobile", "Database", "Data access", "Cache", "Queue", "Search",
              "Storage", "Integrations", "Testing", "Infrastructure", "CI/CD")

TS = "lang-TYPESCRIPT-NODE.md"
PY = "lang-PYTHON.md"
RS = "lang-RUST.md"
GO = "lang-GO.md"
JV = "lang-JAVA-KOTLIN.md"
# dependency or marker -> (label, category, skills, language guide)
JS_PACKAGES = {
    "react": ("React", "Frontend", ("shadow-frontend", "shadow-accessibility"), TS),
    "next": ("Next.js", "Frontend", ("shadow-frontend", "modern-web-guidance"), TS),
    "vue": ("Vue", "Frontend", ("shadow-frontend", "shadow-accessibility"), TS),
    "svelte": ("Svelte", "Frontend", ("shadow-frontend", "shadow-accessibility"), TS),
    "@inertiajs/react": ("Inertia", "Frontend", ("shadow-frontend",), TS),
    "@inertiajs/vue3": ("Inertia", "Frontend", ("shadow-frontend",), TS),
    "tailwindcss": ("Tailwind CSS", "Frontend", ("antislop-ui",), None),
    "express": ("Express", "Backend", ("shadow-api", "shadow-auth"), TS),
    "@nestjs/core": ("NestJS", "Backend", ("shadow-api", "shadow-auth"), TS),
    "hono": ("Hono", "Backend", ("shadow-api",), TS),
    "expo": ("Expo", "Mobile", ("shadow-mobile",), TS),
    "react-native": ("React Native", "Mobile", ("shadow-mobile",), TS),
    "prisma": ("Prisma", "Data access", ("shadow-db", "shadow-data"), None),
    "@prisma/client": ("Prisma", "Data access", ("shadow-db", "shadow-data"), None),
    "drizzle-orm": ("Drizzle", "Data access", ("shadow-db", "shadow-data"), None),
    "pg": ("PostgreSQL", "Database", ("shadow-db",), None),
    "mysql2": ("MySQL", "Database", ("shadow-db",), None),
    "mongoose": ("MongoDB", "Database", ("shadow-db",), None),
    "mongodb": ("MongoDB", "Database", ("shadow-db",), None),
    "ioredis": ("Redis", "Cache", ("shadow-cache",), None),
    "redis": ("Redis", "Cache", ("shadow-cache",), None),
    "bullmq": ("BullMQ", "Queue", ("shadow-concurrency",), None),
    "amqplib": ("RabbitMQ", "Queue", ("shadow-concurrency",), None),
    "kafkajs": ("Kafka", "Queue", ("shadow-concurrency",), None),
    "vitest": ("Vitest", "Testing", ("shadow-test",), None),
    "jest": ("Jest", "Testing", ("shadow-test",), None),
    "@playwright/test": ("Playwright", "Testing", ("shadow-browser", "shadow-test"), None),
    "stripe": ("Stripe", "Integrations", ("shadow-integrate",), None),
}
PHP_PACKAGES = {"laravel/framework": ("Laravel", "Backend", ("shadow-api", "shadow-auth", "shadow-db"), "lang-PHP-LARAVEL.md")}
PYTHON_PACKAGES = {
    "django": ("Django", "Backend", ("shadow-api", "shadow-db"), PY),
    "fastapi": ("FastAPI", "Backend", ("shadow-api", "shadow-db"), PY),
    "flask": ("Flask", "Backend", ("shadow-api",), PY),
    "sqlalchemy": ("SQLAlchemy", "Data access", ("shadow-db",), PY),
    "psycopg": ("PostgreSQL", "Database", ("shadow-db",), None),
    "psycopg2": ("PostgreSQL", "Database", ("shadow-db",), None),
    "psycopg2-binary": ("PostgreSQL", "Database", ("shadow-db",), None),
    "asyncpg": ("PostgreSQL", "Database", ("shadow-db",), None),
    "pymongo": ("MongoDB", "Database", ("shadow-db",), None),
    "redis": ("Redis", "Cache", ("shadow-cache",), None),
    "celery": ("Celery", "Queue", ("shadow-concurrency",), PY),
    "pytest": ("pytest", "Testing", ("shadow-test",), PY),
}
CARGO_CRATES = {
    "axum": ("Axum", "Backend", ("shadow-api",), RS),
    "actix-web": ("Actix Web", "Backend", ("shadow-api",), RS),
    "sqlx": ("SQLx", "Data access", ("shadow-db",), RS),
    "diesel": ("Diesel", "Data access", ("shadow-db",), RS),
    "sea-orm": ("SeaORM", "Data access", ("shadow-db",), RS),
    "redis": ("Redis", "Cache", ("shadow-cache",), None),
}
GO_MODULES = {
    "github.com/gin-gonic/gin": ("Gin", "Backend", ("shadow-api",), GO),
    "github.com/labstack/echo": ("Echo", "Backend", ("shadow-api",), GO),
    "github.com/gofiber/fiber": ("Fiber", "Backend", ("shadow-api",), GO),
    "github.com/go-chi/chi": ("chi", "Backend", ("shadow-api",), GO),
    "github.com/jackc/pgx": ("PostgreSQL", "Database", ("shadow-db",), None),
    "gorm.io/gorm": ("GORM", "Data access", ("shadow-db",), GO),
    "github.com/redis/go-redis": ("Redis", "Cache", ("shadow-cache",), None),
    "github.com/go-redis/redis": ("Redis", "Cache", ("shadow-cache",), None),
}
# container image name (last path part, no tag) -> component
COMPOSE_IMAGES = {
    "redis": ("Redis", "Cache", ("shadow-cache",), None),
    "valkey": ("Valkey", "Cache", ("shadow-cache",), None),
    "postgres": ("PostgreSQL", "Database", ("shadow-db",), None),
    "postgis": ("PostgreSQL", "Database", ("shadow-db",), None),
    "mysql": ("MySQL", "Database", ("shadow-db",), None),
    "mariadb": ("MariaDB", "Database", ("shadow-db",), None),
    "mongo": ("MongoDB", "Database", ("shadow-db",), None),
    "rabbitmq": ("RabbitMQ", "Queue", ("shadow-concurrency",), None),
    "kafka": ("Kafka", "Queue", ("shadow-concurrency",), None),
    "cp-kafka": ("Kafka", "Queue", ("shadow-concurrency",), None),
    "elasticsearch": ("Elasticsearch", "Search", ("shadow-search",), None),
    "opensearch": ("OpenSearch", "Search", ("shadow-search",), None),
    "meilisearch": ("Meilisearch", "Search", ("shadow-search",), None),
    "minio": ("MinIO", "Storage", ("shadow-ops",), None),
    "nginx": ("Nginx", "Infrastructure", ("shadow-ops",), None),
}
COMPOSE_FILES = ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml")
MARKERS = {
    "go.mod": ("Go", "Language", ("shadow-api", "shadow-concurrency"), GO),
    "Cargo.toml": ("Rust", "Language", ("shadow-api", "shadow-concurrency"), RS),
    "pom.xml": ("Java", "Language", ("shadow-api", "shadow-db"), JV),
    "build.gradle": ("Java", "Language", ("shadow-api",), JV),
    "build.gradle.kts": ("Kotlin", "Language", ("shadow-api",), JV),
    ".csproj": (".NET", "Language", ("shadow-api", "shadow-db"), "lang-DOTNET.md"),
    ".tf": ("Terraform", "Infrastructure", ("shadow-ops",), None),
    "Dockerfile": ("Docker", "Infrastructure", ("shadow-ops", "shadow-supplychain"), None),
    **{name: ("Docker Compose", "Infrastructure", ("shadow-ops",), None) for name in COMPOSE_FILES},
}
SCRIPT_PURPOSES = {
    "dev": "start the development server", "start": "start the app", "build": "build", "test": "run the tests",
    "test:e2e": "run the end-to-end tests", "e2e": "run the end-to-end tests", "lint": "lint",
    "typecheck": "type-check", "type-check": "type-check", "check": "run the checks", "format": "format the code",
}
ENV_EXAMPLES = (".env.example", ".env.sample", ".env.template", ".env.dist")
# section key -> (heading written, headings that already count as this section)
SECTIONS = {
    "overview": ("Project Overview", {"project overview", "overview", "about", "about the project", "introduction", "summary"}),
    "stack": ("Tech Stack", {"tech stack", "stack", "technology", "technologies", "technology stack"}),
    "rules": ("Development Rules", {"development rules", "rules", "coding rules", "conventions", "coding conventions",
                                    "code style", "coding standards", "guidelines", "development guidelines"}),
    "structure": ("Code Readability & Structure", {"code readability & structure", "code readability and structure",
                                                   "code readability", "readability", "code structure",
                                                   "readability & structure", "readability and structure"}),
    "commands": ("Commands", {"commands", "common commands", "development commands", "scripts", "build and test",
                              "build & test", "build and test commands"}),
    "security": ("Security", {"security", "security rules", "security considerations", "security guidelines"}),
    "docs": ("Documentation", {"documentation", "docs", "documentation rules"}),
}
DOC_MAP = (
    ("adds or changes a requirement, user story, scope or acceptance criterion", ("PRD.md", "SRS.md")),
    ("adds, removes or replaces a component or infrastructure service (for example Redis, a queue, object storage or a "
     "third-party API) or changes a data flow", ("ARCHITECTURE.md", "DEPLOYMENT.md")),
    ("adds or changes a table, column, index, relation or migration", ("ERD.md",)),
    ("adds or changes an endpoint, request or response field, status code, error format or API authentication", ("API.md",)),
    ("changes authentication, authorization, secrets handling, personal data or a security control", ("SECURITY.md",)),
    ("changes the test strategy, tools, commands or CI gates", ("TESTING.md",)),
    ("changes environment variables, build, containers, infrastructure, CI/CD, release or rollback", ("DEPLOYMENT.md",)),
)


def project_files(root: Path, depth: int = 3):
    for path in sorted(root.iterdir()):
        if path.is_symlink():
            continue
        if path.is_dir():
            if depth > 1 and path.name not in SKIP_DIRS:
                yield from project_files(path, depth - 1)
        else:
            yield path


def project_dirs(root: Path, depth: int):
    for path in sorted(root.iterdir()):
        if path.is_dir() and not path.is_symlink() and path.name not in SKIP_DIRS:
            yield path
            if depth > 1:
                yield from project_dirs(path, depth - 1)


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def declared_python_packages(path: Path) -> set[str]:
    text = read_text(path)
    if path.name == "pyproject.toml":
        try:
            import tomllib
            config = tomllib.loads(text)
        except (ImportError, ValueError):
            return set()
        def table(value: object) -> dict:
            return value if isinstance(value, dict) else {}

        project = table(config.get("project"))
        poetry = table(table(config.get("tool")).get("poetry"))
        groups = [project.get("dependencies"), *table(project.get("optional-dependencies")).values(),
                  *table(config.get("dependency-groups")).values()]
        lines = [entry for group in groups if isinstance(group, list) for entry in group]
        for group in (poetry, *table(poetry.get("group")).values()):
            lines.extend(table(table(group).get("dependencies")))
        lines.extend(table(poetry.get("dev-dependencies")))
    else:
        lines = text.splitlines()
    return {match[1].lower() for line in lines if isinstance(line, str)
            and (match := re.match(r"^\s*([\w.-]+)(?=[\s\[<>=!~;@]|$)", line))}


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def compose_services(text: str) -> list[tuple[str, str | None]]:
    """(service, image) pairs from a compose file's top-level `services:` map; a small reader, not a YAML parser."""
    services: list[tuple[str, str | None]] = []
    inside, indent = False, None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            inside = line.rstrip() == "services:"
            continue
        if not inside:
            continue
        width = len(line) - len(line.lstrip())
        key = re.fullmatch(r"\s+([A-Za-z0-9._-]+):\s*", line)
        if key and (indent is None or width == indent):
            indent = width
            services.append((key.group(1), None))
            continue
        image = re.match(r"\s+image:\s*[\"']?([^\"'\s#]+)", line)
        if image and services and services[-1][1] is None:
            services[-1] = (services[-1][0], image.group(1))
    return services


def image_component(image: str):
    name = image.split("@")[0].rsplit("/", 1)[-1].split(":")[0].lower()
    return COMPOSE_IMAGES.get(name)


def package_manager(root: Path, folder: Path, manifest: dict) -> str:
    declared = str(manifest.get("packageManager", "") or read_json(root / "package.json").get("packageManager", ""))
    if declared:
        return declared.split("@")[0]
    for here in (folder, *folder.parents):
        for lockfile, manager in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lock", "bun"),
                                  ("bun.lockb", "bun"), ("package-lock.json", "npm")):
            if (here / lockfile).is_file():
                return manager
        if here == root:
            break
    return "npm"


def run_script(manager: str, script: str) -> str:
    if manager == "npm":
        return f"npm {script}" if script in ("test", "start") else f"npm run {script}"
    return f"bun run {script}" if manager == "bun" else f"{manager} {script}"


def detect(root: Path) -> dict:
    """Facts read from manifests and config files only: nothing is guessed."""
    found: dict[str, tuple[str, tuple[str, ...], str | None]] = {}
    commands: list[tuple[str, str, str]] = []  # (command, purpose, folder)
    facts: dict[str, list[str]] = {"services": [], "migrations": [], "api_specs": [], "ci": [], "env_vars": []}
    meta: dict[str, str] = {}

    def add(entry) -> None:
        found.setdefault(entry[0], (entry[1], entry[2], entry[3]))

    def command(cmd: str, purpose: str, folder: Path) -> None:
        where = "" if folder == root else rel(root, folder)
        if (cmd, purpose, where) not in commands:
            commands.append((cmd, purpose, where))

    def name_from(value: object, description: object = "") -> None:
        if isinstance(value, str) and value and "name" not in meta:
            meta["name"] = value
            if isinstance(description, str) and description:
                meta["description"] = description

    javascript = False
    files = list(project_files(root))
    for path in files:
        folder, name = path.parent, path.name
        if name == "package.json":
            data = read_json(path)
            names = {*data.get("dependencies", {}), *data.get("devDependencies", {})}
            for dep in sorted(names & set(JS_PACKAGES)):
                add(JS_PACKAGES[dep])
            if "typescript" in names or (folder / "tsconfig.json").is_file():
                add(("TypeScript", "Language", ("shadow-quality",), TS))
            else:
                javascript = True
            if folder == root:
                name_from(data.get("name"), data.get("description"))
            scripts = data.get("scripts", {})
            manager = package_manager(root, folder, data)
            for script, purpose in SCRIPT_PURPOSES.items():
                if isinstance(scripts, dict) and script in scripts:
                    command(run_script(manager, script), purpose, folder)
        elif name == "composer.json":
            data = read_json(path)
            for dep in sorted({*data.get("require", {}), *data.get("require-dev", {})} & set(PHP_PACKAGES)):
                add(PHP_PACKAGES[dep])
            add(("PHP", "Language", ("shadow-quality",), "lang-PHP-LARAVEL.md"))
            if folder == root:
                name_from(data.get("name"), data.get("description"))
            if "laravel/framework" in data.get("require", {}) and (folder / "artisan").is_file():
                command("php artisan serve", "start the development server", folder)
                command("php artisan test", "run the tests", folder)
            scripts = data.get("scripts", {})
            for script in sorted(scripts) if isinstance(scripts, dict) else ():
                if script in SCRIPT_PURPOSES:
                    command(f"composer {script}", SCRIPT_PURPOSES[script], folder)
        elif name == "pyproject.toml" or re.fullmatch(r"requirements.*\.txt", name):
            packages = declared_python_packages(path)
            add(("Python", "Language", ("shadow-quality",), PY))
            for dep, entry in PYTHON_PACKAGES.items():
                if dep.lower() in packages:
                    add(entry)
            if name == "pyproject.toml" and folder == root:
                project = re.search(r"(?ms)^\[(?:project|tool\.poetry)\]\s*$(.*?)(?=^\[|\Z)", read_text(path))
                if project:
                    title = re.search(r"(?m)^name\s*=\s*[\"']([^\"']+)", project.group(1))
                    about = re.search(r"(?m)^description\s*=\s*[\"']([^\"']+)", project.group(1))
                    name_from(title.group(1) if title else "", about.group(1) if about else "")
            runner = "uv run " if (folder / "uv.lock").is_file() else "poetry run " if (folder / "poetry.lock").is_file() else ""
            if (folder / "manage.py").is_file():
                command(f"{runner}python manage.py runserver", "start the development server", folder)
            if "pytest" in packages:
                command(f"{runner}pytest", "run the tests", folder)
            if "ruff" in packages:
                command(f"{runner}ruff check .", "lint", folder)
            if "mypy" in packages:
                command(f"{runner}mypy .", "type-check", folder)
        elif name == "Cargo.toml":
            add(MARKERS[name])
            text = read_text(path)
            for crate, entry in CARGO_CRATES.items():
                if re.search(rf"(?m)^\s*{re.escape(crate)}\s*=", text):
                    add(entry)
            if any((parent / "Cargo.toml").is_file() for parent in folder.parents if root in (parent, *parent.parents)):
                continue  # a workspace member; the workspace root carries the commands
            if folder == root:
                package = re.search(r"(?ms)^\[package\]\s*$(.*?)(?=^\[|\Z)", text)
                title = re.search(r"(?m)^name\s*=\s*\"([^\"]+)", package.group(1)) if package else None
                name_from(title.group(1) if title else "")
            if (folder / "src" / "main.rs").is_file():
                command("cargo run", "start the app", folder)
            command("cargo build", "build", folder)
            command("cargo test", "run the tests", folder)
            command("cargo clippy -- -D warnings", "lint", folder)
            command("cargo fmt --check", "check formatting", folder)
        elif name == "go.mod":
            add(MARKERS[name])
            text = read_text(path)
            for module, entry in GO_MODULES.items():
                if module in text:
                    add(entry)
            module_name = re.search(r"(?m)^module\s+(\S+)", text)
            if folder == root and module_name:
                name_from(module_name.group(1).rsplit("/", 1)[-1])
            command("go build ./...", "build", folder)
            command("go test -race ./...", "run the tests", folder)
            command("go vet ./...", "lint", folder)
        elif name == "pubspec.yaml":
            text = read_text(path)
            if re.search(r"(?m)^\s+flutter:\s*$", text):
                add(("Flutter", "Mobile", ("shadow-mobile",), "lang-DART-FLUTTER.md"))
                for cmd, purpose in (("flutter run", "start the app"), ("flutter test", "run the tests"), ("flutter analyze", "lint")):
                    command(cmd, purpose, folder)
            else:
                add(("Dart", "Language", ("shadow-quality",), "lang-DART-FLUTTER.md"))
                command("dart test", "run the tests", folder)
                command("dart analyze", "lint", folder)
        elif name in ("pom.xml", "build.gradle", "build.gradle.kts"):
            add(MARKERS[name])
            text = read_text(path)
            if "spring-boot" in text or "org.springframework.boot" in text:
                add(("Spring Boot", "Backend", ("shadow-api", "shadow-auth"), JV))
            if "kotlin" in text.lower() and name != "pom.xml":
                add(MARKERS["build.gradle.kts"])
            if name == "pom.xml":
                tool = "./mvnw" if (folder / "mvnw").is_file() else "mvn"
                command(f"{tool} verify", "build and run the tests", folder)
            else:
                tool = "./gradlew" if (folder / "gradlew").is_file() else "gradle"
                command(f"{tool} build", "build", folder)
                command(f"{tool} test", "run the tests", folder)
        elif path.suffix == ".csproj":
            add(MARKERS[".csproj"])
            command("dotnet build", "build", root)
            command("dotnet test", "run the tests", root)
        elif name in COMPOSE_FILES:
            add(MARKERS[name])
            for service, image in compose_services(read_text(path)):
                entry = image_component(image) if image else None
                if entry:
                    add(entry)
                label = f" ({entry[0]})" if entry else ""
                facts["services"].append(f"`{service}`: {f'image `{image}`' if image else 'built from this repository'}{label}"
                                         f", from `{rel(root, path)}`")
            command("docker compose up -d", "start the services", folder)
        elif name in MARKERS:
            add(MARKERS[name])
        elif path.suffix in MARKERS:
            add(MARKERS[path.suffix])
        if name == "Makefile" and folder == root:
            targets = re.findall(r"(?m)^([A-Za-z][\w-]*)\s*:(?!=)", read_text(path))
            for target in list(dict.fromkeys(targets))[:10]:
                command(f"make {target}", "Makefile target", folder)
        if name in ENV_EXAMPLES:
            for var in re.findall(r"(?m)^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=", read_text(path)):
                line = f"`{var}` (from `{rel(root, path)}`)"
                if line not in facts["env_vars"]:
                    facts["env_vars"].append(line)
        if re.fullmatch(r"(openapi|swagger)[\w.-]*\.(ya?ml|json)", name.lower()) or name.endswith(".postman_collection.json") \
                or name == "bruno.json":
            facts["api_specs"].append(f"`{rel(root, path)}`")
        if name in ("schema.prisma", "alembic.ini") or name.startswith("drizzle.config."):
            facts["migrations"].append(f"`{rel(root, path)}`")

    for folder in project_dirs(root, 4):
        if folder.name in ("migrations", "migrate", "migration"):
            facts["migrations"].append(f"`{rel(root, folder)}/`")
    workflows = root / ".github" / "workflows"
    if workflows.is_dir():
        facts["ci"] += [f"`{rel(root, path)}`" for path in sorted(workflows.glob("*.y*ml"))]
    for name in (".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", "bitbucket-pipelines.yml"):
        if (root / name).is_file():
            facts["ci"].append(f"`{name}`")
    if javascript and "TypeScript" not in found:
        add(("JavaScript", "Language", ("shadow-quality",), TS))
    if facts["ci"]:
        add(("CI pipeline", "CI/CD", ("shadow-ops", "shadow-release", "shadow-supplychain"), None))
    if "FastAPI" in found:
        facts["api_specs"].append("FastAPI dependency detected. Verify the configured schema path and runtime availability before documenting an endpoint.")
    meta.setdefault("name", root.name)
    return {"components": found, "commands": commands, "facts": facts, "meta": meta}


def load_rules() -> dict:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def ordered_labels(found: dict) -> list[str]:
    return sorted(found, key=lambda label: (CATEGORIES.index(found[label][0]), label.lower()))


def bullets(items: list[str], empty: str) -> str:
    return "\n".join(f"- {item}" for item in items) if items else f"- {empty}"


def stack_lines(found: dict) -> list[str]:
    lines = []
    for category in CATEGORIES:
        labels = [label for label in ordered_labels(found) if found[label][0] == category]
        if labels:
            lines.append(f"{category}: {', '.join(labels)}")
    return lines


def command_lines(commands: list[tuple[str, str, str]], only: tuple[str, ...] = ()) -> list[str]:
    return [f"`{cmd}`: {purpose}{f' (in `{where}/`)' if where else ''}" for cmd, purpose, where in commands
            if not only or any(word in purpose for word in only)]


def doc_paths(root: Path) -> dict[str, tuple[str, bool]]:
    """Doc name -> (path used in the rules, whether a file already exists). An existing file of the same name in
    docs/ or the repository root, in any letter case, counts as that document."""
    paths: dict[str, tuple[str, bool]] = {}
    for doc in DOCS:
        paths[doc] = (f"docs/{doc}", False)
        for folder, prefix in ((root / "docs", "docs/"), (root, "")):
            if folder.is_dir() and not folder.is_symlink():
                match = next((p for p in sorted(folder.iterdir()) if p.name.lower() == doc.lower() and p.is_file()), None)
                if match:
                    paths[doc] = (f"{prefix}{match.name}", True)
                    break
    return paths


def render_sections(scan: dict, rules: dict, docs: dict[str, tuple[str, bool]]) -> dict[str, str]:
    found, meta = scan["components"], scan["meta"]
    stacks = rules["stacks"]
    labels = [label for label in ordered_labels(found) if label in stacks]
    about = f"**{meta['name']}**" + (f": {meta['description']}" if meta.get("description") else "")
    overview = [about, "", f"> {TODO}: what the project does, for whom, and its main parts, from README and `docs/`."]
    rule_lines = [f"- {rule['text']}" for rule in rules["general"]["development"]]
    security = [f"- {rule['text']}" for rule in rules["general"]["security"]]
    for label in labels:
        if stacks[label]["development"]:
            rule_lines += ["", f"### {label}", *(f"- {rule['text']}" for rule in stacks[label]["development"])]
        if stacks[label]["security"]:
            security += ["", f"### {label}", *(f"- {rule['text']}" for rule in stacks[label]["security"])]
    structure = [f"- {rule['text']}" for rule in rules["general"]["structure"]]
    shown: set[str] = set()
    for label in labels:
        stack = stacks[label]
        example = stack.get("example")
        fresh = example and example not in shown
        if not stack.get("structure") and not fresh:
            continue
        structure += ["", f"### {label}", *(f"- {rule['text']}" for rule in stack.get("structure", []))]
        if fresh:
            shown.add(example)
            code = (SNIPPETS / example).read_text(encoding="utf-8").rstrip("\n")
            structure += ["", "Preferred shape:", "", f"```{FENCES[Path(example).suffix]}", code, "```"]
    commands = command_lines(scan["commands"])
    table = ["| When a change | Update |", "| :--- | :--- |"]
    table += [f"| {when} | {', '.join(f'`{docs[name][0]}`' for name in names)} |" for when, names in DOC_MAP]
    documentation = [
        "- Read the relevant documents below before implementing a feature or changing behavior.",
        "- Update the affected document in the same change. If a change touches none of the areas in this table, no documentation update is needed.",
        "- Documents describe what exists. Mark anything not confirmed in code as `Not verified:`.",
        "",
        *table,
    ]
    body = {
        "overview": overview,
        "stack": [f"- {line}" for line in stack_lines(found)] or [f"> {TODO}: no known framework detected; list the stack."],
        "rules": rule_lines,
        "structure": structure,
        "commands": [f"- {line}" for line in commands] or [f"> {TODO}: list the commands to install, run, test and lint."],
        "security": security,
        "docs": documentation,
    }
    return {key: f"## {SECTIONS[key][0]}\n\n" + "\n".join(lines) + "\n" for key, lines in body.items()}


def render_block(found: dict) -> str:
    skills = sorted({skill for entry in found.values() for skill in entry[1]} - set(ALWAYS))
    guides = sorted({entry[2] for entry in found.values() if entry[2]})
    lines = [
        BEGIN,
        "## Shadow Monarch context (optional)",
        "",
        "**This section applies only if your coding agent has the `shadow-monarch` skill installed. If it does not, "
        "ignore everything down to the end marker.** Nothing here is required to contribute, and the project's own "
        "rules outside this section always take priority.",
        "",
        "With the skills installed:",
        "",
        "- Use `shadow-monarch` as the entry point and load every skill the task touches (no numeric limit).",
        f"- Detected in this repository: {', '.join(ordered_labels(found)) if found else 'no known framework; inspect before choosing'}.",
    ]
    if skills:
        lines.append(f"- Load for this stack: {', '.join(f'`{name}`' for name in skills)}.")
    if guides:
        lines.append(f"- Language and framework guides (in `shadow-monarch/reference/`): {', '.join(f'`{name}`' for name in guides)}.")
    lines += [
        f"- Always applicable: {', '.join(f'`{name}`' for name in ALWAYS[1:])}.",
        "- Follow the versions, package manager and conventions this repository already uses; verify against its manifests and lockfiles.",
        END,
    ]
    return "\n".join(lines) + "\n"


def render_doc(doc: str, scan: dict) -> str:
    facts, found = scan["facts"], scan["components"]
    values = {
        "PROJECT": scan["meta"]["name"],
        "STACK": bullets(stack_lines(found), f"{TODO}: no known framework detected."),
        "SERVICES": bullets(facts["services"], f"No compose services detected. {TODO}: list runtime services."),
        "DATA_STORES": bullets([f"{label} ({found[label][0].lower()})" for label in ordered_labels(found)
                                if found[label][0] in ("Database", "Cache", "Search", "Storage")],
                               f"{TODO}: no data store detected in manifests."),
        "MIGRATIONS": bullets(facts["migrations"], f"{TODO}: no schema or migration files detected."),
        "API_SPECS": bullets(facts["api_specs"], f"{TODO}: no OpenAPI, Postman or Bruno files detected."),
        "CI": bullets(facts["ci"], f"{TODO}: no CI configuration detected."),
        "ENV_VARS": bullets(facts["env_vars"], f"{TODO}: no `.env.example` detected."),
        "COMMANDS": bullets(command_lines(scan["commands"]), f"{TODO}: no commands detected."),
        "TEST_COMMANDS": bullets(command_lines(scan["commands"], ("test", "lint", "type-check")), f"{TODO}: no test commands detected."),
        "TEST_TOOLS": bullets([label for label in ordered_labels(found) if found[label][0] == "Testing"], f"{TODO}: no test framework detected."),
    }
    text = (DOC_TEMPLATES / doc).read_text(encoding="utf-8")
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda match: values[match.group(1)], text)


def headings(text: str) -> set[str]:
    """Section keys whose heading (level 2 or deeper, outside code fences and our block) the text already has."""
    keys, fenced = set(), False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        match = None if fenced else re.match(r"#{2,6}\s+(.+?)\s*#*\s*$", line)
        if match:
            title = re.sub(r"^[\d.\s]+", "", match.group(1)).strip(" :*_`").lower()
            keys |= {key for key, (_, names) in SECTIONS.items() if title in names}
    return keys


def heading_spans(text: str) -> dict[str, int]:
    """Section key -> offset where that section ends (the next heading of the same or a higher level)."""
    found: list[tuple[int, int, str | None]] = []
    offset, fenced = 0, False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        match = None if fenced else re.match(r"(#{1,6})\s+(.+?)\s*#*\s*$", line.rstrip("\r\n"))
        if match:
            title = re.sub(r"^[\d.\s]+", "", match.group(2)).strip(" :*_`").lower()
            key = next((key for key, (_, names) in SECTIONS.items() if title in names), None)
            found.append((offset, len(match.group(1)), key if len(match.group(1)) > 1 else None))
        offset += len(line)
    ends: dict[str, int] = {}
    for index, (_, level, key) in enumerate(found):
        if key and key not in ends:
            later = [start for start, other, _ in found[index + 1:] if other <= level]
            ends[key] = later[0] if later else len(text)
    return ends


def insert_sections(head: str, present: set[str], sections: dict[str, str], newline: str, trailing: bool) -> str:
    """Add each missing section after the nearest earlier section the text has, else at the end. Nothing existing moves."""
    spans = heading_spans(head)
    order = list(SECTIONS)
    groups: dict[int, list[str]] = {}
    for index, key in enumerate(order):
        if key in present:
            continue
        anchor = next((spans[prev] for prev in reversed(order[:index]) if prev in spans), len(head))
        groups.setdefault(anchor, []).append(sections[key])
    for offset in sorted(groups, reverse=True):
        body = "\n".join(groups[offset]).replace("\n", newline)
        chunk = joined(head[:offset], body, newline)
        if offset < len(head) or trailing:
            chunk += newline
        head = head[:offset] + chunk + head[offset:]
    return head


def probe(line: str) -> str:
    """The part of a generated line that shows it is already covered: a command, a table's first cell or the rule."""
    code = re.match(r"- `([^`]+)`", line)
    if code:
        return code.group(1)
    if line.startswith("| "):
        return line.split("|")[1].strip()
    return line[2:].rstrip(".")


def suggestions(text: str, present: set[str], sections: dict[str, str]) -> dict[str, list[str]]:
    """Generated lines that an existing section of the same name does not contain, for the agent to merge."""
    lowered = text.lower()
    found: dict[str, list[str]] = {}
    for key in SECTIONS:
        if key not in present or key == "overview":
            continue
        out: list[str] = []
        heading, table_head = "", []
        for line in sections[key].splitlines()[2:]:
            if line.startswith("### "):
                heading = line
            elif line.startswith(("| :---", "| When a change")):
                table_head.append(line)
            elif line.startswith(("- ", "| ")):
                if key == "stack":
                    category, labels = line[2:].split(": ", 1)
                    absent = [label for label in labels.split(", ") if label.lower() not in lowered]
                    if absent:
                        out.append(f"- {category}: {', '.join(absent)}")
                    continue
                if probe(line).lower() in lowered:
                    continue
                if heading:
                    out.append(heading)
                    heading = ""
                if line.startswith("| ") and table_head:
                    out += table_head
                    table_head = []
                out.append(line)
        if out:
            found[SECTIONS[key][0]] = out
    return found


def split_block(text: str) -> tuple[str, str, str] | None:
    """(before, block, after) or None when there is no block. Raises ValueError for damaged markers."""
    starts, ends = text.count(BEGIN), text.count(END)
    if not starts and not ends:
        return None
    if starts != 1 or ends != 1 or text.index(BEGIN) > text.index(END):
        raise ValueError("damaged markers")
    end = text.index(END) + len(END)
    return text[:text.index(BEGIN)], text[text.index(BEGIN):end], text[end:]


def joined(before: str, addition: str, newline: str) -> str:
    """Text to add after `before` so that `addition` starts after one blank line; `before` itself is not changed."""
    if not before:
        return addition
    gap = "" if before.endswith(newline * 2) else newline if before.endswith(newline) else newline * 2
    return gap + addition


def plan_rules_file(path: Path, sections: dict[str, str], block: str, update: bool) -> tuple[str, bytes | None, dict]:
    """Plan AGENTS.md (or a CLAUDE.md that must carry the rules itself). Returns (action, new bytes, suggestions)."""
    if path.is_symlink():
        return "skip: it is a link; edit the real file yourself", None, {}
    if not path.exists():
        body = "\n".join(sections.values()) + "\n" + block
        return "create", f"# {path.name}\n\n{body}".encode("utf-8"), {}
    if not path.is_file():
        return "skip: not a regular file", None, {}
    data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return "skip: not UTF-8 text", None, {}
    try:
        parts = split_block(text)
    except ValueError:
        return "skip: the shadow-init markers are damaged; fix them by hand", None, {}
    newline = "\r\n" if "\r\n" in text else "\n"
    outside = text if parts is None else parts[0] + parts[2]
    present = headings(outside)
    missing = [key for key in SECTIONS if key not in present]
    advice = suggestions(outside, present, sections)
    actions = []
    if missing:
        actions.append(f"add sections {', '.join(SECTIONS[key][0] for key in missing)}")
    head = text if parts is None else parts[0]
    if missing:
        head = insert_sections(head, present, sections, newline, trailing=parts is not None)
    if parts is None:
        actions.append("add block")
        result = head + joined(head, block.replace("\n", newline), newline)
    else:
        _, current, after = parts
        fresh = block.rstrip("\n").replace("\n", newline)
        if update and fresh != current:
            actions.append("update block")
            current = fresh
        result = head + current + after
    bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
    new = bom + result.encode("utf-8")
    if new == data:
        state = "keep: block already present (use --update to refresh only the block)" if not update else "keep: already current"
        return state, None, advice
    return "; ".join(actions), new, advice


def plan_claude(path: Path, block: str, update: bool, imports_agents: bool,
                sections: dict[str, str]) -> tuple[str, bytes | None, dict]:
    if not imports_agents:
        return plan_rules_file(path, sections, block, update)
    if path.is_symlink():
        return "skip: it is a link; edit the real file yourself", None, {}
    if not path.exists():
        return "create (imports AGENTS.md)", (
            "# CLAUDE.md\n\n@AGENTS.md\n\nProject rules live in `AGENTS.md`, imported above. "
            "Add notes that apply only to Claude Code below this line.\n").encode("utf-8"), {}
    if not path.is_file():
        return "skip: not a regular file", None, {}
    data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return "skip: not UTF-8 text", None, {}
    try:
        parts = split_block(text)
    except ValueError:
        return "skip: the shadow-init markers are damaged; fix them by hand", None, {}
    newline = "\r\n" if "\r\n" in text else "\n"
    actions = []
    if parts is not None and update:
        fresh = block.rstrip("\n").replace("\n", newline)
        if fresh != parts[1]:
            text = parts[0] + fresh + parts[2]
            actions.append("update block")
    if not re.search(r"(?m)^\s*@AGENTS\.md\s*$", text):
        text += joined(text, f"@AGENTS.md{newline}", newline)
        actions.append("add the @AGENTS.md import")
    bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
    new = bom + text.encode("utf-8")
    if new == data:
        return "keep: CLAUDE.md already imports AGENTS.md, which carries the rules and the block", None, {}
    return "; ".join(actions), new, {}


def plan_docs(root: Path, scan: dict, docs: dict[str, tuple[str, bool]]) -> list[tuple[str, str, bytes | None]]:
    folder = root / "docs"
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        return [("docs/", "skip: docs is a link or a file", None)]
    plans = []
    for doc in DOCS:
        path, exists = docs[doc]
        if exists:
            plans.append((path, "keep: exists; update it when a change affects it", None))
        else:
            plans.append((path, "create", render_doc(doc, scan).encode("utf-8")))
    return plans


def refuse_reason(root: Path) -> str:
    resolved = root.resolve()
    if not resolved.is_dir():
        return "the project folder does not exist"
    home = Path.home().resolve()
    # Other profiles sit beside this one only under a users folder; root's home is /root, so /app stays allowed.
    other_profile = resolved.parent == home.parent and home.parent.name.lower() in {"users", "home"}
    if resolved == Path(resolved.anchor) or resolved == home or other_profile:
        return "refusing a drive root or a user profile folder; pass the project folder"
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="show the plan, write nothing")
    parser.add_argument("--json", action="store_true", help="print the plan as JSON (combine with --dry-run to preview)")
    parser.add_argument("--update", action="store_true", help="also refresh an existing block (a copy is saved first)")
    parser.add_argument("--only", choices=TARGETS, help="touch just this file (and no docs)")
    parser.add_argument("--skip-docs", action="store_true", help="do not create docs/ files")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    reason = refuse_reason(args.project)
    if reason:
        print(f"REFUSED: {reason}", file=sys.stderr)
        return 2
    root = args.project.resolve()
    scan = detect(root)
    docs = doc_paths(root)
    sections = render_sections(scan, load_rules(), docs)
    block = render_block(scan["components"])
    agents = root / "AGENTS.md"
    imports_agents = args.only != "CLAUDE.md" or (agents.is_file() and not agents.is_symlink())

    originals = {}
    plans: list[tuple[str, str, bytes | None, dict]] = []
    for name in (args.only,) if args.only else TARGETS:
        path = root / name
        originals[name] = None if path.is_symlink() else snapshot(path)
        if name == "AGENTS.md":
            plans.append((name, *plan_rules_file(path, sections, block, args.update)))
        else:
            plans.append((name, *plan_claude(path, block, args.update, imports_agents, sections)))
    doc_plans = [] if args.only or args.skip_docs else plan_docs(root, scan, docs)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    report = {"stack": stack_lines(scan["components"]), "files": [], "suggestions": {}, "fill": []}
    for name, action, new, advice in plans:
        path = root / name
        if advice:
            report["suggestions"][name] = advice
        before = originals[name] or b""
        if new is not None and new.count(TODO.encode()) > before.count(TODO.encode()):
            report["fill"].append(name)
        if new is not None and not args.dry_run:
            if "update block" in action:
                backup = path.with_name(f"{name}.shadow-init-{stamp}.bak")
                with open(backup, "xb") as handle:
                    handle.write(before)
                action += f" (previous copy: {backup.name})"
            publish(path, new, originals[name])
        report["files"].append({"path": name, "action": f"{'would ' if args.dry_run and new is not None else ''}{action}"})
    for relative, action, new in doc_plans:
        if new is not None and not args.dry_run:
            target = root / relative
            publish(target, new, None)
        if new is not None:
            report["fill"].append(relative)
        report["files"].append({"path": relative, "action": f"{'would ' if args.dry_run and new is not None else ''}{action}"})

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    if args.dry_run:
        print("Project sections (only those a file lacks are added, above the block):\n")
        print("\n".join(sections.values()))
        print(block)
    for entry in report["files"]:
        print(f"{entry['action']}: {entry['path']}")
    for name, advice in report["suggestions"].items():
        for section, lines in advice.items():
            print(f"\nsuggest for existing '## {section}' in {name} (merge only what is missing; keep the team's text):")
            print("\n".join(f"  {line}" for line in lines))
    if report["fill"]:
        print(f"\nfill from code evidence ({TODO}): {', '.join(report['fill'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
