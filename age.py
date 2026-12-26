"""Prints how many minutes old a published prices.json is, or a large number when it can't be read.

Usage: python age.py URL
"""
import datetime
import json
import sys
import urllib.request

UNKNOWN = 9999


def minutes(snapshot, now):
    return int((now - datetime.datetime.fromisoformat(snapshot["fetchedAt"])).total_seconds() // 60)


def main():
    try:
        with urllib.request.urlopen(sys.argv[1], timeout=30) as response:
            print(minutes(json.load(response), datetime.datetime.now(datetime.timezone.utc)))
    except (OSError, ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        print(UNKNOWN)


if __name__ == "__main__":
    main()
