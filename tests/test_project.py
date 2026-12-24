"""Checks on the repository itself: things a fresh clone or a rollback depends on."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("target", [[], ["."]])
def test_pytest_never_collects_the_paid_api_script(target):
    # The placeholder key makes test_claude.py exit before any call, should it be imported.
    env = {**os.environ, "ANTHROPIC_API_KEY": "your-api-key-here"}

    run = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", *target],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )

    assert run.returncode == 0, run.stdout + run.stderr


def test_every_changeset_drops_its_table_on_rollback():
    for changelog in sorted((ROOT / "db" / "changelog").glob("v*.sql")):
        changesets = re.split(r"^--changeset ", changelog.read_text(encoding="utf-8"), flags=re.M)[1:]
        assert changesets
        for changeset in changesets:
            for table in re.findall(r"^CREATE TABLE (\w+)", changeset, flags=re.M):
                assert f"--rollback DROP TABLE {table};" in changeset, f"{changelog.name}: {table}"


def test_package_files_are_not_ignored():
    packages = sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "app").rglob("__init__.py"))
    assert "app/models/__init__.py" in packages

    run = subprocess.run(["git", "check-ignore", *packages], cwd=ROOT, capture_output=True, text=True)

    assert run.stdout == ""


def test_liquibase_template_has_every_setting_and_no_real_password():
    text = (ROOT / "db" / "liquibase.properties.example").read_text(encoding="utf-8")
    settings = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))

    assert set(settings) == {"changeLogFile", "url", "username", "password", "classpath"}
    assert (ROOT / "db" / settings["changeLogFile"]).is_file()
    assert settings["password"] == "your-db-password"
