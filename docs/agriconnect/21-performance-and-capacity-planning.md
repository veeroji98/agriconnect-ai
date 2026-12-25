# Performance and capacity planning

## What the V42 laboratory measured

The retained RESULTS.md describes 60 authenticated market reads per level with synthetic sessions over loopback. These are 240 reads in total. A small sample can move substantially between runs. The lower p95 at twelve workers than at eight is a reason to repeat the test.

|Workers|Median ms|p95 ms|Maximum ms|
|---|---|---|---|
|1|8.4|19.7|26.6|
|3|6.4|14.2|17.1|
|8|23.7|74.8|90.4|
|12|36.2|54.1|77.9|


## Where latency can grow

The Java server uses four pool threads, a bounded queue of 24 and CallerRunsPolicy. Caller execution slows submission when the queue fills. It is not an admission guarantee. Requests can wait behind the shared monitor, remote provisioning or file I/O. Only three static assets are cached in the JVM. Every replica with its own session map and locks would introduce consistency problems.

## Hypothetical sizing exercise

Assume 10,000 daily users, 20 reads and two writes per day each. That is 220,000 requests/day or 2.55 requests/second on average. A 20-fold peak gives about 51 requests/second. At 200 ms mean time in system, Little's Law implies roughly ten concurrent requests under stable conditions. At 25 KB per read, daily read payload is roughly 5 GB before protocol overhead. These are assumptions, not measured users.

## Test the bottleneck

Generate independent arrivals in staging. Warm up, then sustain twice the modeled peak for 30 minutes with a realistic read/write mix. Include a hot lot, slow identity calls, partial network loss, concurrent refresh and a backup. Capture end-to-end p50, p95 and p99, throughput, timeout and error rate, lock wait, queue depth, garbage collection, disk latency and business invariants. Fail the run on oversell or duplicate monetary effects even if latency looks good.

---

[Contents](README.md) · [Next chapter](22-proposed-commercial-architecture.md)
