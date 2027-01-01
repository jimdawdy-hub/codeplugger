"""Scripts people run directly, which importing the app does not exercise."""

import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_running_the_web_app_directly_listens_on_this_computer_only(monkeypatch):
    started = {}
    monkeypatch.setattr("uvicorn.run", lambda app, **options: started.update(options))
    runpy.run_path(str(ROOT / "web" / "app.py"), run_name="__main__")
    assert started["host"] == "127.0.0.1"


def test_import_tool_starts_with_the_listed_requirements():
    result = subprocess.run([sys.executable, "import_data.py", "--stats"],
                            cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
