"""Create local-only settings without overwriting existing values."""

import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / ".env"
template = (root / ".env.example").read_text(encoding="utf8")
admin, app, login = [secrets.token_hex(24) for _ in range(3)]
values = {
    "POSTGRES_PASSWORD": admin,
    "APP_DB_PASSWORD": app,
    "LOCAL_PASSWORD": login,
    "MIGRATION_DATABASE_URL": f"postgresql://postgres:{admin}@127.0.0.1:55437/postgres",
    "DATABASE_URL": f"postgresql://clientloop_app:{app}@127.0.0.1:55437/postgres",
}
fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w", encoding="utf8") as stream:
    for line in template.splitlines():
        key = line.partition("=")[0]
        print(key + "=" + values[key] if key in values else line, file=stream)
print("Created .env. Keep it private. Use LOCAL_PASSWORD to sign in.")
