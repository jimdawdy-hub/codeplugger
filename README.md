# CODEPLUGGER — Baofeng DM-32UV Codeplug Generator

A free DMR codeplug generator for the **Baofeng DM-32UV**. Pick your states,
networks and talkgroups, and it writes a complete DMR codeplug as CSV files,
ready for CPS CSV import into the DM-32UV programming software.

Repeater data comes from RadioID and BrandMeister, plus a bundled database of
16,000+ analog repeaters built from publicly available RepeaterBook KML data and regional directory
PDFs. The bottom of the app's page shows how old the bundled data is.

Runs on Windows, macOS and Linux as a **downloadable package**, a **Docker
container**, or a **command-line tool**.

<img src="web/static/logo.png" alt="CODEPLUGGER" width="360">

---

## Supported Radios & CPS Import Order

| Radio | Status |
|---|---|
| Baofeng DM-32UV | Tested with the radio and its CPS software |
| Any other radio | Not supported. The CSV layout is specific to the DM-32UV CPS |

Unzip the codeplug and import the files into the CPS **in this order**:

1. `dmr_id.csv` as **DMR ID** / **Radio ID**
2. `talk_groups.csv` as **Talk Groups**
3. `channels.csv` as **Channels**
4. `zones.csv` as **Zones**

Do not skip step 1. Without it, every channel shows as `Null Ch.` on the radio.
[Output](#output) explains why.

---

## Install — Download the Package (Recommended — Windows / macOS / Linux)

**No Python, no terminal, no setup. Just download and run.**

1. Download the file for your computer:

   | Platform | File to download |
   |---|---|
   | Windows | [`CODEPLUGGER-windows.zip`](https://github.com/jimdawdy-hub/codeplugger/releases/latest/download/CODEPLUGGER-windows.zip) |
   | macOS (Apple Silicon: M1 or newer) | [`CODEPLUGGER-macos.tar.gz`](https://github.com/jimdawdy-hub/codeplugger/releases/latest/download/CODEPLUGGER-macos.tar.gz) |
   | macOS (Intel) | [`CODEPLUGGER-macos-x86_64.tar.gz`](https://github.com/jimdawdy-hub/codeplugger/releases/latest/download/CODEPLUGGER-macos-x86_64.tar.gz) |
   | Linux (x86_64) | [`CODEPLUGGER-linux.tar.gz`](https://github.com/jimdawdy-hub/codeplugger/releases/latest/download/CODEPLUGGER-linux.tar.gz) |

   Older versions and release notes are on the [**Releases page**](https://github.com/jimdawdy-hub/codeplugger/releases).

2. Extract the downloaded file anywhere you like (e.g. your Desktop or Documents folder)

3. **Windows:** Open the extracted `CODEPLUGGER` folder and double-click **`CODEPLUGGER.exe`**. If Windows shows a blue "Windows protected your PC" box, see [the next section](#why-windows-smartscreen-warns--how-to-verify-downloads).

   **macOS / Linux:** Open a terminal in the extracted folder and run `./CODEPLUGGER`

   **macOS only:** if macOS blocks the app because it is not signed, run `xattr -dr com.apple.quarantine .` in that folder and try again, or choose **Open Anyway** in System Settings → Privacy & Security.

4. A black window will appear while the server starts — your browser will open automatically to the app at `http://localhost:8000`

5. **Leave the black window open while you use the app.** Closing it shuts down the server.

### Why Windows SmartScreen warns & how to verify downloads

Windows shows **"Windows protected your PC"** because the app is not
code-signed: it has no paid publisher certificate, so Windows lists the
publisher as unknown. The warning is not a virus detection.

The packages are built by GitHub, not on someone's PC. The
[build workflow](.github/workflows/build.yml) runs PyInstaller with
[`CODEPLUGGER.spec`](CODEPLUGGER.spec) on the source in this repository. (One
exception: the Intel macOS package of v0.3.0 was uploaded by the maintainer.)

To check that your copy is the file that was published:

1. Open PowerShell and run this (change the folder if you saved it elsewhere):

   ```powershell
   Get-FileHash "$HOME\Downloads\CODEPLUGGER-windows.zip" -Algorithm SHA256
   ```

2. Compare the `Hash` it prints with the `CODEPLUGGER-windows.zip` line in
   `SHA256SUMS.txt`, attached to the [latest release](https://github.com/jimdawdy-hub/codeplugger/releases/latest).
   Capital and small letters count as the same. Release v0.3.0 and older have no
   `SHA256SUMS.txt`; GitHub shows the `sha256:` value beside each file instead.

3. If they match, click **"More info"**, then **"Run anyway"**. If they do not
   match, delete the file and download it again.

A matching hash proves the file was not changed after it was published. If you
would rather not run a prebuilt program at all, use [Docker](#install--docker) or
[run it from source](#install--from-source-windows-step-by-step).

---

## Install — Docker

```bash
docker run --rm -p 8000:8000 ghcr.io/jimdawdy-hub/codeplugger:latest
```

Then open <http://localhost:8000>.

Or with Compose, which also keeps the BrandMeister cache between restarts:

```bash
docker compose up
```

To build it yourself from a clone:

```bash
docker build -t codeplugger .
docker run --rm -p 8000:8000 codeplugger
```

The image bundles the repeater database, so it works offline for analog
searches. DMR repeater search still needs internet access to reach RadioID.

---

## Install — From Source (Windows, Step by Step)

**If there's no package available for your platform yet, or you prefer to run from source. About 30 minutes the first time.**

### What you'll need

- A Windows 10 or 11 computer
- An internet connection
- About 200 MB of free disk space
- The Baofeng DM-32UV CPS programming software (already installed for use with your radio)

That's it. No accounts, no API keys required.

---

### Step 1 — Install Python (one-time, about 5 minutes)

CODEPLUGGER is written in Python, so you need to install Python first. Python is free.

1. Open your web browser and go to **https://www.python.org/downloads/**
2. Click the big yellow **"Download Python 3.x"** button (any version 3.10 or newer works — at the time of writing that's 3.14)
3. Open the file you just downloaded (it's in your Downloads folder)
4. **VERY IMPORTANT:** at the bottom of the installer window, check the box that says **"Add python.exe to PATH"** — if you skip this, nothing else will work
5. Click **"Install Now"**
6. When it says "Setup was successful", click **"Close"**

**To check it worked:** Press the Windows key, type `cmd`, press Enter. A black window opens. Type:
```
python --version
```
Press Enter. You should see `Python 3.something` (e.g. `Python 3.14.0`). If you see "not recognized as a command," you missed the PATH checkbox in step 4 — uninstall Python and start over.

Close that window when you're done.

---

### Step 2 — Download CODEPLUGGER (one-time, about 1 minute)

1. Go to **https://github.com/jimdawdy-hub/codeplugger**
2. Click the green **"Code"** button (top right of the file list)
3. Click **"Download ZIP"** at the bottom of the menu that pops down
4. Find the downloaded file `codeplugger-main.zip` (in your Downloads folder)
5. Right-click it → **"Extract All..."** → choose a place you'll remember (your Documents folder is a good choice) → click **"Extract"**

You now have a folder like `Documents\codeplugger-main\` with the app inside it.

---

### Step 3 — Install the app's dependencies (one-time, about 2 minutes)

1. Open File Explorer and navigate **into** the `codeplugger-main` folder you just extracted
2. Click on the address bar at the top of File Explorer (where it shows the folder path)
3. Type `cmd` and press Enter — a black Command Prompt window opens, already pointing at the right folder
4. In that window, type exactly:
   ```
   pip install -r requirements.txt
   ```
   and press Enter
5. Wait 1–2 minutes. You'll see a lot of lines scrolling by saying "Collecting..." and "Installing..." — that's normal. When the prompt (`C:\...>`) comes back by itself, it's done.

---

### Step 4 — Start the app (every time you want to use it)

In the same Command Prompt window from Step 3, type:
```
python -m uvicorn web.app:app --port 8000
```
and press Enter.

You should see something like this:
```
INFO:     Started server process [12345]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

**Leave this window open!** Closing it shuts down the app. You can minimize it, just don't close it.

---

### Step 5 — Use the app

1. Open your web browser (Chrome, Edge, Firefox, whatever you normally use)
2. In the address bar, type: **`http://localhost:8000`** and press Enter
3. The CODEPLUGGER page loads — fill in the form, generate your codeplug, download the ZIP
4. Unzip the downloaded codeplug and import the CSV files into the DM-32UV CPS software in this exact order:
   1. **DMR ID** (`dmr_id.csv`) — do not skip this one, see [Output](#output)
   2. **Talk Groups** (`talk_groups.csv`)
   3. **Channels** (`channels.csv`)
   4. **Zones** (`zones.csv`)

A `README.txt` is included in the ZIP that explains the import order again.

---

### Stopping the app

Click the Command Prompt window, then hold **Ctrl** and press **C** once. The server stops. You can close the window.

### Using it again later

You only have to do Steps 1–3 *once*. To use the app again on another day:

1. Open File Explorer, go to `Documents\codeplugger-main\`
2. Click the address bar, type `cmd`, press Enter
3. Type `python -m uvicorn web.app:app --port 8000` and press Enter
4. Open your browser to `http://localhost:8000`

---

### Troubleshooting

| Problem | Fix |
|---|---|
| `'pip' is not recognized` | You missed the "Add Python to PATH" checkbox in Step 1. Uninstall Python from Settings → Apps, then redo Step 1 with the box checked. |
| `'python' is not recognized` | Same as above. |
| `Port 8000 is already in use` | Another program is using port 8000. Use `--port 8001` instead, then visit `http://localhost:8001` |
| Browser says "This site can't be reached" | The Command Prompt window is closed. Restart it (Step 4). |
| "Permission denied" during pip install | Right-click Command Prompt and choose "Run as administrator", then redo Step 3. |
| Need help | Open an issue at https://github.com/jimdawdy-hub/codeplugger/issues |

---

## What the app does

1. Enter your **DMR ID** — your callsign and name are filled in automatically
2. Pick one or more **states** to search
3. Choose which **networks** you care about (BrandMeister, DMR-MARC, Tristate)
4. The app searches RadioID and shows you every DMR repeater in those states — check/uncheck to include or exclude. A green ✓BM badge means the repeater is verified on the BrandMeister network. Repeaters that RadioID lists without a usable 2 m or 70 cm transmit frequency are left out and named below the list.
5. Click **Search Analog Repeaters** to add FM repeaters from the bundled database (16,000+ across all 50 states). They'll be grouped into zones by state and band — for example "IL 2m Analog", "IN 70cm Analog".
6. Pick **hotspot talkgroups** from the catalog (1,700+ TGs grouped by Wide Area, US States, Countries, Language, Activity, etc.) — each category has a "Select All" checkbox
7. Set TX power and hotspot frequency
8. Agree to the disclaimer, type your initials, click **Generate & Download** — you get a ZIP containing the 4 CSV files plus a README

---

## Optional: BrandMeister API Key

If you have a BrandMeister account, you can add an API key to get a green ✓BM verification badge on repeaters that are confirmed on the BM network. **This is completely optional — the app works fine without it.**

1. Log in at https://brandmeister.network and go to your profile → API keys
2. Generate a new API key
3. Create a file at `C:\Users\YourName\.config\dmr-codeplug.json` with this content (replace the X's with your actual key):
   ```json
   {"brandmeister_api_key": "XXXXXXXXXXXXXXXXX"}
   ```
4. Restart the app

---

## CLI (for power users)

```bash
python main.py \
  --dmr-id 3179879 \
  --city Chicago --state Illinois \
  --networks BrandMeister DMR-MARC Tristate \
  --max 40 \
  --hotspot --hs-tgs 91 93 3117 3118 9 310 312 \
  --out ./my_codeplug
```

Other useful flags:
- `--dry-run` — show what would be generated without writing files
- `--list-hs-tgs` — list available hotspot talkgroups
- `--refresh-bm` — force re-download of BrandMeister cache

---

## Rebuilding the repeater database

The bundled `data/repeaters.db` is built from a Google Drive ZIP of RepeaterBook KML files plus regional PDF directories. To refresh it:

```bash
pip install -r requirements-dev.txt
python import_data.py
```

The KML ZIP can be downloaded from https://drive.google.com/drive/folders/10Lvzkdtox8vG7iNkpQHSOIUfn8yUNV5b — drop it in the project root and run the import.

---

## Output

CSV files for import into the DM-32UV CPS — **in this order:**

| # | File | Import as | Contents |
|---|------|-----------|----------|
| 1 | `dmr_id.csv` | DMR ID / Radio ID | Your radio's own DMR ID and the name every channel references |
| 2 | `talk_groups.csv` | Talk Groups | Talkgroup list (TX Contact references these by name) |
| 3 | `channels.csv` | Channels | One channel per talkgroup per repeater, plus hotspot and analog channels |
| 4 | `zones.csv` | Zones | Per-repeater zones, per-category hotspot zones, per-state/band analog zones |

`rx_group_lists.csv` is only included when the codeplug actually defines RX
groups. Importing a header-only file just asks the CPS to apply an empty table.

### Why the order matters — and why you might see "Null Ch."

The CPS links these files by **name**, not by row number. Import one out of
order and everything referring to it silently points at nothing: TX Contact
goes blank, and zones fill with `Null Ch.`.

The one that catches people is `dmr_id.csv`. A channel's **DMR ID** column is
a *name* pointing into the radio's Radio ID table — it is not the numeric DMR
ID. A factory-fresh CPS document has placeholders there (`Radio 1`, `Radio 2`,
…), so a channel asking for your callsign matches nothing and never binds.

If your CPS build has no DMR ID import option, open the Radio ID list and set
entry 1 to your DMR ID and your callsign by hand, then import channels and
zones again.

---

## Features

- **Bundled repeater database** — 16,000+ analog repeaters from all 50 states, no API keys required
- **State-only search** — pick states, get all repeaters, choose what you want
- **Per-category hotspot zones** — Wide Area, US States, Countries, Language, Activity, Emcomm, Link — each capped at 64 channels with overflow paging
- **Mandatory disconnect** — every hotspot zone ends with TG 4000 disconnect ('Disc', not Discovery); users can't accidentally omit it
- **Per-state/band analog zones** — separate "IL 2m Analog", "IL 70cm Analog", "IN 2m Analog" zones rather than one giant Analog zone
- **BrandMeister verification** (optional, with key) — cross-references RadioID data against BM device registry
- **Official TG names from CSV** — bundled BM talkgroup catalog (1,700+ entries)
- **Parrot Private Call** — TG 9990 and 310997 correctly configured as Private Call (required for echo test)
- **12-char name limit** — clean LCD display on the radio

---

## Running the tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests/
```

The tests never touch the network. `tests/test_dm32_format.py` pins the CSV wire format the DM-32UV CPS expects:
column headers, accepted enum values, name length limits, and — most
importantly — referential integrity between the files. The CPS reports no
errors on a malformed import, it just drops what it cannot parse, so this is
the only feedback loop there is.

---

## Project structure

```
codeplug/
├── models.py          — Dataclasses: Repeater, Channel, Zone, Codeplug, etc.
├── radioid.py         — RadioID.net API client
├── brandmeister.py    — BrandMeister API client + caching
├── bm_talkgroups.py   — BM talkgroup catalog loader (CSV)
├── repeater_db.py     — Local SQLite repeater database
├── kml_import.py      — RepeaterBook KML/KMZ importer
├── pdf_import.py      — Regional repeater directory PDF parsers
├── hearham_import.py  — HearHam.com DMR talkgroup scraper
├── defaults.py        — TG abbreviations, network prefixes
├── builder.py         — CodeplugBuilder: assembles codeplug from repeater data
└── csv_export.py      — Writes the DM-32UV CSV files

web/
├── app.py             — FastAPI backend
└── static/index.html  — Single-page dark-themed UI

tests/
├── test_dm32_format.py — CSV wire-format conformance tests
├── test_builder.py    — Codeplug assembly edge cases
├── test_frontend.py   — Checks the page's inline JavaScript parses (needs node)
└── …                  — API clients, repeater database, web endpoints

main.py                — CLI entry point
import_data.py         — Repeater database build tool
Dockerfile             — Container image
docker-compose.yml     — One-command local run
```

---

## Notes

- Tested with the **Baofeng DM-32UV** and its CPS software
- `GroupCall Match = Off` is recommended for ham use — the radio hears all traffic on matching frequency/color code/timeslot regardless of talkgroup
- See `LESSONS_LEARNED.md` for DMR domain knowledge and CPS quirks
- See `ONBOARDING.md` for full architecture and development history

---

## License

MIT License — © 2026 James Dawdy, KQ9I. See [LICENSE](LICENSE) for full text.

---

## Credits and Data Sources

CODEPLUGGER would not exist without the work of the amateur radio community:

- **[RepeaterBook](https://www.repeaterbook.com)** — The bundled repeater database (`data/repeaters.db`) was built from RepeaterBook's publicly shared Google Earth KML export. RepeaterBook is a community-maintained repeater directory. Their data is used here for personal, non-commercial amateur radio purposes in the spirit in which it was shared.

- **[RadioID.net](https://radioid.net)** — Live DMR repeater and user data via their free public API. RadioID is the global registry for DMR IDs.

- **[BrandMeister](https://brandmeister.network)** — Live repeater verification and talkgroup catalog via their public API. The bundled `Talkgroups BrandMeister.csv` contains community-maintained talkgroup data from the BrandMeister network.

- **[HearHam](https://hearham.com)** — DMR talkgroup data source for the optional `import_data.py --hearham` import.

**Software dependencies** (all MIT or BSD licensed):
[FastAPI](https://fastapi.tiangolo.com) · [uvicorn](https://www.uvicorn.org) · [httpx](https://www.python-httpx.org) · [pdfplumber](https://github.com/jsvine/pdfplumber) · [pydantic](https://docs.pydantic.dev)

---

If CODEPLUGGER saved you some time, you can [buy me a coffee](https://buymeacoffee.com/jimdawdy). It is free either way.

*Not affiliated with Baofeng, BrandMeister, RadioID.net, or RepeaterBook.*
