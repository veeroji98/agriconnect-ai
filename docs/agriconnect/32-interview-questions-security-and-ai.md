# Interview questions • security and AI

## 17 • Why both PKCE and state?

The verifier ties code redemption to the initiating client. State correlates the response to the sign-in flow. Nonce ties the ID token to that authentication. Validate issuer, audience and signature as separate checks.

## 18 • Why protect a cookie session against CSRF?

The browser can attach its cookie automatically. The member API additionally requires the correct origin, custom header and session-specific CSRF for protected actions. HttpOnly prevents normal script reads of the cookie but does not neutralize script injection.

## 19 • What if two farmers know the same order ID?

Derive the subject from the session, load the order and resolve the lot owner. Only an authorized party sees it. Use two same-role fixtures and a third unrelated user. Random identifiers alone cannot authorize access.

## 20 • What would you log?

Correlation ID, release digest, route family, status, latency, safe error category and operation outcome. Keep credentials, redirect queries, address data, voice transcripts and raw forms out of logs. Audit operator actions with restricted access.

## 21 • How do you avoid leakage in forecasting?

Preserve chronological order and predict each held-out point using only earlier values. Select models on prior windows, then evaluate on new dates. Archive the feed as it existed then so later corrections cannot leak future knowledge.

## 22 • Why not use a language model for forecasts?

The pilot needs transparent units, dates and reproducible arithmetic with sparse data. A future language layer could explain a structured result. It should not invent a missing price, change source values or execute a purchase without confirmation.

## 23 • When does the dashboard abstain?

V42 uses up to twelve weekly points, requires at least seven, checks consecutive seven-day steps and skips stale quotes older than seven days. It rejects a gap over 14 days between the last weekly point and quote. Explain missing data separately from low prices.

## 24 • What is the metric beyond model error?

Measure forecast coverage, actual accepted rate, net return after freight, override rate and harm from poor recommendations. Compare outcomes by crop, grade and region. A lower aggregate error can hide worse results for smaller markets.

---

[Contents](README.md) · [Next chapter](33-interview-questions-reliability-and-leadership.md)
