#!/usr/bin/env node
// Zero-dependency CLI starter for the DEX Screener Pairs Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/dexscreener_pairs_cli.mjs
//   node node/dexscreener_pairs_cli.mjs --query ethereum --max-results 10
//   node node/dexscreener_pairs_cli.mjs --query USDC --max-results 20 --csv pairs.csv
//   node node/dexscreener_pairs_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~dexscreener-pairs-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/dexscreener-pairs-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_QUERY = "USDC";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.003;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const NEW_PAIR_DAYS = 7;

const ACTOR_FIELDS = [
  "name",
  "quotetoken_name",
  "url",
  "symbol",
  "quotetoken_symbol",
  "fdv",
  "dexid",
  "chainid",
  "priceusd",
  "marketcap",
  "pairaddress",
  "pricenative",
  "paircreatedat",
  "h1",
  "source",
  "scraped_at",
];

const DERIVED_FIELDS = [
  "token_pair",
  "price_usd",
  "pair_created_iso",
  "pair_age_days",
  "is_new_pair",
  "dex_venue",
  "fdv_marketcap_ratio",
  "records_returned",
  "unique_chains",
  "unique_dexs",
  "total_market_cap_usd",
  "total_h1_volume_usd",
  "new_pairs_returned",
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function buildInput(maxResults = DEFAULT_MAX_RESULTS, query = DEFAULT_QUERY) {
  let maxInt = Number.parseInt(String(maxResults), 10);
  if (Number.isNaN(maxInt)) maxInt = DEFAULT_MAX_RESULTS;
  const clamped = Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt));
  const text = query === null || query === undefined ? DEFAULT_QUERY : String(query).trim();
  if (!text) {
    throw new Error(
      "query must not be empty; DEX Screener search requires a term such as USDC or ethereum",
    );
  }
  return { query: text, maxResults: clamped };
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const results = Math.max(0, Number.parseInt(String(actorInput.maxResults ?? 0), 10) || 0);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + results * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function text(value) {
  if (value === null || value === undefined) return "";
  return String(value).trim();
}

function numberOrNull(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  const raw = String(value).trim();
  if (!raw) return null;
  const parsed = Number(raw);
  return Number.isFinite(parsed) ? parsed : null;
}

function parseIso(value) {
  if (value === null || value === undefined) return null;
  const raw = String(value).trim();
  if (!raw) return null;
  const millis = Date.parse(raw);
  return Number.isNaN(millis) ? null : millis;
}

function pairCreatedMs(value) {
  const ms = numberOrNull(value);
  if (ms === null || ms <= 0) return null;
  return ms;
}

function pairCreatedIso(value) {
  const ms = pairCreatedMs(value);
  if (ms === null) return null;
  const created = new Date(ms);
  if (Number.isNaN(created.getTime())) return null;
  return created.toISOString().replace(/\.\d{3}Z$/, "Z");
}

function pairAgeDays(pairCreatedAt, scrapedAt) {
  const ms = pairCreatedMs(pairCreatedAt);
  const scraped = parseIso(scrapedAt);
  if (ms === null || scraped === null) return null;
  const created = new Date(ms);
  if (Number.isNaN(created.getTime())) return null;
  return Math.max(0, Math.floor((scraped - created.getTime()) / 86400000));
}

function tokenPair(row) {
  const base = text(row.symbol);
  const quote = text(row.quotetoken_symbol);
  if (!base || !quote) return null;
  return `${base}/${quote}`;
}

function dexVenue(row) {
  const chain = text(row.chainid);
  const dex = text(row.dexid);
  if (chain && dex) return `${chain}:${dex}`;
  return chain || dex || null;
}

function fdvMarketcapRatio(row) {
  const fdv = numberOrNull(row.fdv);
  const cap = numberOrNull(row.marketcap);
  if (fdv === null || cap === null || cap <= 0) return null;
  return Number((fdv / cap).toFixed(6));
}

function rowFields(row) {
  const age = pairAgeDays(row.paircreatedat, row.scraped_at);
  return {
    token_pair: tokenPair(row),
    price_usd: numberOrNull(row.priceusd),
    pair_created_iso: pairCreatedIso(row.paircreatedat),
    pair_age_days: age,
    is_new_pair: age !== null && age <= NEW_PAIR_DAYS,
    dex_venue: dexVenue(row),
    fdv_marketcap_ratio: fdvMarketcapRatio(row),
  };
}

function runStats(rows) {
  const caps = rows.map((row) => numberOrNull(row.marketcap)).filter((v) => v !== null);
  const volumes = rows.map((row) => numberOrNull(row.h1)).filter((v) => v !== null);
  const chains = new Set(rows.map((row) => text(row.chainid)).filter(Boolean));
  const dexs = new Set(rows.map((row) => text(row.dexid)).filter(Boolean));
  return {
    records_returned: rows.length,
    unique_chains: chains.size,
    unique_dexs: dexs.size,
    total_market_cap_usd: caps.length
      ? Number(caps.reduce((sum, value) => sum + value, 0).toFixed(2))
      : 0,
    total_h1_volume_usd: volumes.length
      ? Number(volumes.reduce((sum, value) => sum + value, 0).toFixed(2))
      : 0,
    new_pairs_returned: rows.filter((row) => row.is_new_pair === true).length,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvValue(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  const raw = typeof value === "object" ? JSON.stringify(value) : String(value);
  if (/[",\r\n]/.test(raw)) return `"${raw.replaceAll('"', '""')}"`;
  return raw;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(row[column])).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 pair records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} pair record(s), ` +
    `${stats.unique_chains} chain(s), ` +
    `${stats.unique_dexs} dex(es), ` +
    `${stats.new_pairs_returned} new pair(s)`
  );
}

function parseArgs(argv) {
  const args = {
    query: DEFAULT_QUERY,
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--query", "query"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Search DEX Screener trading pairs with the DEX Screener Pairs Scraper Apify Actor.",
      "",
      "Options:",
      '  --query TEXT         DEX Screener search term such as USDC or ethereum (default "USDC")',
      "  --max-results N      Maximum pair records saved by the Actor, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB (minimum 512, default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-dexscreener-pairs-scraper/1.0",
        "X-IE-Probe": "1",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const body = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${body.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(body);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${body.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${body.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB) fail(`--memory must be at least ${MIN_MEMORY_MB}`);
  let payload;
  try {
    payload = buildInput(args.maxResults, args.query);
  } catch (error) {
    fail(error.message);
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
