---
name: dexscreener-pairs-scraper-starter
description: Search DEX Screener trading pairs with the DEX Screener Pairs Scraper Apify Actor. Returns JSON rows with name, quotetoken_name, url, symbol, quotetoken_symbol, fdv, dexid, chainid, priceusd, marketcap, pairaddress, pricenative, paircreatedat, h1, source, scraped_at plus derived token_pair, price_usd, pair_created_iso, pair_age_days, is_new_pair, dex_venue, fdv_marketcap_ratio and run totals. Use for DEX pair search, CSV exports and agent workflows in Python or Node.js. No DEX Screener API key needed.
---

# DEX Screener Pairs Scraper Starter

## What this skill does

This skill runs the public [DEX Screener Pairs Scraper Apify Actor](https://apify.com/benthepythondev/dexscreener-pairs-scraper) and returns DEX Screener trading pairs for a search term as structured JSON. Each row carries `name`, `quotetoken_name`, `url`, `symbol`, `quotetoken_symbol`, `fdv`, `dexid`, `chainid`, `priceusd`, `marketcap`, `pairaddress`, `pricenative`, `paircreatedat`, `h1`, `source` and `scraped_at`, plus starter fields `token_pair`, `price_usd`, `pair_created_iso`, `pair_age_days`, `is_new_pair`, `dex_venue`, `fdv_marketcap_ratio`, `records_returned`, `unique_chains`, `unique_dexs`, `total_market_cap_usd`, `total_h1_volume_usd` and `new_pairs_returned`.

Use it when a task asks for DEX Screener pair search results, a DEX pair CSV export, or normalized token pair rows for a dashboard, spreadsheet, database or agent workflow. The Actor reads the public keyless `https://api.dexscreener.com/latest/dex/search` endpoint, so only a free Apify token is needed. The Actor saves at most `maxResults` rows (default 3, schema maximum 1000) from one search response.

It does not return liquidity, 24 hour volume, buy and sell counts, price change percentages, OHLC candles, live trades, top traders, holder or audit data. It does not paginate.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/dexscreener_pairs_cli.py --query USDC --max-results 10 --output pairs.json --csv pairs.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~dexscreener-pairs-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00905&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"USDC","maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/dexscreener_pairs_cli.mjs --query USDC --max-results 10 --output pairs.json --csv pairs.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `query` | string | DEX Screener search term sent as `q`. Actor default and prefill is `USDC`. Must not be empty: DEX Screener returns HTTP 400 for a missing or empty `q`. |
| `maxResults` | integer | 1 to 1000 pair records saved to the default dataset. Actor default and prefill is 3. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory`, `--token`, `--output`, `--csv` and `--dry-run`. `--memory` must be at least 512. `--dry-run` prints the request and charge cap without reading `APIFY_TOKEN`.

## Output fields

| Field | Meaning |
| --- | --- |
| `name` | Base token name from `baseToken.name`. |
| `quotetoken_name` | Quote token name from `quoteToken.name`. |
| `url` | DEX Screener pair page URL. |
| `symbol` | Base token symbol from `baseToken.symbol`. |
| `quotetoken_symbol` | Quote token symbol from `quoteToken.symbol`. |
| `fdv` | Fully diluted valuation when present. |
| `dexid` | DEX identifier such as `dragonswap` or `uniswap`. |
| `chainid` | Chain identifier such as `seiv2`, `ink` or `xrpl`. |
| `priceusd` | USD price as the source returns it, a string such as `1.0026`. |
| `marketcap` | Market cap when present. |
| `pairaddress` | Pair address or pool identifier. |
| `pricenative` | Price in the quote token as a string. |
| `paircreatedat` | Pair creation time in Unix epoch milliseconds, or `null`. |
| `h1` | One hour trading volume in USD from `volume.h1`. |
| `source` | Constant `DEX Screener`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |
| `token_pair` | `symbol/quotetoken_symbol` when both are non-empty, else `null`. |
| `price_usd` | Numeric `priceusd` value, or `null`. |
| `pair_created_iso` | `paircreatedat` as UTC ISO seconds such as `2025-07-24T11:14:39Z`, or `null`. |
| `pair_age_days` | Whole days between `paircreatedat` and `scraped_at`, clamped to 0, or `null`. |
| `is_new_pair` | `true` when `pair_age_days` is 7 or less, otherwise `false`. |
| `dex_venue` | `chainid:dexid` when both exist, otherwise the single value, otherwise `null`. |
| `fdv_marketcap_ratio` | `fdv / marketcap` rounded to 6 decimals, or `null` when invalid. |
| `records_returned` | Number of pair rows in the run. |
| `unique_chains` | Distinct non-empty `chainid` values in the returned rows. |
| `unique_dexs` | Distinct non-empty `dexid` values in the returned rows. |
| `total_market_cap_usd` | Sum of numeric `marketcap` values. |
| `total_h1_volume_usd` | Sum of numeric `h1` values. |
| `new_pairs_returned` | Rows where `is_new_pair` is `true`. |

## Cost rule

The Free Apify plan charges `$0.003` per result ($3.00 per 1,000 results) plus a `$0.00005` Actor Start event. Bronze is `$0.0027`, Silver `$0.00255`, Gold `$0.0024` ($2.40 per 1,000 from the Store page), Platinum `$0.00225` and Diamond `$0.0021` per result. The starter computes `maxTotalChargeUsd` from `maxResults` and memory, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default `maxResults=3` caps at `$0.00905`; `maxResults=20` caps at `$0.06005`; `maxResults=1000` caps at `$3.00005`. Apify charges only for rows actually saved.

## Limits and data quirks

The search endpoint accepts a required `q` query term and documents a 300 requests per minute limit. The Actor reads one response and slices the `pairs` list to `maxResults`; it does not paginate. On December 17, 2026 the `USDC` response contained 30 pairs. A query with no matches returns an empty `pairs` list and the Actor fails the run with an explicit error; no sentinel row is saved. `paircreatedat` can be `null`, in which case `pair_created_iso` and `pair_age_days` are `null` and `is_new_pair` is `false`. The source returns `priceusd` and `pricenative` as strings; the starter keeps them unchanged and adds numeric `price_usd`.

## Data rights

The Actor reads the public DEX Screener API without a key. See the [DEX Screener API reference](https://docs.dexscreener.com/api/reference), [DEX Screener API Terms and Conditions](https://docs.dexscreener.com/api/api-terms-and-conditions) and [DEX Screener Terms and Conditions](https://docs.dexscreener.com/privacy/terms-and-conditions) for current access and use terms. The API terms restrict resale and making the API available to third parties, restrict products that compete directly with DEX Screener, and grant a revocable non-exclusive license. Preserve `source`, `scraped_at` and `url` when republishing, link back to the pair page and check the current terms before commercial use.

## Files

- `python/dexscreener_pairs_cli.py` and `node/dexscreener_pairs_cli.mjs`: zero-dependency CLIs with `--query`, `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `OaCcKxv4fGC4XBZgd`
- `docs/starter-research.md`: live pricing, adjacent listings, customer voice, upstream behavior, data rights and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
