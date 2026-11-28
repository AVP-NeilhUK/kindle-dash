#!/usr/bin/env python3
"""TV Dash: writes out/data.json for the Google TV page (tv.html).

Runs in the same workflow as render.py, after it, and reuses its data
functions, so the Kindle and the TV always agree. The API keys stay in
GitHub secrets: the TV page only ever reads this JSON file.
Each section fails on its own and is written as null.
"""
import datetime as dt
import json, os, re, sys, shutil
import requests
import render as R

TZ = R.TZ
UA = R.UA

def safe(name, fn, *a):
    try:
        return fn(*a)
    except Exception as e:
        print(f"tv {name} failed: {e}", file=sys.stderr)
        return None

def trains():
    """Up to 10 departures with platform. Kept as times only: the page drops
    trains that have already left, since this file can be 10+ minutes old."""
    key = os.environ.get("RAIL_KEY")
    if not key:
        return None
    url = f"https://api1.raildata.org.uk/1010-live-departure-board-dep1_2/LDBWS/api/20220120/GetDepartureBoard/{R.STATION}"
    r = requests.get(url, headers={"x-apikey": key, **UA}, params={"numRows": 10}, timeout=25)
    r.raise_for_status()
    j = r.json()
    rows = []
    for s in (j.get("trainServices") or [])[:10]:
        rows.append({
            "std": s.get("std", ""),
            "etd": "Cancelled" if s.get("isCancelled") else (s.get("etd") or ""),
            "dest": (s.get("destination") or [{}])[0].get("locationName", "?"),
            "via": ((s.get("destination") or [{}])[0].get("via") or ""),
            "plat": s.get("platform") or "",
            "op": s.get("operator") or "",
            "reason": s.get("cancelReason") or s.get("delayReason") or "",
        })
    msgs = [re.sub("<[^>]+>", "", (m or {}).get("Value", "")).strip() for m in (j.get("nrccMessages") or [])]
    return {"rows": rows, "messages": [m for m in msgs if m][:2]}

def art(now):
    """Same painting of the day as the Kindle, but the full-size colour image URL."""
    base = "https://openaccess-api.clevelandart.org/api/artworks/"
    q = {"q": R.ART_QUERY, "type": "Painting", "cc0": 1, "has_image": 1, "limit": 1}
    total = R.get(base, params=q).json()["info"]["total"]
    start = (now.timetuple().tm_yday * 37) % total
    for k in range(5):
        d = R.get(base, params={**q, "skip": (start + k) % total}).json()["data"][0]
        imgs = d.get("images") or {}
        url = (imgs.get("print") or {}).get("url") or (imgs.get("web") or {}).get("url")
        if url:
            who = ((d.get("creators") or [{}])[0].get("description") or "Unknown artist").split(" (")[0]
            return {"url": url, "title": d.get("title") or "Untitled", "artist": who,
                    "date": d.get("creation_date") or ""}
    raise RuntimeError("no image found")

def bank_holidays():
    ev = R.get("https://www.gov.uk/bank-holidays.json").json()["england-and-wales"]["events"]
    today = dt.date.today()
    return [e["date"] for e in ev if today - dt.timedelta(days=7) <= dt.date.fromisoformat(e["date"]) <= today + dt.timedelta(days=120)]

def news():
    src, items = R.news()
    return {"source": src, "items": items[:5]}

def on_this_day(now):
    year, text = R.on_this_day(now)
    return {"year": year, "text": text}

def roads():
    r = R.roads()
    if r is None:
        return None
    mw, loc = r
    return {"local": [{"badge": b, "text": t} for b, t in loc],
            "motorways": [{"badge": b, "text": t} for b, t in mw]}

def mock(now):
    """python tv_data.py --mock : sample data for checking the layout (serve out/ and open tv.html)."""
    M = R.MOCK_DATA
    rows = [{"std": (now + dt.timedelta(minutes=m)).strftime("%H:%M"), "etd": e, "dest": d, "via": "", "plat": p, "op": "West Midlands Railway", "reason": ""}
            for m, d, e, p in [(-5, "Stourbridge Junction", "On time", "2"), (6, "Birmingham Snow Hill", "On time", "1"),
                               (17, "Kidderminster", (now + dt.timedelta(minutes=23)).strftime("%H:%M"), "2"),
                               (36, "Stratford-upon-Avon", "On time", "1"), (47, "Worcester Foregate Street", "Cancelled", "2"),
                               (66, "Whitlocks End", "On time", "1"), (77, "Kidderminster", "On time", "2")]]
    loc, mw = M["roads"][1], M["roads"][0]
    return {"weather": M["weather"], "warnings": M["warnings"], "power": M["power"],
            "roads": {"local": [{"badge": b, "text": t} for b, t in loc], "motorways": [{"badge": b, "text": t} for b, t in mw]},
            "fuel": M["fuel"], "trains": {"rows": rows, "messages": []},
            "news": {"source": M["news"][0], "items": M["news"][1]},
            "on_this_day": {"year": M["on_this_day"][0], "text": M["on_this_day"][1]},
            "art": {"url": "mock-art.jpg", "title": "Landscape with a River", "artist": "Sample Artist", "date": "1850"},
            "bank_holidays": ["2026-12-25", "2026-12-28"]}

def main():
    now = dt.datetime.now(TZ)
    if "--mock" in sys.argv:
        data = {"updated": now.isoformat(timespec="seconds"), **mock(now),
                "settings": {"station": R.STATION_NAME}}
    else:
        data = live(now)
    write(data)

def live(now):
    return {
        "updated": now.isoformat(timespec="seconds"),
        "weather": safe("weather", R.weather, now),       # fallback only: the page fetches Open-Meteo live
        "warnings": safe("warnings", R.warnings),
        "power": safe("power", R.power),
        "roads": safe("roads", roads),
        "fuel": safe("fuel", R.fuel),
        "trains": safe("trains", trains),
        "news": safe("news", news),
        "on_this_day": safe("on_this_day", on_this_day, now),
        "art": safe("art", art, now),
        "bank_holidays": safe("bank_holidays", bank_holidays),
        "settings": {"lat": R.LAT, "lon": R.LON, "station": R.STATION_NAME,
                     "bin_anchor": R.BIN_ANCHOR.isoformat(), "power_radius_km": R.POWER_RADIUS_KM},
    }

def write(data):
    os.makedirs("out", exist_ok=True)
    with open("out/data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, default=str)
    here = os.path.dirname(os.path.abspath(__file__))
    shutil.copy(os.path.join(here, "tv", "tv.html"), "out/tv.html")
    font = os.path.join(here, "fonts", "Inter.ttf")
    if os.path.exists(font):
        shutil.copy(font, "out/Inter.ttf")
    print("wrote out/data.json and out/tv.html")

if __name__ == "__main__":
    main()
