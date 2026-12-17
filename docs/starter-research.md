# DEX Screener Pairs Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public DEX Screener search API, DEX Screener documentation, related Apify Store listings, live reviews and one live Actor run.

## Product facts

- Actor: `benthepythondev/dexscreener-pairs-scraper` (id `wXlvErHsnxNmKfTgD`), page https://apify.com/benthepythondev/dexscreener-pairs-scraper
- Live title: "DEX Screener Pairs Scraper"
- Actor stats from the live API on 2026-12-17 before this job's run: 130 total runs, 1 total user, 0 monthly users, 29 of 29 public runs succeeded in the last 30 days, no ratings or written reviews, 0 bookmarks. After run `OaCcKxv4fGC4XBZgd` the total was 131 runs.
- Created 2026-07-22T01:45:11.338Z, last modified 2026-11-26T00:40:13.899Z. Builds: `1.0.1` (`GSFTTupy096s9OLay`, 2026-07-22, tagged `latest`), `1.0.2` (`reWKqIk2h0zN1D04x`, 2026-11-10), `1.0.3` (`cq0nVe7NEpxcrCRzr`, 2026-11-26, previously tagged `beta`) and `1.0.4` (`4s1LgvIU83jijTwmN`, 2026-12-17, tagged `beta` by this job).
- Default run options on the Actor: build `latest`, timeout 300 seconds, memory 512 MB. The Actor package declares `minMemoryMbytes: 512`, so the starter pins `memory=512` and requires at least 512 MB.
- Input schema: `query` (string, default and prefill `USDC`) and `maxResults` (integer 1 to 1000, default and prefill 3). `required` is empty, but the upstream endpoint needs `q`, so the starter rejects an empty query.
- Output: one row per pair with `name`, `quotetoken_name`, `url`, `symbol`, `quotetoken_symbol`, `fdv`, `dexid`, `chainid`, `priceusd`, `marketcap`, `pairaddress`, `pricenative`, `paircreatedat`, `h1`, `source` and `scraped_at`.
- Live sample run used for example rows: run `OaCcKxv4fGC4XBZgd`, dataset `wSZO802oMnPKDfwEG`, started 2026-12-17T03:53:43.231Z, finished 2026-12-17T03:53:46.280Z, build `1.0.1` (`GSFTTupy096s9OLay`), SUCCEEDED, 3 rows for `{"query":"USDC","maxResults":3}`.
- Beta build pushed on 2026-12-17: build `1.0.4` (`4s1LgvIU83jijTwmN`). Cloud beta run `3uFvN5Zrhb9zqlggu` on build `1.0.4` SUCCEEDED with 3 rows (dataset `eaxZiuXiZjRmmKp7z`) for the default input `{"query":"USDC","maxResults":3}`. Build `1.0.4` also keeps the live source additions synced before the push (the review status message line and the related actors README block), so the branch no longer lags the deployed prefix.

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.003 | $0.0027 | $0.00255 | $0.0024 | $0.00225 | $0.0021 |

The Free plan price is $3.00 per 1,000 results. The Store page lists "from $2.40 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $2.10 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The pricing record started on 2026-07-22.

## Source behavior verified from dexscreener-pairs-scraper/apify-actor/src/main.py

- Validates `maxResults` as an integer clamped to 1 to 1000 (default 3). It takes `query` from the input and renders it into the GET parameter `q`.
- Sends `GET https://api.dexscreener.com/latest/dex/search` with `q` set to the query, a 90 second timeout, the user agent `benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)` and no proxy.
- Retries transient timeouts, 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff (2, 4 and 6 seconds). A missing response after retries raises `RuntimeError` with "DEX Screener did not return a usable response after retries." and fails the run.
- Parses `pairs` from the JSON response and maps 14 source paths into 14 data fields: `baseToken.name` to `name`, `quoteToken.name` to `quotetoken_name`, `url` to `url`, `baseToken.symbol` to `symbol`, `quoteToken.symbol` to `quotetoken_symbol`, `fdv` to `fdv`, `dexId` to `dexid`, `chainId` to `chainid`, `priceUsd` to `priceusd`, `marketCap` to `marketcap`, `pairAddress` to `pairaddress`, `priceNative` to `pricenative`, `pairCreatedAt` to `paircreatedat` and `volume.h1` to `h1`. Adds `source` (`DEX Screener`) and `scraped_at` (UTC ISO timestamp), then slices to `maxResults`.
- When the response yields no rows, raises `RuntimeError` with "DEX Screener returned no matching records. Check the input filters and try again." A helper pushes a `no_results` sentinel only when zero rows were pushed and the run did not fail; because the empty case raises first, a no-match run fails and saves no dataset row.
- A row is kept only when at least one data field is non-empty. Nullable fields stay `null` in the output; in particular `paircreatedat` was `null` for the second row of build `1.0.3` run `hpX9w7rhIKJ6vHEMJ` on 2026-12-17.
- Uses no proxy, no upstream key, no DEX Screener account and no pagination. It does not fetch liquidity, 24 hour volume, price change percentages, transaction counts, OHLC candles, trades, top traders, holders or token audit data.

