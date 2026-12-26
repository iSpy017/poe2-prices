# PoE2 prices

Fetches Path of Exile 2 prices from [poe.ninja](https://poe.ninja) about every half hour and publishes them as one file,
`prices.json`, on the `prices` branch. A personal overlay reads that file.

Items from the currency exchange carry `week`: their price a week ago, then on each of the last 7 days, today last, in
Divine Orbs. Days without trades are null.

This project isn't affiliated with or endorsed by Grinding Gear Games or poe.ninja.
