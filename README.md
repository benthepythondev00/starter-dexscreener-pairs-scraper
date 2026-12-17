# DEX Screener Pairs Scraper Starter: Python and Node.js CLI for DEX Pair Search Data

Search DEX Screener trading pairs with the [DEX Screener Pairs Scraper Apify Actor](https://apify.com/benthepythondev/dexscreener-pairs-scraper) in one terminal command. Give it a search term such as `USDC` or `ethereum` and get one row per pair: `name`, `quotetoken_name`, `url`, `symbol`, `quotetoken_symbol`, `fdv`, `dexid`, `chainid`, `priceusd`, `marketcap`, `pairaddress`, `pricenative`, `paircreatedat`, `h1`, `source` and `scraped_at`, plus starter fields `token_pair`, `price_usd`, `pair_created_iso`, `pair_age_days`, `is_new_pair`, `dex_venue`, `fdv_marketcap_ratio` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies.

The Actor reads the public keyless `https://api.dexscreener.com/latest/dex/search?q=USDC` endpoint and saves at most `maxResults` rows (default 3, schema maximum 1000). The upstream search endpoint allows 300 requests per minute. You need only a free Apify API token. No DEX Screener account, login or browser is needed.

The upstream search response for `USDC` contained 30 pairs on December 17, 2026. A query with no matches returns an empty `pairs` list and the Actor fails the run with an explicit error. The run-sync API then answers HTTP 400 with `run-failed`, so both CLIs exit 1 and print the API error. The search term is required: DEX Screener answers a missing or empty `q` parameter with HTTP 400.

Last verified: December 17, 2026 against live Actor `wXlvErHsnxNmKfTgD`, build `1.0.1`, run `OaCcKxv4fGC4XBZgd` (3 rows).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the default 3 rows for `USDC` with Python:

```bash
python3 python/dexscreener_pairs_cli.py
```

4. Or run the same query with Node.js 18+:

```bash
node node/dexscreener_pairs_cli.mjs
```

5. Fetch 20 pairs for another query and write JSON plus CSV:

```bash
python3 python/dexscreener_pairs_cli.py --query ethereum --max-results 20 --output pairs.json --csv pairs.csv
```

Both commands print a JSON array of pair rows. Add `--output pairs.json` to save the full rows or `--csv pairs.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~dexscreener-pairs-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00905&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"USDC","maxResults":3}'
```

For 20 rows use `maxResults=20` and `maxTotalChargeUsd=0.06005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/dexscreener_pairs_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--query`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/dexscreener_pairs_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 USDC pair rows |
| `examples/sample-output.json` | Three real rows from live Actor run `OaCcKxv4fGC4XBZgd` on December 17, 2026 (dataset `wSZO802oMnPKDfwEG`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input validation, cost caps, derived pair fields, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, customer voice, upstream source behavior, DEX Screener data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing and sample run snapshot |
| `skills/dexscreener-pairs-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Query | `--query USDC` | `--query USDC` | DEX Screener search term sent as `q`. Default `USDC`. Must not be empty because the upstream API returns HTTP 400 without `q`. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum records saved by the Actor, 1 to 1000 (default 3). |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB (minimum 512, default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output pairs.json` | `--output pairs.json` | Write full rows to a file. |
| CSV file | `--csv pairs.csv` | `--csv pairs.csv` | Write the flat pair table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/dexscreener_pairs_cli.py --dry-run

# Search another term and write JSON plus CSV
node node/dexscreener_pairs_cli.mjs --query ethereum --max-results 10 --output eth.json --csv eth.csv

# Fetch 20 USDC pairs
python3 python/dexscreener_pairs_cli.py --query USDC --max-results 20

# Set a lower spending ceiling than the computed worst case
python3 python/dexscreener_pairs_cli.py --max-results 20 --max-charge 0.02
```

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `name` | Base token name from `baseToken.name`. |
| `quotetoken_name` | Quote token name from `quoteToken.name`. |
| `url` | DEX Screener pair page URL from the source. |
| `symbol` | Base token symbol from `baseToken.symbol`. |
| `quotetoken_symbol` | Quote token symbol from `quoteToken.symbol`. |
| `fdv` | Fully diluted valuation when the source provides it; `null` otherwise. |
| `dexid` | DEX identifier such as `dragonswap` or `uniswap`. |
| `chainid` | Chain identifier such as `seiv2`, `ink` or `xrpl`. |
| `priceusd` | USD price as the source returns it. The raw Actor value is a string such as `"1.0026"`. |
| `marketcap` | Market cap number when the source provides it; `null` otherwise. |
| `pairaddress` | Pair address or pool identifier on the chain. |
| `pricenative` | Price in the quote token as the source returns it, as a string. |
| `paircreatedat` | Pair creation time as Unix epoch milliseconds; `null` when the source omits it. |
| `h1` | One hour trading volume in USD from `volume.h1`; `null` when missing. |
| `source` | Constant `DEX Screener`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |

The starter adds fields that make a pair export easier to join, filter and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `token_pair` | `symbol/quotetoken_symbol` when both are non-empty, for example `USDC/WSEI`; `null` otherwise |
| `price_usd` | Numeric `priceusd` value, for example `1.0026`; `null` when missing or not numeric |
| `pair_created_iso` | `paircreatedat` converted to UTC ISO seconds, for example `2025-07-24T11:14:39Z`; `null` when missing or invalid |
| `pair_age_days` | Whole days between `paircreatedat` and `scraped_at`, clamped to 0; `null` when either time is missing or invalid |
| `is_new_pair` | `true` when `pair_age_days` is 7 or less; `false` when the creation time is missing or the pair is older |
| `dex_venue` | `chainid:dexid` when both exist, otherwise the single value, otherwise `null` |
| `fdv_marketcap_ratio` | `fdv / marketcap` rounded to 6 decimals, or `null` when either value is missing or `marketcap` is not positive |
| `records_returned` | Number of pair rows in the run |
| `unique_chains` | Number of distinct non-empty `chainid` values in the returned rows |
| `unique_dexs` | Number of distinct non-empty `dexid` values in the returned rows |
| `total_market_cap_usd` | Sum of numeric `marketcap` values across the returned rows |
| `total_h1_volume_usd` | Sum of numeric `h1` values across the returned rows |
| `new_pairs_returned` | Rows where `is_new_pair` is `true` |

The Actor stores the upstream pair values as it receives them. The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output. One consequence is that `priceusd` stays a string while `price_usd` is numeric, and the two can differ in JSON type.

## Query behavior, rate limits and empty results

The Actor sends `GET https://api.dexscreener.com/latest/dex/search` with `q` set to the trimmed `query` value, a 90 second timeout, a descriptive user agent and retries for transient timeouts and 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff.

- A missing or empty query is rejected by the starter before any Apify call because DEX Screener returns HTTP 400 for a search without `q`.
- A query with no matching pairs returns `{"schemaVersion":"1.0.0","pairs":[]}` from the source. The Actor treats that as no usable rows and fails the run with `DEX Screener returned no matching records. Check the input filters and try again.` The run-sync API then answers HTTP 400 with `run-failed`, so both CLIs exit 1 and print the API error.
- The Actor reads one search response and does not paginate. On December 17, 2026 the `USDC` response contained 30 pairs; the Actor saves the first `maxResults` rows in the order the source returned them.
- DEX Screener documents a rate limit of 300 requests per minute for the search endpoint on the [API reference](https://docs.dexscreener.com/api/reference).
- Some source rows have `paircreatedat: null` (observed in build `1.0.3` run `hpX9w7rhIKJ6vHEMJ` on December 17, 2026). For those rows `pair_created_iso` and `pair_age_days` are `null` and `is_new_pair` is `false`.
- The Actor returns one hour volume as `h1` only. It does not return five minute, six hour or 24 hour volume, price change percentages, transactions, liquidity or token metadata.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.003 | $0.0027 | $0.00255 | $0.0024 | $0.00225 | $0.0021 |

The Free plan price is $3.00 per 1,000 results. The Store page lists "from $2.40 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $2.10 per 1,000 results. The start event is charged once per GB of memory, minimum one event.

The starter requests `memory=512` so the start event is charged once and sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + maxResults * $0.003` on the Free plan. For the default `maxResults=3` the cap is `$0.00905`; for `maxResults=1` it is `$0.00305`; for `maxResults=20` it is `$0.06005`; for the schema maximum `maxResults=1000` it is `$3.00005`. The cap is a ceiling, not a fixed charge: Apify charges only for the result rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

A run with no matching pairs fails and saves no rows. Preview the request with `--dry-run` before spending.

## What the Actor does, and what it does not do

The Actor validates `maxResults` as an integer clamped to 1 to 1000 (default 3), sends a GET request to `https://api.dexscreener.com/latest/dex/search` with `q` from `query`, retries transient failures, maps 14 source paths into 16 output fields, slices the pairs list to `maxResults` and saves each row separately to the default dataset.

It does not return liquidity, 24 hour volume, buy and sell counts, price change percentages, OHLC candles, live trades, top traders, holder lists or token audit data. It does not paginate beyond one search response and does not accept a DEX Screener API key. It does not require a DEX Screener account, login or API key.

## Data rights and attribution

The Actor reads the public DEX Screener API without a key. The [DEX Screener API reference](https://docs.dexscreener.com/api/reference) documents the search endpoint and its 300 requests per minute limit. The [DEX Screener API Terms and Conditions](https://docs.dexscreener.com/api/api-terms-and-conditions) checked on December 17, 2026 state that the API may be used for non-commercial and commercial purposes subject to the agreement, that the license is limited, non-exclusive, non-transferable and revocable, that users may not use the API to build a product whose primary purpose competes directly with DEX Screener, and that users may not resell or make the API Services available to third parties. The general [DEX Screener Terms and Conditions](https://docs.dexscreener.com/privacy/terms-and-conditions) also apply to use of the platform.

Check the current API terms, rate limits and data rights before building a commercial product, publishing rows or reselling access. Preserve `source`, `scraped_at` and `url`, link back to the source pair page, and do not share data beyond your rights. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by DEX Screener or Apify.

## Who is this for?

Developers building a token pair dashboard, DEX pair monitor or screening tool; analysts tracking FDV, market cap and one hour volume across chains; data engineers exporting a quick CSV snapshot; and spreadsheet users who want normalized DEX Screener pair rows without writing an API client by hand.

## FAQ

### What is the DEX Screener Pairs Scraper API?

It is an Apify Actor that searches DEX Screener pairs for a query and returns normalized JSON rows. Each row contains `name`, `quotetoken_name`, `url`, `symbol`, `quotetoken_symbol`, `fdv`, `dexid`, `chainid`, `priceusd`, `marketcap`, `pairaddress`, `pricenative`, `paircreatedat`, `h1`, `source` and `scraped_at`. The starter adds `token_pair`, `price_usd`, `pair_created_iso`, `pair_age_days`, `is_new_pair`, `dex_venue`, `fdv_marketcap_ratio` and run-level totals.

### How many pairs does a search return?

The Actor reads one response from the DEX Screener search endpoint and saves at most `maxResults` pairs (default 3, schema maximum 1000). On December 17, 2026 the `USDC` response contained 30 pairs. The Actor does not paginate, so a larger result set requires multiple queries by token or chain.

### Why does an empty query fail?

DEX Screener answers `/latest/dex/search` without `q`, or with an empty `q`, with HTTP 400. The Actor retries only transient statuses, so it reports that the source did not return a usable response and the run fails. Both CLIs reject an empty `--query` before calling Apify and point you to a real search term such as `USDC` or `ethereum`.

### Why is `pair_age_days` null for some rows?

`pair_age_days` depends on `paircreatedat` and `scraped_at`. When DEX Screener omits `paircreatedat`, the raw field is `null`, `pair_created_iso` and `pair_age_days` are `null` and `is_new_pair` is `false`. The starter does not guess a creation time. The raw Actor sample from build `1.0.3` on December 17, 2026 included one row with `paircreatedat: null`.

### Why are `priceusd` and `price_usd` different?

`priceusd` is the raw Actor field and keeps the source string such as `"1.0026"`. `price_usd` is a starter derived field that parses the string into a JSON number for math and sorting. Both values are preserved.

### What does `is_new_pair` mean?

`is_new_pair` is `true` when `pair_age_days` is 7 or less, computed from `paircreatedat` and the row `scraped_at` timestamp. It is `false` when the pair is older than 7 days or when the creation time is missing or invalid.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the start event plus `$0.003` per result row ($3.00 per 1,000 results). The starter's default `maxResults=3` sets a worst-case cap of `$0.00905`, while `maxResults=20` sets `$0.06005` and `maxResults=1000` sets `$3.00005`. The Store page lists "from $2.40 / 1,000 results" on the Gold plan. Preview the request with `--dry-run` before running.

### Can I export the rows to CSV?

Yes. Add `--csv pairs.csv`. The CSV columns are `name, quotetoken_name, url, symbol, quotetoken_symbol, fdv, dexid, chainid, priceusd, marketcap, pairaddress, pricenative, paircreatedat, h1, source, scraped_at, token_pair, price_usd, pair_created_iso, pair_age_days, is_new_pair, dex_venue, fdv_marketcap_ratio, records_returned, unique_chains, unique_dexs, total_market_cap_usd, total_h1_volume_usd, new_pairs_returned`.

### Does the Actor need a DEX Screener account or API key?

No. The Actor reads the public `api.dexscreener.com` search endpoint without a DEX Screener key. You need only a free Apify API token. The DEX Screener API terms still apply to how you use and share the data.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify task with your `query` and `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

### Is this an official product of DEX Screener or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that read the public DEX Screener API. It is not affiliated with or endorsed by DEX Screener or Apify. Check the current DEX Screener terms, rate limits and data rights before commercial use or redistribution.

## Attribution and data source

- Apify Actor: [DEX Screener Pairs Scraper](https://apify.com/benthepythondev/dexscreener-pairs-scraper)
- Upstream endpoint used by the Actor: [api.dexscreener.com latest dex search](https://api.dexscreener.com/latest/dex/search?q=USDC)
- Upstream documentation: [DEX Screener API reference](https://docs.dexscreener.com/api/reference), [API Terms and Conditions](https://docs.dexscreener.com/api/api-terms-and-conditions) and [Terms and Conditions](https://docs.dexscreener.com/privacy/terms-and-conditions)
- Independent MIT-licensed starter, not an official DEX Screener or Apify product.

## Related links

- [DEX Screener Pairs Scraper on Apify Store](https://apify.com/benthepythondev/dexscreener-pairs-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/dexscreener-pairs-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/dexscreener-pairs-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [GeckoTerminal Pools Scraper](https://apify.com/benthepythondev/geckoterminal-pools-scraper)
- [CoinPaprika Market Scraper](https://apify.com/benthepythondev/coinpaprika-market-scraper)
- [Crypto Intelligence - CoinGecko Market Data](https://apify.com/benthepythondev/crypto-intelligence)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