## Live upstream probes (2026-12-17)

- `GET https://api.dexscreener.com/latest/dex/search?q=USDC` answered HTTP 200 with 30 pair objects. The first pair had `chainId: seiv2`, `dexId: dragonswap`, base token `USDC`, quote token `Wrapped SEI`, `priceUsd: 1.0026` and `volume.h1: 7219.69`.
- `GET https://api.dexscreener.com/latest/dex/search` without `q` answered HTTP 400 with body `Bad Request`.
- `GET https://api.dexscreener.com/latest/dex/search?q=` answered HTTP 400 with an HTML bad request page.
- `GET https://api.dexscreener.com/latest/dex/search?q=zzzznotarealtokenxyz` answered HTTP 200 with `{"schemaVersion":"1.0.0","pairs":[]}`.
- `https://docs.dexscreener.com/api/reference` answered HTTP 200 and documents the search endpoint as "Search for pairs matching query (rate-limit 300 requests per minute)".
- `https://docs.dexscreener.com/api/api-terms-and-conditions` and `https://docs.dexscreener.com/privacy/terms-and-conditions` answered HTTP 200.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `dexscreener` returned 25 listings in the first page. The four checked below are the direct pair or token scrapers with meaningful public usage; our Actor had 1 total user and 0 monthly users.

| Actor | Price on Free plan | Users (total / 30d) | Rating | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/muhammetakkurtt/dexscreener-scraper | $0.001 start plus $0.003 per token pair ($3.00 per 1,000; Gold $0.001 per pair) | 691 / 24 | 5.0 (6 reviews) | 80,764 total runs; 1,325 SUCCEEDED and 1 ABORTED in the last 30 days; richer pair fields and filters; created 2025-03-14 |
| https://apify.com/crypto-scraper/dexscreener-tokens-scraper | $0.01 start plus $0.0015 per token plus $0.01 end | 765 / 13 | 5.0 (4 reviews) | 310,469 total runs; 878 SUCCEEDED, 428 TIMED-OUT, 3 FAILED and 1 ABORTED in the last 30 days; created 2024-11-17 |
| https://apify.com/memo23/dexscreener-scraper | $0.005 start plus $0.005 per result ($5.00 per 1,000; Gold $0.004) | 20 / 0 | 4.48 (2 reviews) | 174 total runs; 1 SUCCEEDED in the last 30 days; created 2026-07-18 |
| https://apify.com/sourabhbgp/dexscreener-scraper | $0.002 per result ($2.00 per 1,000) | 10 / 0 | 5.0 (1 review) | 759 total runs; 1 SUCCEEDED in the last 30 days; 17 modes in one Actor; created 2026-03-22 |
| https://apify.com/benthepythondev/dexscreener-pairs-scraper | $0.00005 start plus $0.003 per result ($3.00 per 1,000; Gold $0.0024) | 1 / 0 | No ratings | This Actor; 130 runs before this job's run, 131 after; 16 output fields and a first-N search export |

Direct competitor pricing ranges from $0.0015 per token plus fixed start and end fees to $0.005 per result. Our $0.003 per result on Free matches the top listing's Free rate and is below memo23's $0.005; the top listing also has a lower start fee ($0.001 vs $0.00005) and more fields. The second listing's 428 TIMED-OUT runs out of 1,310 public runs in the last 30 days is the clearest reliability complaint visible in public stats.

## Voice of the customer

