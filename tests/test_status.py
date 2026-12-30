"""/api/status: the size and age of the bundled data."""

import hashlib
import os

from fastapi.testclient import TestClient

from codeplug import bm_talkgroups, repeater_db
from web.app import app


def test_status_describes_the_bundled_data():
    status = TestClient(app).get("/api/status").json()
    assert status["repeater_db"]["count"] > 16_000
    assert status["talkgroups"]["count"] > 1_700
    for source in status.values():
        year, month, day = source["updated"].split("-")
        assert (len(year), len(month), len(day)) == (4, 2, 2)


def test_snapshot_date_is_the_last_import_not_the_file_date(tmp_path):
    """Every checkout, PyInstaller build and Docker build gives the file a new mtime."""
    path = tmp_path / "repeaters.db"
    conn = repeater_db.get_connection(path)
    for callsign, imported_at in [("A", "2025-01-02 03:04:05"), ("B", "2025-06-07 08:09:10")]:
        repeater_db.insert_repeater(
            conn, source="test", callsign=callsign, rx_freq=146.0, tx_freq=146.6)
        conn.execute("UPDATE repeaters SET imported_at = ? WHERE callsign = ?",
                     (imported_at, callsign))
    # Not an analog repeater, so neither counted nor dated.
    repeater_db.insert_repeater(
        conn, source="test", callsign="C", rx_freq=146.0, tx_freq=146.6, mode="DMR")
    conn.commit()
    conn.close()
    os.utime(path)

    assert repeater_db.get_snapshot(path) == {"count": 2, "updated": "2025-06-07"}


def test_snapshot_of_a_missing_database_does_not_create_one(tmp_path):
    path = tmp_path / "missing.db"
    assert repeater_db.get_snapshot(path) == {"count": 0, "updated": None}
    assert not path.exists()


def test_talkgroup_snapshot_date_moves_with_the_csv():
    """The CSV carries no date, so this pairs its contents with SNAPSHOT_DATE."""
    # read_text turns the CRLF of a Windows checkout back into LF.
    text = bm_talkgroups._CSV_PATH.read_text(encoding="utf-8")
    digest = hashlib.sha256(text.encode()).hexdigest()[:16]
    assert (digest, bm_talkgroups.SNAPSHOT_DATE) == ("e955638d9b0dd1af", "2026-04-26"), (
        "Talkgroups BrandMeister.csv changed: set SNAPSHOT_DATE in "
        "codeplug/bm_talkgroups.py to the day of the new copy, then update this pair."
    )


def test_missing_talkgroup_csv_has_no_date(monkeypatch):
    monkeypatch.setattr("web.app._BM_TG_NAMES", {})
    assert TestClient(app).get("/api/status").json()["talkgroups"] == {
        "count": 0, "updated": None}
