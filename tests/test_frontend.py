"""The page is hand-written HTML with no build step, so nothing else catches a JS typo."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

INDEX = Path(__file__).resolve().parent.parent / "web" / "static" / "index.html"

# Parsed as a classic script, which is what the browser does. `node --check`
# wraps the file in a function, so it accepts a stray top-level `return`.
PARSE = """
const [name, line] = process.argv.slice(1);
new (require('vm').Script)(require('fs').readFileSync(0, 'utf8'),
                           { filename: name, lineOffset: Number(line) });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_inline_javascript_parses():
    html = INDEX.read_text(encoding="utf-8")
    scripts = list(re.finditer(r"<script>(.*?)</script>", html, re.DOTALL))
    assert scripts, "no inline <script> found"
    for script in scripts:
        line = html.count("\n", 0, script.start(1))
        result = subprocess.run(
            ["node", "-e", PARSE, INDEX.name, str(line)],
            input=script.group(1), capture_output=True, text=True, encoding="utf-8",
        )
        assert result.returncode == 0, result.stderr