- Review on the top competitor, 5 stars by kekov75 on 2025-05-08: "It actually works. Kinda expensive, but I like it". Source: https://apify.com/muhammetakkurtt/dexscreener-scraper/reviews
- Review on the second competitor, 5 stars by pstemporowski on 2026-05-03: "Works well!". Source: https://apify.com/crypto-scraper/dexscreener-tokens-scraper/reviews
- memo23 (`4.48`, 2 reviews) and sourabhbgp (`5.0`, 1 review) have ratings but no written review text in the public review endpoint on 2026-12-17.
- The checked listings show two buyer concerns: price sensitivity ("Kinda expensive") and reliability at scale (428 timed-out runs on the second listing in 30 days). The starter answers both with an explicit per-run spending cap, a `--dry-run` preview, one request per run, a documented retry path and no proxy requirement.
- Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- The Actor calls the public DEX Screener API without a key. It does not scrape the DEX Screener website, bypass authentication or copy a competitor implementation.
- The [DEX Screener API Terms and Conditions](https://docs.dexscreener.com/api/api-terms-and-conditions) checked on 2026-12-17 state: commercial and non-commercial use are allowed subject to the agreement; the license is limited, non-exclusive, non-transferable, non-assignable and revocable; users may not use the API Services to construct, enhance or market a product or service whose primary purpose competes directly with DEX Screener or the API Services; users may not assign, sell, market, license or otherwise make the API Services or any portion available to third parties; DEX Screener retains ownership of the API Services and the data obtained through it; access can be suspended or terminated at any time.
- The [DEX Screener API reference](https://docs.dexscreener.com/api/reference) lists a 300 requests per minute rate limit for the search endpoint and 60 requests per minute for several other endpoints. The [Terms and Conditions](https://docs.dexscreener.com/privacy/terms-and-conditions) cover use of the platform.
- Every row preserves `source`, `scraped_at` and `url`. The README, SKILL and llms.txt state the resale and competing-product limits and link to the current terms. The starter links only to Apify pages, Apify API documentation and DEX Screener documentation. It copies no competitor code, branding, listing text or review content beyond short attributed review quotes in this research note.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli 1.15 accepts the package layout. The Actor source and Store listing text were not changed.

## Why a starter for this actor

- No public starter repository existed for this actor: `gh api repos/benthepythondev00/starter-dexscreener-pairs-scraper` returned 404 on 2026-12-17, and no dexscreener starter directory existed under `_marketing/ecosystem/`.
- The Actor had 1 total user and 0 monthly users while 29 of 29 public runs succeeded in the last 30 days. The top two direct listings have 691 and 765 total users and 80,764 and 310,469 runs, so the gap is discovery and first-run clarity, not source reliability.
- Live CLI checks on 2026-12-17: Python CLI run `YdEF6GHpJm05tlYUn` and Node.js CLI run `uc0FUlDPicCTElRcR` both returned 3 rows for `USDC` with 29-column CSV output; derived fields matched across both clients. No-match runs `KSiWfMNy8NXZS21Jq` and `kBC2ggSK5EDM2cs8V`, plus the direct API no-match run `vT7miETu8BbGUHhsp`, finished FAILED with 0 dataset rows and the run-sync API answered HTTP 400 with `run-failed`; both CLIs exited 1 and printed the API error.
- The default input returns 3 rows from a 30-row search response, and the search term is mandatory. The starter makes the search and empty-result behavior explicit, adds a cost cap preview, validates the query before spending, and derives pair fields that joins and exports usually need.
- The Actor returns 16 fields. The starter adds 7 per-row fields and 6 run-level fields.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `token_pair` | `symbol/quotetoken_symbol` when both are non-empty; `null` otherwise |
| `price_usd` | Numeric parse of `priceusd`; `null` when missing or not numeric |
| `pair_created_iso` | `paircreatedat` epoch milliseconds converted to UTC ISO seconds, for example `2025-07-24T11:14:39Z`; `null` when missing, non-positive or invalid |
| `pair_age_days` | Whole days between `paircreatedat` and `scraped_at`, clamped to 0; `null` when either time is missing or invalid |
| `is_new_pair` | `true` when `pair_age_days` is 7 or less; `false` when missing or older |
| `dex_venue` | `chainid:dexid` when both exist, otherwise the single value, otherwise `null` |
| `fdv_marketcap_ratio` | `fdv / marketcap` rounded to 6 decimals; `null` when either is missing or `marketcap` is not positive |
| `records_returned` | Number of pair rows in the run |
| `unique_chains` | Distinct non-empty `chainid` values in the returned rows |
| `unique_dexs` | Distinct non-empty `dexid` values in the returned rows |
| `total_market_cap_usd` | Sum of numeric `marketcap` values across the returned rows |
| `total_h1_volume_usd` | Sum of numeric `h1` values across the returned rows |
| `new_pairs_returned` | Rows with `is_new_pair` equal to `true` |

The CLIs trim and require a non-empty query, clamp `maxResults` to 1 to 1000, compute the Free-plan worst-case `maxTotalChargeUsd` from `maxResults` and memory, require memory of at least 512 MB, support JSON and CSV output with lowercase booleans, and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/dexscreener_pairs_cli.py --query USDC --max-results 20 --dry-run
node node/dexscreener_pairs_cli.mjs --query USDC --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/dexscreener-pairs-scraper
- https://apify.com/benthepythondev/dexscreener-pairs-scraper.md
- https://apify.com/benthepythondev/dexscreener-pairs-scraper/api/openapi
- https://apify.com/benthepythondev
- https://api.dexscreener.com/latest/dex/search?q=USDC
- https://docs.dexscreener.com/api/reference
- https://docs.dexscreener.com/api/api-terms-and-conditions
- https://docs.dexscreener.com/privacy/terms-and-conditions
- https://apify.com/muhammetakkurtt/dexscreener-scraper
- https://apify.com/muhammetakkurtt/dexscreener-scraper/reviews
- https://apify.com/crypto-scraper/dexscreener-tokens-scraper
- https://apify.com/crypto-scraper/dexscreener-tokens-scraper/reviews
- https://apify.com/memo23/dexscreener-scraper
- https://apify.com/sourabhbgp/dexscreener-scraper
- https://docs.apify.com/platform/actors/monetize/pay-per-event
