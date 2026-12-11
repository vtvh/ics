"""Generate classes.ics (weekly recurring classes, Asia/Ho_Chi_Minh)."""
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event, Timezone, TimezoneStandard, vRecur

TZNAME = "Asia/Ho_Chi_Minh"
TZ = ZoneInfo(TZNAME)
LOCATION = "Trung tâm mục vụ Đaminh – Ba Chuông"
URL = ("https://hdgmvietnam.com/chi-tiet/uy-ban-van-hoa--thong-bao-khai-giang-"
       "lop-han-nom-cong-giao-va-lop-kinh-dich-nam-2026")
DESCRIPTION = (
    "Ủy ban Văn hóa - Thông báo khai giảng năm 2026.\n"
    "Đăng ký: gửi tin nhắn qua chị Thủ quỹ của Ủy ban Văn hóa, "
    "chị Têrêsa Nguyễn Thị An Hải - 0915161737.\n"
    f"Nguồn: {URL}"
)
STAMP = datetime(2026, 12, 11, 0, 0, 0, tzinfo=ZoneInfo("UTC"))  # fixed => stable output

# (uid, summary, first date (y,m,d), start (h,m), end (h,m), BYDAY)
CLASSES = [
    ("han-nom-wed-2026@haivtv.com", "Lớp Hán Nôm Công giáo (Thứ Tư)", (2026, 12, 16), (15, 0), (16, 45), "WE"),
    ("han-nom-sat-2026@haivtv.com", "Lớp Hán Nôm Công giáo (Thứ Bảy)", (2026, 12, 19), (9, 0), (11, 0), "SA"),
    ("kinh-dich-fri-2026@haivtv.com", "Lớp Kinh Dịch", (2026, 12, 18), (15, 0), (16, 45), "FR"),
]


def _vtimezone() -> Timezone:
    tz = Timezone()
    tz.add("TZID", TZNAME)
    std = TimezoneStandard()
    std.add("DTSTART", datetime(1970, 1, 1))
    std.add("TZOFFSETFROM", timedelta(hours=7))
    std.add("TZOFFSETTO", timedelta(hours=7))
    std.add("TZNAME", "+07")
    tz.add_component(std)
    return tz


def build() -> bytes:
    cal = Calendar()
    cal.add("PRODID", "-//haivtv//Hán Nôm & Kinh Dịch 2026//VI")
    cal.add("VERSION", "2.0")
    cal.add("CALSCALE", "GREGORIAN")
    cal.add("METHOD", "PUBLISH")
    cal.add("X-WR-CALNAME", "Lớp Hán Nôm & Kinh Dịch")
    cal.add("X-WR-TIMEZONE", TZNAME)
    cal.add_component(_vtimezone())

    for uid, summary, (y, m, d), (sh, sm), (eh, em), byday in CLASSES:
        ev = Event()
        ev.add("UID", uid)
        ev.add("DTSTAMP", STAMP)
        ev.add("SUMMARY", summary)
        ev.add("DTSTART", datetime(y, m, d, sh, sm, tzinfo=TZ))
        ev.add("DTEND", datetime(y, m, d, eh, em, tzinfo=TZ))
        ev.add("RRULE", vRecur({"FREQ": "WEEKLY", "BYDAY": byday}))
        ev.add("LOCATION", LOCATION)
        ev.add("DESCRIPTION", DESCRIPTION)
        ev.add("URL", URL)
        cal.add_component(ev)
    return cal.to_ical()


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "classes.ics"
    with open(out, "wb") as f:
        f.write(build())
    print(f"wrote {out}")
