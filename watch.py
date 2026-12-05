#!/usr/bin/env python3
"""빈자리를 확인하고, 새로 생긴 빈자리만 디스코드로 알림. 인자 --test 면 테스트 메시지."""
import json, urllib.request, datetime, sys, os
D = os.path.dirname(os.path.abspath(__file__))
HOOK = os.environ["DISCORD_WEBHOOK"]
STATE = os.path.join(D, "state.json")
KST = datetime.timezone(datetime.timedelta(hours=9))
URL = "https://m.booking.naver.com/booking/12/bizes/1595334/items/8255196"
def post(msg):
    r = urllib.request.Request(HOOK, data=json.dumps({"content": msg}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "chiikawa-watch/1.0"})
    urllib.request.urlopen(r, timeout=20)
if "--test" in sys.argv:
    post("🐢 테스트: 치이카와샵 용산점 빈자리 알림이 이 채널로 와요."); sys.exit()
import time
LOOP = int(os.environ.get("LOOP_SECONDS", "0"))
start = time.time()
while True:
  try:
      s = datetime.datetime.now(KST).date(); e = s + datetime.timedelta(days=60)
      q = {"operationName": "schedule", "variables": {"scheduleParams": {"businessTypeId": 12, "businessId": "1595334", "bizItemId": "8255196",
           "startDateTime": f"{s}T00:00:00", "endDateTime": f"{e}T23:59:59", "fixedTime": True, "includesHolidaySchedules": True}},
           "query": "query schedule($scheduleParams: ScheduleParams) { schedule(input: $scheduleParams) { bizItemSchedule { hourly { unitStartTime unitStock unitBookingCount isUnitSaleDay isUnitBusinessDay } } } }"}
      r = urllib.request.Request("https://m.booking.naver.com/graphql?opName=schedule", data=json.dumps(q).encode(),
          headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0", "Referer": "https://m.booking.naver.com/"})
      h = json.load(urllib.request.urlopen(r, timeout=20))["data"]["schedule"]["bizItemSchedule"]["hourly"]
      now = datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")
      cur = {x["unitStartTime"][:16]: x["unitStock"] - x["unitBookingCount"] for x in h
             if x["isUnitSaleDay"] and x["isUnitBusinessDay"] and x["unitStartTime"] > now and x["unitStock"] - x["unitBookingCount"] > 0}
      try: prev = json.load(open(STATE))
      except Exception: prev = {}
      new = {k: v for k, v in cur.items() if k not in prev}
      if new:
          lines = "\n".join(f"• {k} — {v}자리" for k, v in sorted(new.items()))
          post(f"🐢 치이카와샵 용산점 빈자리 생김!\n{lines}\n{URL}")
      json.dump(cur, open(STATE, "w"))
      print(now, "open", len(cur), "new", len(new))
  except Exception as ex:
    print('error', ex)
  if time.time() - start + 60 > LOOP: break
  time.sleep(int(os.environ.get("INTERVAL", "30")))
