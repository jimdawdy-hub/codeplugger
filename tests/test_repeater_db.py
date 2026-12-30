"""Local repeater database, against a temporary SQLite file."""

import pytest

from codeplug import repeater_db as db


def row(**overrides):
    return {"source": "test", "callsign": "W9XYZ", "city": "Chicago", "state": "Illinois",
            "rx_freq": 146.760, "tx_freq": 146.160, "ctcss_encode": "107.2", **overrides}


@pytest.fixture
def conn(tmp_path):
    connection = db.get_connection(tmp_path / "repeaters.db")
    yield connection
    connection.close()


def test_insert_reports_whether_the_row_was_new(conn):
    assert db.insert_repeater(conn, **row()) is True
    assert db.insert_repeater(conn, **row(city="Same repeater, other source")) is False
    assert db.insert_repeater(conn, **row(state="Indiana")) is True


def test_bulk_insert_counts_only_new_rows(conn):
    assert db.bulk_insert(conn, [row(), row(), row(callsign="K9ABC")]) == 2
    assert db.get_stats(conn)["total"] == 2


def test_search_returns_the_stored_fields(conn):
    db.bulk_insert(conn, [row()])
    [found] = db.search_analog(conn, state="Illinois")
    assert (found.callsign, found.city, found.state) == ("W9XYZ", "Chicago", "Illinois")
    assert (found.rx_freq, found.tx_freq, found.ctcss_encode) == (146.760, 146.160, "107.2")


def test_search_is_limited_to_fm_in_the_2m_and_70cm_bands(conn):
    freqs = [143.9, 144.0, 147.99, 148.0, 224.5, 419.99, 420.0, 450.0, 450.1]
    db.bulk_insert(conn, [row(rx_freq=f) for f in freqs])
    db.bulk_insert(conn, [row(rx_freq=145.0, mode="DMR")])
    assert [r.rx_freq for r in db.search_analog(conn)] == [144.0, 147.99, 420.0, 450.0]


def test_search_by_state_and_city(conn):
    db.bulk_insert(conn, [
        row(callsign="A"),
        row(callsign="B", city="North Chicago"),
        row(callsign="C", city="Peoria"),
        row(callsign="D", state="Indiana"),
    ])
    found = db.search_analog(conn, state="ILLINOIS", city="chicago")
    assert [r.callsign for r in found] == ["A", "B"]
    assert db.search_analog(conn, state="Ohio") == []


def test_stats_and_states(conn):
    db.bulk_insert(conn, [
        row(), row(state="Indiana", source="other"), row(callsign="X", state="", mode="DMR"),
    ])
    assert db.get_stats(conn) == {
        "total": 3, "states": 2, "sources": 2, "by_mode": {"FM": 2, "DMR": 1}}
    assert db.list_states(conn) == ["Illinois", "Indiana"]
