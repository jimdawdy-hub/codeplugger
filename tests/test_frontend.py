"""The page is hand-written HTML with no build step, so nothing else catches a JS typo."""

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
    assert html.lower().count("<script") == 1, "only the first <script> would be checked"
    before, _, rest = html.partition("<script>")
    script = rest.partition("</script>")[0]
    assert script
    result = subprocess.run(
        ["node", "-e", PARSE, INDEX.name, str(before.count("\n"))],
        input=script, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
