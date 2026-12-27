# Usage: python3 numbers_now.py past.json   Change over n days = price / close of the UTC day n days ago. btcHigh = against the record of 126,198 USD (October 2025); raise HIGH after a new record
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.request

HIGH = 126198


def load(address):
    time.sleep(.3)
    with urllib.request.urlopen(address, timeout=20) as answer:
        return json.load(answer)


def candles(path, count):
    found, to = {}, ""
    while len(found) < count:
        answer = load(f"https://api.upbit.com/v1/candles/{path}?market=KRW-XRP&count=200{to}")
        for d in answer:
            found[int(dt.datetime.fromisoformat(d["candle_date_time_utc"] + "+00:00").timestamp())] = [d["opening_price"], d["high_price"], d["low_price"], d["trade_price"], round(d["candle_acc_trade_volume"])]
        if len(answer) < 200:
            break
        to = "&to=" + min(d["candle_date_time_utc"] for d in answer) + "Z"
    return [[t] + found[t] for t in sorted(found)][-count:]


def numbers(past_file):
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    today, past = now.astimezone(dt.timezone.utc).date(), {}
    for coin, market in (("xrp", "KRW-XRP"), ("btc", "KRW-BTC")):
        days = load(f"https://api.upbit.com/v1/candles/days?market={market}&count=95")
        past[coin] = {d["candle_date_time_utc"][:10]: d["trade_price"] for d in days if d["candle_date_time_utc"][:10] < str(today)}
        if len(past[coin]) < 91:
            sys.exit(f"stopped: only {len(past[coin])} days of {market}")
    price = {t["market"]: t["trade_price"] for t in load("https://api.upbit.com/v1/ticker?markets=KRW-XRP,KRW-BTC")}
    usd = float(load("https://api.coinbase.com/v2/prices/BTC-USD/spot")["data"]["amount"])
    if usd > HIGH:
        sys.exit("stopped: Bitcoin is above HIGH, set the new record first")

    def change(coin, market, days):
        return round((price[market] / past[coin][str(today - dt.timedelta(days=days))] - 1) * 100)

    past["bars"] = {"at": int(now.timestamp()), "H1": candles("minutes/60", 400), "H4": candles("minutes/240", 400), "D": candles("days", 600)}
    pathlib.Path(past_file).write_text(json.dumps(past, separators=(",", ":")) + "\n")
    return {
        "at": now.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "price": round(price["KRW-XRP"], 1) if price["KRW-XRP"] % 1 else int(price["KRW-XRP"]),
        "btcUsd": round(usd / 100) * 100,
        "change": {"xrp7": change("xrp", "KRW-XRP", 7), "xrp30": change("xrp", "KRW-XRP", 30), "xrp90": change("xrp", "KRW-XRP", 90), "btc30": change("btc", "KRW-BTC", 30), "btcHigh": round((usd / HIGH - 1) * 100)},
    }


if __name__ == "__main__":
    print(json.dumps(numbers(sys.argv[1]), ensure_ascii=False, indent=1))
