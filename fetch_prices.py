"""Reads poe.ninja's PoE2 economy data once and writes one prices.json for the overlay.

Usage: python fetch_prices.py OUTPUT [LEAGUE]

poe.ninja refreshes PoE2 data about hourly and asks desktop programs not to call it
directly, so this job is the only thing that does: https://poe.ninja/docs/api
"""
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://poe.ninja/poe2/api/economy"
EXCHANGE = [
    "Currency", "Fragments", "Abyss", "UncutGems", "LineageSupportGems", "Essences", "SoulCores", "Idols",
    "Runes", "Ritual", "Expedition", "Delirium", "Breach", "Verisium", "Forgemarks",
]
STASH = [
    "UniqueWeapons", "UniqueArmours", "UniqueAccessories", "UniqueFlasks", "UniqueCharms", "UniqueJewels",
    "UniqueSanctumRelics", "UniqueTablets", "PrecursorTablets",
]
WEEK_DAYS = 7


def get(path):
    time.sleep(0.5)
    request = urllib.request.Request(f"{BASE}/{path}", headers={"User-Agent": "Poe2OverlayPriceFetcher/0.2"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def parse_rates(core):
    """Returns exalted per divine, chaos per divine, and divine per one unit of the reference currency."""
    def per_primary(currency):
        return 1 if currency == core["primary"] else core["rates"][currency]

    divine = per_primary("divine")
    return per_primary("exalted") / divine, per_primary("chaos") / divine, divine


def parse_week(line, units):
    """Returns a line's price a week ago and on each of the last 7 days, today last, in the units' currency.

    poe.ninja gives percentages since a week ago, counted in the currency the item trades most in. That isn't always
    the reference currency, so each day needs that day's rate. Days without trades are None.
    """
    unit = units.get(line.get("maxVolumeCurrency"))
    changes = (line.get("sparkline") or {}).get("data") or []
    if not unit or len(changes) != WEEK_DAYS or changes[-1] is None or changes[-1] <= -100:
        return None
    # Today's price is known, so the others follow from it.
    today = line["primaryValue"] / unit[-1] / (100 + changes[-1])
    return [None if c is None or u is None else today * (100 + c) * u for c, u in zip([0, *changes], unit)]


def parse_units(data):
    """Returns the past week of each currency that others trade in, valued in Divine Orbs."""
    divine = parse_rates(data["core"])[2]
    units = {"divine": [1.0] * (WEEK_DAYS + 1)}
    lines = {line["id"]: line for line in data["lines"] if line.get("primaryValue")}
    for currency in ("chaos", "exalted", "chaos"):  # chaos again, in case it trades most in exalted
        if currency in lines and currency not in units:
            week = parse_week({**lines[currency], "primaryValue": lines[currency]["primaryValue"] * divine}, units)
            if week:
                units[currency] = week
    return units


def parse_exchange(data, category, units=None):
    divine = parse_rates(data["core"])[2]
    names = {i["id"]: i["name"] for i in data["items"] + data["core"]["items"]}
    items = []
    for line in data["lines"]:
        if not line.get("primaryValue") or line["id"] not in names:
            continue
        value = line["primaryValue"] * divine
        item = {
            "name": names[line["id"]],
            "category": category,
            "divine": value,
            # How many were traded, to tell a real price from one odd trade. poe.ninja gives the value traded.
            "traded": round((line.get("volumePrimaryValue") or 0) / line["primaryValue"], 1),
        }
        week = parse_week({**line, "primaryValue": value}, units or {})
        if week:
            item["week"] = [None if v is None else float(f"{v:.4g}") for v in week]
        items.append(item)
    return items


def parse_stash(data, category):
    divine = parse_rates(data["core"])[2]
    return [
        {
            "name": line["name"],
            "baseType": line.get("baseType"),
            "category": category,
            "divine": line["primaryValue"] * divine,
            "listings": line.get("listingCount"),
            "corrupted": bool(line.get("corrupted")),
            "variant": line.get("variant") or None,
        }
        for line in data["lines"]
        if line.get("primaryValue") and line.get("name")
    ]


def build(league, fetch=get):
    query = "league=" + urllib.parse.quote(league)
    items, rates, units = [], None, None
    for kind in EXCHANGE:
        data = fetch(f"exchange/current/overview?{query}&type={kind}")
        rates = rates or parse_rates(data["core"])
        units = units or parse_units(data)  # the first kind is Currency, which has them
        items += parse_exchange(data, kind, units)
    for kind in STASH:
        items += parse_stash(fetch(f"stash/current/item/overview?{query}&type={kind}"), kind)

    # The reference currency has no line of its own.
    exalted, chaos, _ = rates
    known = {i["name"] for i in items}
    for name, value in (("Divine Orb", 1), ("Exalted Orb", 1 / exalted), ("Chaos Orb", 1 / chaos)):
        if name not in known:
            items.append({"name": name, "category": "Currency", "divine": value})

    return {
        "league": league,
        "fetchedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "exaltedPerDivine": exalted,
        "chaosPerDivine": chaos,
        "items": items,
    }


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    league = sys.argv[2] if len(sys.argv) == 3 else get("leagues")[0]["id"]  # the first entry is the current league
    snapshot = build(league)
    temp = sys.argv[1] + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(temp, sys.argv[1])
    print(f"{league}: {len(snapshot['items'])} prices")


if __name__ == "__main__":
    main()
