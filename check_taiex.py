from datetime import datetime, timezone, timedelta
import time
import requests

NTFY_TOPIC = "Wyl_tw_index_2728_a8x3"
NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"

TARGETS_2026 = {
    "分批賣出-2 (+25%)": (50000, ">="),
    "分批賣出-1 (+20%)": (48000, ">="),
    "關卡觀察 (+15%)": (46000, ">="),
    "關卡觀察 (+10%)": (44000, ">="),
    "關卡觀察 (+5%)": (42000, ">="),
    "基準點 (0%)": (40000, ">="),
    "分批買入-1 (-5%)": (38000, "<="),
    "分批買入-2(Q4) (-10%)": (36000, "<="),
    "分批買入-3 (-15%)": (34000, "<="),
    "分批買入-4(Q1) (-20%)": (32000, "<="),
}

TARGETS_2027 = {
    "分批賣出-2 (+25%)": (62500, ">="),
    "分批賣出-1 (+20%)": (60000, ">="),
    "關卡觀察 (+15%)": (57500, ">="),
    "關卡觀察 (+10%)": (55000, ">="),
    "關卡觀察 (+5%)": (52500, ">="),
    "基準點 (0%)": (50000, ">="),
    "分批買入-1 (-5%)": (47500, "<="),
    "分批買入-2(Q4) (-10%)": (45000, "<="),
    "分批買入-3 (-15%)": (42500, "<="),
    "分批買入-4(Q1) (-20%)": (40000, "<="),
}

TARGETS_2028 = {
    "分批賣出-2 (+25%)": (75000, ">="),
    "分批賣出-1 (+20%)": (72000, ">="),
    "關卡觀察 (+15%)": (69000, ">="),
    "關卡觀察 (+10%)": (66000, ">="),
    "關卡觀察 (+5%)": (63000, ">="),
    "基準點 (0%)": (60000, ">="),
    "分批買入-1 (-5%)": (57000, "<="),
    "分批買入-2(Q4) (-10%)": (54000, "<="),
    "分批買入-3 (-15%)": (51000, "<="),
    "分批買入-4(Q1) (-20%)": (48000, "<="),
}

def get_taipei_now():
    return datetime.now(timezone(timedelta(hours=8)))

def get_active_targets(year):
    if year == 2026:
        return TARGETS_2026
    if year == 2028:
        return TARGETS_2028
    return TARGETS_2027

def fetch_from_twse():
    url = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_t00.tw"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://mis.twse.com.tw/stock/fibest.jsp",
    }
    resp = requests.get(url, headers=headers, timeout=20)
    resp.raise_for_status()
    msg_array = resp.json().get("msgArray", [])
    if not msg_array:
        return None
    latest_price = msg_array[0].get("z")
    if not latest_price or latest_price == "-":
        latest_price = msg_array[0].get("y")
    return float(latest_price)

def fetch_from_yahoo():
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%5ETWII?interval=1m&range=1d"
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=20)
    resp.raise_for_status()
    meta = resp.json()["chart"]["result"][0]["meta"]
    price = meta.get("regularMarketPrice")
    return float(price) if price else None

def fetch_taiex():
    for attempt in range(1, 4):
        try:
            val = fetch_from_twse()
            if val:
                return val
        except Exception as e:
            print(f"[證交所第 {attempt} 次嘗試失敗] {e}")
            time.sleep(3)

    print("切換至 Yahoo Finance 備援資料源...")
    try:
        return fetch_from_yahoo()
    except Exception as e:
        print(f"[備援資料源也失敗] {e}")
        return None

def send_phone_alert(title, message, priority="urgent"):
    requests.post(
        NTFY_URL,
        data=message.encode("utf-8"),
        headers={
            "Title": title.encode("utf-8"),
            "Priority": priority,
            "Tags": "chart_with_upwards_trend,bell",
        },
        timeout=15,
    )

def main():
    now_tw = get_taipei_now()
    if now_tw.date() < datetime(2026, 11, 30).date():
        print("尚未到監控起始日 2026-11-30")
        return

    targets = get_active_targets(now_tw.year)
    index_val = fetch_taiex()
    if index_val is None:
        print("本次所有資料源皆無法取得加權指數，略過本次檢查")
        return

    print(f"[{now_tw.strftime('%Y-%m-%d %H:%M:%S')} TST] 加權指數：{index_val}")

    for label, (level, op) in targets.items():
        hit = (op == ">=" and index_val >= level) or (op == "<=" and index_val <= level)
        if hit:
            action_word = "站上" if op == ">=" else "跌破"
            msg = f"台股加權指數目前 {index_val:,.0f} 點，已{action_word}「{label}」點位 {level:,}！"
            print("發送通知：", msg)
            send_phone_alert("台股到價通知", msg, priority="urgent")

if __name__ == "__main__":
    main()
