"""Tests of the Desktop shortcut. It is made in a temporary folder, not on the real Desktop."""

import subprocess

from translator.config import PROJECT_FOLDER

READ_SHORTCUT = (
    "$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut('{path}'); "
    "$shortcut.TargetPath; $shortcut.Arguments; $shortcut.IconLocation"
)


def run_powershell(*arguments):
    command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", *arguments]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def test_shortcut_starts_the_program_and_has_an_icon(tmp_path):
    script = str(PROJECT_FOLDER / "tools" / "create_shortcut.ps1")
    run_powershell("-File", script, "-ShortcutFolder", str(tmp_path))
    shortcut_path = tmp_path / "Local Translator.lnk"
    shortcut_facts = run_powershell("-Command", READ_SHORTCUT.format(path=shortcut_path))
    target, arguments, icon = shortcut_facts.strip().splitlines()
    assert target == str(PROJECT_FOLDER / ".venv" / "Scripts" / "pythonw.exe")
    assert arguments == f'"{PROJECT_FOLDER / "app.py"}"'
    icon_file = PROJECT_FOLDER / "assets" / "app.ico"
    assert icon == f"{icon_file},0"
    # Every icon file starts with these bytes
    assert icon_file.read_bytes().startswith(b"\x00\x00\x01\x00")
