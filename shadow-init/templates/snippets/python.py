import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Profile:
    id: str
    email: str
    is_active: bool
    is_locked: bool


async def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "check":
        return await check_profile_file(Path(argv[1]))

    print("usage: profile check <file>", file=sys.stderr)
    return 2


async def check_profile_file(path: Path) -> int:
    text = await asyncio.to_thread(path.read_text, encoding="utf-8")
    profile = parse_profile(json.loads(text))

    if profile is None:
        print(f"{path}: not a profile", file=sys.stderr)
        return 1

    can_receive_mail = profile.is_active and not profile.is_locked and "@" in profile.email
    if not can_receive_mail:
        print(f"{profile.id}: cannot receive mail", file=sys.stderr)
        return 1

    return 0


def parse_profile(data: object) -> Profile | None:
    if not isinstance(data, dict):
        return None

    id_, email = data.get("id"), data.get("email")
    is_active, is_locked = data.get("is_active"), data.get("is_locked")

    if not isinstance(id_, str) or not isinstance(email, str):
        return None
    if not isinstance(is_active, bool) or not isinstance(is_locked, bool):
        return None

    return Profile(id_, email, is_active, is_locked)


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
