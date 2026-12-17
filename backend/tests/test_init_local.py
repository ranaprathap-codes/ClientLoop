import os
import subprocess
import sys
from pathlib import Path
from shutil import copyfile
from stat import S_IMODE


def test_local_settings_permissions_and_no_overwrite(tmp_path):
    script = tmp_path / "scripts/init_local.py"
    script.parent.mkdir()
    copyfile(Path(__file__).resolve().parents[2] / "scripts/init_local.py", script)
    (tmp_path / ".env.example").write_text("LOCAL_PASSWORD=\n", encoding="utf8")
    command = [sys.executable, str(script)]
    subprocess.run(command, check=True, umask=0o022 if os.name == "posix" else -1)

    settings = tmp_path / ".env"
    if os.name == "posix":
        assert S_IMODE(settings.stat().st_mode) == 0o600
    settings.write_text("keep me", encoding="utf8")
    assert subprocess.run(command, check=False, capture_output=True).returncode != 0
    assert settings.read_text(encoding="utf8") == "keep me"
