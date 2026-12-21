import html
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

API_URL = "https://libcal.caltech.edu/1.1"
CALENDAR_ID = 3754
CALENDAR_URL = f"https://libcal.caltech.edu/calendar?cid={CALENDAR_ID}"
EVENT_COUNT = 4
OUTPUT = Path("fragments/events/coming-up.html")
TIME_ZONE = ZoneInfo("America/Los_Angeles")


def request(url, data=None, token=None):
    headers = {"User-Agent": "libguine (Caltech Library)"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data:
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def get_token():
    return request(
        f"{API_URL}/oauth/token",
        data={
            "grant_type": "client_credentials",
            "client_id": os.environ["LIBCAL_CLIENT_ID"],
            "client_secret": os.environ["LIBCAL_CLIENT_SECRET"],
        },
    )["access_token"]


def get_events(token):
    query = urllib.parse.urlencode({"cal_id": CALENDAR_ID, "limit": 20, "days": 365})
    return request(f"{API_URL}/events?{query}", token=token).get("events", [])


def parse(value):
    return datetime.fromisoformat(value).astimezone(TIME_ZONE)


def clock(moment):
    return f"{moment.hour % 12 or 12}:{moment.minute:02d}"


def meridiem(moment):
    return "am" if moment.hour < 12 else "pm"


def time_range(start, end, all_day):
    if all_day:
        return "All day"
    if meridiem(start) == meridiem(end):
        return f"{clock(start)}–{clock(end)} {meridiem(end)}"
    return f"{clock(start)} {meridiem(start)}–{clock(end)} {meridiem(end)}"


def card(event):
    start = parse(event["start"])
    end = parse(event["end"])
    categories = event.get("category") or []
    category = categories[0] if categories else {}
    category_class = f' class="c3-category-{category["id"]}"' if category.get("id") else ""
    category_name = html.escape(category.get("name", "").strip())
    category_line = f'      <p class="c3-event-category">{category_name}</p>\n' if category_name else ""
    title = html.escape(event["title"])
    url = html.escape(event["url"]["public"])
    return (
        f"  <li{category_class}>\n"
        f'    <time class="c3-event-date" datetime="{start.date().isoformat()}">'
        f'<span class="c3-event-month">{start.strftime("%b")}</span> '
        f'<span class="c3-event-day">{start.day}</span></time>\n'
        f'    <div class="c3-event-info">\n'
        f"{category_line}"
        f'      <a class="c3-event-title" href="{url}">{title}</a>\n'
        f'      <p class="c3-event-time">{time_range(start, end, event.get("allday"))}</p>\n'
        f"    </div>\n"
        f"  </li>\n"
    )


def main():
    now = datetime.now(TIME_ZONE)
    events = [e for e in get_events(get_token()) if parse(e["start"]) > now]
    events.sort(key=lambda e: parse(e["start"]))
    upcoming = events[:EVENT_COUNT]

    for event in upcoming:
        for category in event.get("category") or []:
            print(f'category {category.get("id")}: {category.get("name")}')

    if upcoming:
        fragment = '<ul class="c3-coming-up">\n' + "".join(card(e) for e in upcoming) + "</ul>\n"
    else:
        fragment = '<p class="c3-coming-up-empty">No upcoming events are scheduled.</p>\n'

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(fragment)
    print(f"wrote {OUTPUT} with {len(upcoming)} events")


if __name__ == "__main__":
    main()
