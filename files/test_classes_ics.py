from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from icalendar import Calendar

import make_ics

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
LOCATION = "Trung tâm mục vụ Đaminh – Ba Chuông"


@pytest.fixture(scope="module")
def raw():
    return make_ics.build()


@pytest.fixture(scope="module")
def cal(raw):
    return Calendar.from_ical(raw)


@pytest.fixture(scope="module")
def events(cal):
    return {str(e["SUMMARY"]): e for e in cal.walk("VEVENT")}


def test_bytes_crlf_and_folding(raw):
    assert isinstance(raw, bytes)
    assert b"\r\n" in raw
    assert b"\n" not in raw.replace(b"\r\n", b"")  # no bare LF
    for line in raw.split(b"\r\n"):
        assert len(line) <= 75, line  # RFC 5545 octet limit


def test_calendar_header(cal):
    assert cal["VERSION"] == "2.0"
    assert "PRODID" in cal
    assert cal["X-WR-TIMEZONE"] == "Asia/Ho_Chi_Minh"


def test_three_events(events):
    assert set(events) == {
        "Lớp Hán Nôm Công giáo (Thứ Tư)",
        "Lớp Hán Nôm Công giáo (Thứ Bảy)",
        "Lớp Kinh Dịch",
    }


def test_vtimezone_present_and_utc7(cal):
    tz = cal.walk("VTIMEZONE")
    assert len(tz) == 1
    assert tz[0]["TZID"] == "Asia/Ho_Chi_Minh"
    std = tz[0].walk("STANDARD")[0]
    assert std["TZOFFSETTO"].td == timedelta(hours=7)


@pytest.mark.parametrize(
    "summary,start,end,weekday",
    [
        ("Lớp Hán Nôm Công giáo (Thứ Tư)", datetime(2026, 12, 16, 15, 0), datetime(2026, 12, 16, 16, 45), "WE"),
        ("Lớp Hán Nôm Công giáo (Thứ Bảy)", datetime(2026, 12, 19, 9, 0), datetime(2026, 12, 19, 11, 0), "SA"),
        ("Lớp Kinh Dịch", datetime(2026, 12, 18, 15, 0), datetime(2026, 12, 18, 16, 45), "FR"),
    ],
)
def test_event_times_and_rrule(events, summary, start, end, weekday):
    e = events[summary]
    assert e["DTSTART"].dt == start.replace(tzinfo=TZ)
    assert e["DTEND"].dt == end.replace(tzinfo=TZ)
    assert e["DTSTART"].params["TZID"] == "Asia/Ho_Chi_Minh"
    rr = e["RRULE"]
    assert rr["FREQ"] == ["WEEKLY"]
    assert rr["BYDAY"] == [weekday]
    assert "UNTIL" not in rr and "COUNT" not in rr  # no end date published
    # first occurrence really is that weekday
    assert e["DTSTART"].dt.strftime("%a").upper()[:2] == {"WE": "WE", "SA": "SA", "FR": "FR"}[weekday]


def test_location_and_contact(events):
    for e in events.values():
        assert str(e["LOCATION"]) == LOCATION
        desc = str(e["DESCRIPTION"])
        assert "0915161737" in desc
        assert "Têrêsa Nguyễn Thị An Hải" in desc
        assert str(e["URL"]).startswith("https://hdgmvietnam.com/")


def test_unique_stable_uids(events):
    uids = [str(e["UID"]) for e in events.values()]
    assert len(set(uids)) == 3
    assert uids == [str(e["UID"]) for e in Calendar.from_ical(make_ics.build()).walk("VEVENT")]


def test_deterministic_output():
    assert make_ics.build() == make_ics.build()


def test_expansion_weekly(events):
    import recurring_ical_events

    cal = Calendar.from_ical(make_ics.build())
    occ = recurring_ical_events.of(cal).between(date(2026, 12, 14), date(2027, 1, 4))
    names = sorted(str(o["SUMMARY"]) for o in occ)
    # Dec 16,23,30 (Wed) | Dec 19,26, Jan 2 (Sat) | Dec 18,25, Jan 1 (Fri)
    assert names.count("Lớp Hán Nôm Công giáo (Thứ Tư)") == 3
    assert names.count("Lớp Hán Nôm Công giáo (Thứ Bảy)") == 3
    assert names.count("Lớp Kinh Dịch") == 3
