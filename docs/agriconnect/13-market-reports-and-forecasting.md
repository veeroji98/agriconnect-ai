# Market reports and forecasting

![Market reports and forecasting](diagrams/feed.png)

## Freshness is a chain

The upstream importer writes the local report. The host timer checks it roughly every minute while the host runs. A visible member tab with reports open polls a protected stamp about once per minute. These polls can add two cycles after arrival. Neither one fetches a new upstream observation. The browser may require reopening Crop intelligence to recalculate.

The source hash suppresses repeated processing. Validate dates, positive finite prices, field lengths and bounds. Use state, district, market, crop, grade and variety to detect missing or older series. The updater holds a file lock, writes a temporary file, flushes it and replaces the prior snapshot. A malformed update leaves the previous data accessible.

## What to instrument

Track observation date per series, importer completion, successful publication and last client refresh separately. A new file can contain old quotes. If a market disappears legitimately, review the change and version the catalogue. Silently removing the regression check would allow a partial feed to erase markets.

---

[Contents](README.md) · [Next chapter](14-explainable-decision-support.md)
