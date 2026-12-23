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


def parse_exchange(data, category):
    divine = parse_rates(data["core"])[2]
    names = {i["id"]: i["name"] for i in data["items"] + data["core"]["items"]}
    return [
        {
            "name": names[line["id"]],
            "category": category,
            "divine": line["primaryValue"] * divine,
            # How many were traded, to tell a real price from one odd trade. poe.ninja gives the value traded.
            "traded": round((line.get("volumePrimaryValue") or 0) / line["primaryValue"], 1),
        }
        for line in data["lines"]
        if line.get("primaryValue") and line["id"] in names
    ]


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
    items, rates = [], None
    for kind in EXCHANGE:
        data = fetch(f"exchange/current/overview?{query}&type={kind}")
        rates = rates or parse_rates(data["core"])
        items += parse_exchange(data, kind)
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
