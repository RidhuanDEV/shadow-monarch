import asyncio
import json
import sys
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Profile:
    id: str
    email: str
    is_active: bool
    is_locked: bool


@dataclass(frozen=True)
class AuditEntry:
    actor: str
    action: str
    subject: str


class CheckResult(Enum):
    ELIGIBLE = "eligible"
    NOT_A_PROFILE = "not a profile"
    CANNOT_RECEIVE_MAIL = "cannot receive mail"


class ProfileRepository(Protocol):
    async def find(self, path: Path) -> Profile | None: ...


class AuditLog(Protocol):
    def record(self, entry: AuditEntry) -> None: ...


class JsonFileProfileRepository:
    async def find(self, path: Path) -> Profile | None:
        text = await asyncio.to_thread(path.read_text, encoding="utf-8")
        data = json.loads(text)

        return self._parse(data)

    @staticmethod
    def _parse(data: object) -> Profile | None:
        if not isinstance(data, dict):
            return None

        id_, email = data.get("id"), data.get("email")
        is_active, is_locked = data.get("is_active"), data.get("is_locked")

        if not isinstance(id_, str) or not isinstance(email, str):
            return None
        if not isinstance(is_active, bool) or not isinstance(is_locked, bool):
            return None

        return Profile(
            id=id_,
            email=email,
            is_active=is_active,
            is_locked=is_locked,
        )


class StderrAuditLog:
    def record(self, entry: AuditEntry) -> None:
        print(json.dumps(asdict(entry)), file=sys.stderr)


class MailEligibilityService:
    def __init__(self, profiles: ProfileRepository, audit: AuditLog) -> None:
        self._profiles = profiles
        self._audit = audit

    async def check(self, path: Path, actor: str) -> CheckResult:
        profile = await self._profiles.find(path)
        if profile is None:
            return CheckResult.NOT_A_PROFILE

        self._audit.record(
            AuditEntry(
                actor=actor,
                action="profile.mail.check",
                subject=profile.id,
            )
        )

        can_receive_mail = (
            profile.is_active
            and not profile.is_locked
            and "@" in profile.email
        )
        if not can_receive_mail:
            return CheckResult.CANNOT_RECEIVE_MAIL

        return CheckResult.ELIGIBLE


async def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] != "check":
        print("usage: profile check <file>", file=sys.stderr)
        return 2

    service = MailEligibilityService(
        JsonFileProfileRepository(),
        StderrAuditLog(),
    )
    result = await service.check(Path(argv[1]), actor="cli")

    if result is not CheckResult.ELIGIBLE:
        print(f"{argv[1]}: {result.value}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
