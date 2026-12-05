#!/usr/bin/env python3
"""치이카와샵 아이파크몰 용산점 네이버 예약 감시 → 디스코드.
- 새로 생긴 빈자리(취소표) 알림
- 새 날짜 예약창이 열리면 알림
"""
import json, urllib.request, datetime, sys, os, time
D = os.path.dirname(os.path.abspath(__file__))
HOOK = os.environ["DISCORD_WEBHOOK"]
STATE = os.path.join(D, "state.json")
KST = datetime.timezone(datetime.timedelta(hours=9))
URL = "https://m.booking.naver.com/booking/12/bizes/1595334/items/8255196"
LOOP = int(os.environ.get("LOOP_SECONDS", "0"))
INTERVAL = int(os.environ.get("INTERVAL", "10"))
WD = "월화수목금토일"

def post(msg):
    if HOOK == "print": print("POST:", msg); return
    r = urllib.request.Request(HOOK, data=json.dumps({"content": msg}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "chiikawa-watch/1.0"})
    urllib.request.urlopen(r, timeout=20)

def fetch(today):
    end = today + datetime.timedelta(days=60)
    q = {"operationName": "schedule", "variables": {"scheduleParams": {"businessTypeId": 12, "businessId": "1595334", "bizItemId": "8255196",
         "startDateTime": f"{today}T00:00:00", "endDateTime": f"{end}T23:59:59", "fixedTime": True, "includesHolidaySchedules": True}},
         "query": "query schedule($scheduleParams: ScheduleParams) { schedule(input: $scheduleParams) { bizItemSchedule { hourly { unitStartTime unitStock unitBookingCount isUnitSaleDay isUnitBusinessDay } } } }"}
    r = urllib.request.Request("https://m.booking.naver.com/graphql?opName=schedule", data=json.dumps(q).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0", "Referer": "https://m.booking.naver.com/"})
    return json.load(urllib.request.urlopen(r, timeout=20))["data"]["schedule"]["bizItemSchedule"]["hourly"]

def label(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt.month}/{dt.day}({WD[dt.weekday()]})"

try:
    st = json.load(open(STATE))
    if "open" not in st: st = {"open": st, "dates": []}
except Exception:
    st = {"open": {}, "dates": []}

def check():
    nowdt = datetime.datetime.now(KST)
    now = nowdt.strftime("%Y-%m-%d %H:%M:%S")
    h = [x for x in fetch(nowdt.date()) if x["isUnitSaleDay"] and x["isUnitBusinessDay"]]
    cur = {x["unitStartTime"][:16]: x["unitStock"] - x["unitBookingCount"] for x in h
           if x["unitStartTime"] > now and x["unitStock"] - x["unitBookingCount"] > 0}
    dates = sorted({x["unitStartTime"][:10] for x in h})
    first = not st["dates"]
    new_dates = [] if first else [d for d in dates if d not in st["dates"] and d > now[:10]]
    msgs = []
    if new_dates:
        for d in new_dates:
            n = sum(v for k, v in cur.items() if k.startswith(d))
            msgs.append(f"📅 **{label(d)} 예약창 열림!** 지금 남은 자리 {n}개\n{URL}")
    new = {k: v for k, v in cur.items() if k not in st["open"] and k[:10] not in new_dates}
    if new:
        lines = "\n".join(f"• {label(k[:10])} {k[11:]} — {v}자리" for k, v in sorted(new.items()))
        msgs.append(f"🐢 **빈자리 생김!**\n{lines}\n{URL}")
    for m in msgs: post(m)
    st["open"] = cur
    st["dates"] = sorted(set(d for d in st["dates"] + dates if d >= now[:10]))
    json.dump(st, open(STATE, "w"), ensure_ascii=False)
    print(now, "open", len(cur), "new", len(new), "new_dates", new_dates)

start = time.time()
while True:
    try: check()
    except Exception as ex: print("error", ex)
    if time.time() - start + INTERVAL + 30 > LOOP: break
    time.sleep(INTERVAL)
