"""The page is hand-written HTML with no build step, so nothing else catches a JS typo."""

import json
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


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("checked,manual,ready", [
    ({}, 0, False),
    ({".rep-cb:checked": 1}, 0, True),
    ({".analog-cb:checked": 1}, 0, True),
    ({".tg-cb:checked": 1}, 0, True),
    ({}, 1, True),
])
def test_form_accepts_any_kind_of_channel(checked, manual, ready):
    """A hotspot-only user has no repeater to select."""
    html = INDEX.read_text(encoding="utf-8")
    body = html.partition("function collectBlockers() {")[2].partition("\n    }\n")[0]
    stubs = f"""
        const checked = {json.dumps({**checked, ".net-cb:checked": 1})};
        const userCallsign = 'KQ9I', getSelectedStates = () => ['Illinois'];
        const getManualTgs = () => Array({manual});
        const qs = () => ({{ checked: true, value: 'JD' }});
        const qsa = selector => ({{ length: checked[selector] || 0 }});
    """
    result = subprocess.run(
        ["node", "-e", f"{stubs} console.log((() => {{{body}}})().length === 0)"],
        capture_output=True, text=True, encoding="utf-8")
    assert result.stdout.strip() == str(ready).lower(), result.stderr


# Runs the page's own lookupUser and the DMR ID field's oninput handler.
OPERATOR = """
const elements = {}, api = () => new Promise((ok, no) => { reply = { ok, no }; });
let reply, userCallsign = '';
const classList = { remove() {}, add() {}, toggle() {} };
const qs = s => elements[s] ??= { value: '', textContent: '', classList };
const setError = () => {}, clearError = () => {}, busy = () => {}, idle = () => {};
const show = () => {}, hide = () => {}, updateSummary = () => {}, addState = () => {};
const getSelectedStates = () => ['Illinois'];
const type = id => { qs('#dmrId').value = id; eval(HANDLER); };
const found = { callsign: 'KQ9I', name: '', city: '', state: '' };
const lookup = async (answer, during = () => {}) => {
  const done = lookupUser(); during(); answer(); await done;
};
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("steps,callsign", [
    ("type('1111'); await lookup(() => reply.ok(found));", "KQ9I"),
    # The ID is edited after a good lookup, and never looked up again.
    ("type('1111'); await lookup(() => reply.ok(found)); type('2222');", ""),
    ("type('1111'); await lookup(() => reply.ok(found)); type('2222');"
     "await lookup(() => reply.no('DMR ID not found'));", ""),
    # The ID is edited while its lookup is still running.
    ("type('1111'); await lookup(() => reply.ok(found), () => type('2222'));", ""),
])
def test_callsign_always_belongs_to_the_dmr_id_in_the_form(steps, callsign):
    html = INDEX.read_text(encoding="utf-8")
    field = html.partition('id="dmrId"')[2].partition(">")[0]
    handler = field.partition('oninput="')[2].partition('"')[0]
    functions = "".join(
        start + html.partition(start)[2].partition("\n    }\n")[0] + "\n    }\n"
        for start in ("async function lookupUser() {", "function clearUser() {")
        if start in html)
    result = subprocess.run(
        ["node", "-e", f"const HANDLER = {json.dumps(handler)};{OPERATOR}{functions}"
         f"(async () => {{ {steps} console.log('callsign=' + userCallsign); }})()"],
        capture_output=True, text=True, encoding="utf-8")
    assert result.stdout.strip() == f"callsign={callsign}", result.stderr
