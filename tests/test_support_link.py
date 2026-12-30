"""The Buy Me a Coffee line: one quiet link, shown only once a download has worked."""

import shutil
import subprocess
from pathlib import Path

import pytest

HTML = (Path(__file__).resolve().parent.parent / "web" / "static" / "index.html").read_text(
    encoding="utf-8")

# Runs the page's own generateCodeplug and prints what it made visible.
PAGE = """
const shown = [], element = { textContent: '', value: '', checked: true };
const qs = s => ({ ...element, id: s }), qsa = () => [];
const show = el => shown.push(el.id), clearError = () => {}, setError = () => {};
const busy = () => {}, idle = () => {}, updateSummary = () => {}, setTimeout = () => {};
const collectBlockers = () => [], getSelectedStates = () => ['Illinois'];
const getManualTgs = () => [], getSelectedAnalog = () => [], repeaterData = [];
const userCallsign = 'KQ9I', URL = { createObjectURL: () => '', revokeObjectURL() {} };
const document = { createElement: () => ({ click() {}, remove() {} }),
                   body: { appendChild() {} } };
const fetch = async () => ({ ok: OK, blob: async () => ({}), json: async () => ({}) });
"""


def test_link_starts_hidden_and_leaves_the_form_open():
    tag, _, rest = HTML.partition('<p id="coffee"')[2].partition(">")
    assert "hidden" in tag
    link = rest.partition("</p>")[0]
    assert 'href="https://buymeacoffee.com/jimdawdy"' in link
    assert 'target="_blank" rel="noopener"' in link


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("ok,shown", [("true", "#coffee"), ("false", "")])
def test_link_appears_only_after_a_successful_download(ok, shown):
    start = "async function generateCodeplug() {"
    function = start + HTML.partition(start)[2].partition("\n    }\n")[0] + "\n}\n"
    result = subprocess.run(
        ["node", "-e", f"const OK = {ok};{PAGE}{function}"
         "generateCodeplug().then(() => console.log('shown=' + shown));"],
        capture_output=True, text=True, encoding="utf-8")
    assert result.stdout.strip() == f"shown={shown}", result.stderr
