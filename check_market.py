# Usage: python3 check_market.py market.json [published.json]   Same limits as goodMarket() in the page, which ignores a bundle that breaks them
import datetime as dt
import json
import pathlib
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))


def when(line):
    return dt.datetime.strptime(line, "%Y-%m-%dT%H:%M:%S+09:00").replace(tzinfo=KST)


def problems(m, before=None):
    wrong = []

    def check(ok, message):
        if not ok:
            wrong.append(message)


    def text(value, longest, name, shortest=1):
        check(isinstance(value, str) and shortest <= len(value) <= longest, f"{name}: text of {shortest} to {longest} characters expected")


    def number(value, low, high, name):
        check(isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high, f"{name}: number from {low} to {high} expected")


    def when(line):
        return dt.datetime.strptime(line, "%Y-%m-%dT%H:%M:%S+09:00").replace(tzinfo=KST)

    keys = {"kind", "schema", "at", "price", "fx", "btcUsd", "rate", "change", "signals", "hike", "escrow", "sum", "dates", "parts"}
    if set(m) != keys:
        return [f"missing {sorted(keys - set(m))}, unknown {sorted(set(m) - keys)}"]
    check(m["kind"] == "market" and m["schema"] == 1, "kind must be market, schema 1")
    at = when(m["at"])
    check(at <= dt.datetime.now(KST), "at is in the future")
    if before:
        check(at > when(before["at"]), "at must be later than the published bundle")
    number(m["price"], 1, 1e7, "price")
    number(m["fx"], 500, 5000, "fx")
    number(m["btcUsd"], 100, 1e8, "btcUsd")
    text(m["rate"], 16, "rate")
    for name in ("xrp7", "xrp30", "xrp90", "btc30", "btcHigh"):
        number(m["change"].get(name), -100, 10000, f"change.{name}")
    check(len(m["signals"]) <= 4, "at most 4 signals")
    for kind, line in m["signals"]:
        check(kind in ("up", "down", "warn"), f"signal kind {kind}")
        text(line, 24, "signal")
    if m["hike"] is not None:
        text(m["hike"]["text"], 40, "hike.text")
        number(m["hike"]["pct"], 0, 100, "hike.pct")
        text(m["hike"]["on"], 30, "hike.on")
    if m["escrow"] is not None:
        text(m["escrow"]["on"], 20, "escrow.on")
        number(m["escrow"]["freed"], .1, 100, "escrow.freed")
        number(m["escrow"]["locked"], 0, m["escrow"]["freed"], "escrow.locked")
    text(m["sum"], 200, "sum")
    # Only sum and signals are checked for these words; parts may quote opinions with their source
    for line in [m["sum"]] + [line for _, line in m["signals"]]:
        found = re.search(r"사거나|사야|살 때|팔아|팔 때|매수|매도|바닥|저점|고점|추천|기회", line)
        check(not found, f"'{found[0] if found else ''}' reads like advice: {line}")
    check(re.search(r"\d", m["sum"]), "sum needs at least one number")
    check(len(m["dates"]) <= 40, "at most 40 dates")
    # Pages before 2026-12-28 ignore a fifth entry. side: up = good outcome likelier, down = bad outcome likelier, even = neither
    for day, time, title, why, *lean in m["dates"]:
        check(len(lean) < 2, f"too many entries on {day}")
        if lean:
            side, words, reason = lean[0]
            check(side in ("up", "down", "even"), f"leaning side of {day}")
            text(words, 16, f"leaning words of {day}")
            text(reason, 60, f"leaning reason of {day}")
        dt.date.fromisoformat(day)
        check(re.fullmatch(r"([01]\d:[0-5]\d|2[0-3]:[0-5]\d)?", time), f"time of {day} must be HH:MM or empty")
        text(title, 30, f"title of {day}")
        text(why, 80, f"reason of {day}", 0)
    check(1 <= len(m["parts"]) <= 8, "1 to 8 parts")
    for title, body, sources in m["parts"]:
        text(title, 20, "part title")
        text(body, 400, f"text of {title}")
        text(sources, 100, f"sources of {title}")

    # Only the numbers shown as figures are compared; other numbers in the texts still need a person's eye
    words = " ".join(body for _, body, _ in m["parts"])
    for shown in (f"{m['price']:,g}원", f"{m['fx']:,.1f}원".replace(".0원", "원"), m["rate"]):
        check(shown in words, f"'{shown}' is on the screen but not in the texts")
    if m["hike"] is not None:
        check(f"{m['hike']['pct']:g}%" in words, f"'{m['hike']['pct']:g}%' is on the screen but not in the texts")
    everything = json.dumps(m, ensure_ascii=False)
    check(not re.search(r"[<>]|https?://|\S+@\S+\.\S+", everything), "no tags, links or email addresses")
    return wrong


if __name__ == "__main__":
    bundle = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    found = problems(bundle, json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")) if len(sys.argv) > 2 else None)
    if not found and dt.datetime.now(KST) - when(bundle["at"]) > dt.timedelta(hours=12):
        found.append("at is more than 12 hours old")
    if found:
        sys.exit("stopped:\n" + "\n".join(found))
    print(f"ok: {bundle['at']}, {len(bundle['dates'])} dates, {len(bundle['parts'])} parts")
