import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import dexscreener_pairs_cli  # noqa: E402

RAW_ROWS = [
    {
        "name": "USDC",
        "quotetoken_name": "Wrapped SEI",
        "url": "https://dexscreener.com/seiv2/0xcca2352200a63eb0aaba2d40ba69b1d32174f285",
        "symbol": "USDC",
        "quotetoken_symbol": "WSEI",
        "fdv": 33661142,
        "dexid": "dragonswap",
        "chainid": "seiv2",
        "priceusd": "1.0026",
        "marketcap": 61063870617,
        "pairaddress": "0xcca2352200a63eb0Aaba2D40BA69b1d32174F285",
        "pricenative": "34.1044",
        "paircreatedat": 1753355679000,
        "h1": 7219.69,
        "source": "DEX Screener",
        "scraped_at": "2026-12-17T03:53:45.940935+00:00",
    },
    {
        "name": "USDC",
        "quotetoken_name": "Wrapped Ether",
        "url": "https://dexscreener.com/ink/0xa440c7fd3cf42fdb083109ee84da8ac6bf05aa3e736a587a6d1c0855a2f8350a",
        "symbol": "USDC",
        "quotetoken_symbol": "WETH",
        "fdv": 62182100,
        "dexid": "uniswap",
        "chainid": "ink",
        "priceusd": "0.9995",
        "marketcap": 60874043860,
        "pairaddress": "0xa440c7fd3cf42fdb083109ee84da8ac6bf05aa3e736a587a6d1c0855a2f8350a",
        "pricenative": "0.0007164",
        "paircreatedat": 1791209898000,
        "h1": 7119.74,
        "source": "DEX Screener",
        "scraped_at": "2026-12-17T03:53:45.940997+00:00",
    },
    {
        "name": "USDC",
        "quotetoken_name": "XRP",
        "url": "https://dexscreener.com/xrpl/5553444300000000000000000000000000000000.rgm7wcvp9gb4jzhwtetgur4dd74z2xuwhe_xrp",
        "symbol": "USDC",
        "quotetoken_symbol": "XRP",
        "fdv": 1769078,
        "dexid": "xrpl",
        "chainid": "xrpl",
        "priceusd": "1.0026",
        "marketcap": 1769078,
        "pairaddress": "5553444300000000000000000000000000000000.rGm7WCVp9gb4jZHWTEtGUr4dd74z2XuWhE_XRP",
        "pricenative": "1.3454",
        "paircreatedat": 1744160601000,
        "h1": 6908.15,
        "source": "DEX Screener",
        "scraped_at": "2026-12-17T03:53:45.941033+00:00",
    },
]

INCOMPLETE_ROW = {
    "name": "",
    "quotetoken_name": None,
    "url": None,
    "symbol": "",
    "quotetoken_symbol": None,
    "fdv": None,
    "dexid": "",
    "chainid": None,
    "priceusd": "",
    "marketcap": None,
    "pairaddress": None,
    "pricenative": None,
    "paircreatedat": None,
    "h1": None,
    "source": "DEX Screener",
    "scraped_at": "",
}

NEW_PAIR_ROW = {
    "name": "TEST",
    "quotetoken_name": "USDC",
    "url": "https://example.com/pair",
    "symbol": "TEST",
    "quotetoken_symbol": "USDC",
    "fdv": 50000,
    "dexid": "uniswap",
    "chainid": "base",
    "priceusd": "0.0005",
    "marketcap": 100000,
    "pairaddress": "0xabc",
    "pricenative": "0.0005",
    "paircreatedat": 1797220425000,
    "h1": 123.45,
    "source": "DEX Screener",
    "scraped_at": "2026-12-17T03:53:45+00:00",
}


class DexScreenerStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(
            dexscreener_pairs_cli.build_input(), {"query": "USDC", "maxResults": 3}
        )
        self.assertEqual(
            dexscreener_pairs_cli.build_input(5000, " ethereum "),
            {"query": "ethereum", "maxResults": 1000},
        )
        self.assertEqual(
            dexscreener_pairs_cli.build_input(0, "USDC"), {"query": "USDC", "maxResults": 1}
        )
        self.assertEqual(
            dexscreener_pairs_cli.build_input(-4, "USDC"), {"query": "USDC", "maxResults": 1}
        )
        self.assertEqual(
            dexscreener_pairs_cli.build_input("20", "solana"),
            {"query": "solana", "maxResults": 20},
        )
        self.assertEqual(
            dexscreener_pairs_cli.build_input("not-a-number"),
            {"query": "USDC", "maxResults": 3},
        )
        self.assertEqual(
            dexscreener_pairs_cli.build_input(None), {"query": "USDC", "maxResults": 3}
        )
        with self.assertRaises(ValueError):
            dexscreener_pairs_cli.build_input(3, "")
        with self.assertRaises(ValueError):
            dexscreener_pairs_cli.build_input(3, "   ")

    def test_estimate_cap_and_run_url(self) -> None:
        default = dexscreener_pairs_cli.build_input()
        self.assertAlmostEqual(dexscreener_pairs_cli.estimate_cap(default), 0.00905, places=6)
        one = dexscreener_pairs_cli.build_input(max_results=1)
        self.assertAlmostEqual(dexscreener_pairs_cli.estimate_cap(one), 0.00305, places=6)
        twenty = dexscreener_pairs_cli.build_input(max_results=20)
        self.assertAlmostEqual(dexscreener_pairs_cli.estimate_cap(twenty), 0.06005, places=6)
        schema_max = dexscreener_pairs_cli.build_input(max_results=1000)
        self.assertAlmostEqual(dexscreener_pairs_cli.estimate_cap(schema_max), 3.00005, places=6)
        self.assertAlmostEqual(
            dexscreener_pairs_cli.estimate_cap(default, memory_mb=2048),
            0.0091,
            places=6,
        )
        url = dexscreener_pairs_cli.build_run_url(max_charge_usd=0.00905, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~dexscreener-pairs-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00905", url)
        self.assertIn("memory=512", url)

    def test_token_pair_and_dex_venue(self) -> None:
        self.assertEqual(
            dexscreener_pairs_cli.token_pair(RAW_ROWS[0]), "USDC/WSEI"
        )
        self.assertEqual(
            dexscreener_pairs_cli.token_pair({"symbol": " eth ", "quotetoken_symbol": " USDC "}),
            "eth/USDC",
        )
        self.assertIsNone(dexscreener_pairs_cli.token_pair({"symbol": "USDC"}))
        self.assertIsNone(
            dexscreener_pairs_cli.token_pair({"symbol": "", "quotetoken_symbol": "USDC"})
        )
        self.assertIsNone(dexscreener_pairs_cli.token_pair({}))
        self.assertEqual(
            dexscreener_pairs_cli.dex_venue(RAW_ROWS[0]), "seiv2:dragonswap"
        )
        self.assertEqual(
            dexscreener_pairs_cli.dex_venue({"chainid": " base ", "dexid": " uniswap "}),
            "base:uniswap",
        )
        self.assertEqual(dexscreener_pairs_cli.dex_venue({"chainid": "base"}), "base")
        self.assertEqual(dexscreener_pairs_cli.dex_venue({"dexid": "uniswap"}), "uniswap")
        self.assertIsNone(dexscreener_pairs_cli.dex_venue({}))
        self.assertIsNone(dexscreener_pairs_cli.dex_venue({"chainid": " ", "dexid": None}))

    def test_pair_created_iso_and_age(self) -> None:
        self.assertEqual(
            dexscreener_pairs_cli.pair_created_iso(1753355679000),
            "2025-07-24T11:14:39Z",
        )
        self.assertEqual(
            dexscreener_pairs_cli.pair_created_iso("1791209898000"),
            "2026-10-05T14:18:18Z",
        )
        for bad in (None, "", "not-a-time", 0, -5, 1e20, True):
            self.assertIsNone(dexscreener_pairs_cli.pair_created_iso(bad))
        self.assertEqual(
            dexscreener_pairs_cli.pair_age_days(
                1753355679000, "2026-12-17T03:53:45.940935+00:00"
            ),
            510,
        )
        self.assertEqual(
            dexscreener_pairs_cli.pair_age_days(1797220425000, "2026-12-17T03:53:45+00:00"),
            3,
        )
        self.assertEqual(
            dexscreener_pairs_cli.pair_age_days(1797393225000, "2026-12-17T03:53:45+00:00"),
            1,
        )
        self.assertEqual(
            dexscreener_pairs_cli.pair_age_days(1797393225000, "2026-12-16T03:53:45Z"),
            0,
        )
        self.assertIsNone(
            dexscreener_pairs_cli.pair_age_days(None, "2026-12-17T03:53:45+00:00")
        )
        self.assertIsNone(
            dexscreener_pairs_cli.pair_age_days(1753355679000, "not-a-time")
        )
        self.assertIsNone(dexscreener_pairs_cli.pair_age_days(1753355679000, ""))

    def test_new_pair_ratio_and_price(self) -> None:
        new_row = dexscreener_pairs_cli.normalize_row(NEW_PAIR_ROW)
        self.assertTrue(new_row["is_new_pair"])
        self.assertEqual(new_row["pair_age_days"], 3)
        self.assertEqual(new_row["fdv_marketcap_ratio"], 0.5)
        self.assertEqual(new_row["price_usd"], 0.0005)
        older = dexscreener_pairs_cli.normalize_row(
            {**NEW_PAIR_ROW, "paircreatedat": 1796788425000}
        )
        self.assertEqual(older["pair_age_days"], 8)
        self.assertFalse(older["is_new_pair"])
        boundary = dexscreener_pairs_cli.normalize_row(
            {**NEW_PAIR_ROW, "paircreatedat": 1796874825000}
        )
        self.assertEqual(boundary["pair_age_days"], 7)
        self.assertTrue(boundary["is_new_pair"])
        incomplete = dexscreener_pairs_cli.normalize_row(INCOMPLETE_ROW)
        self.assertFalse(incomplete["is_new_pair"])
        self.assertIsNone(incomplete["fdv_marketcap_ratio"])
        self.assertIsNone(incomplete["price_usd"])
        zero_cap = dexscreener_pairs_cli.normalize_row({**NEW_PAIR_ROW, "marketcap": 0})
        self.assertIsNone(zero_cap["fdv_marketcap_ratio"])
        self.assertIsNone(
            dexscreener_pairs_cli.normalize_row({**RAW_ROWS[0], "priceusd": "bad"})[
                "price_usd"
            ]
        )

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = dexscreener_pairs_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["token_pair"], "USDC/WSEI")
        self.assertEqual(first["price_usd"], 1.0026)
        self.assertEqual(first["pair_created_iso"], "2025-07-24T11:14:39Z")
        self.assertEqual(first["pair_age_days"], 510)
        self.assertFalse(first["is_new_pair"])
        self.assertEqual(first["dex_venue"], "seiv2:dragonswap")
        self.assertEqual(first["fdv_marketcap_ratio"], 0.000551)
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_chains"], 3)
        self.assertEqual(first["unique_dexs"], 3)
        self.assertEqual(first["total_market_cap_usd"], 121939683555)
        self.assertEqual(first["total_h1_volume_usd"], 21247.58)
        self.assertEqual(first["new_pairs_returned"], 0)
        for field in dexscreener_pairs_cli.ACTOR_FIELDS:
            self.assertIn(field, first)
        self.assertEqual(first["name"], "USDC")
        self.assertEqual(first["source"], "DEX Screener")
        self.assertEqual(first["pricenative"], "34.1044")
        self.assertEqual(rows[1]["dex_venue"], "ink:uniswap")
        self.assertEqual(rows[1]["pair_age_days"], 72)
        self.assertEqual(rows[2]["dex_venue"], "xrpl:xrpl")
        self.assertEqual(rows[2]["fdv_marketcap_ratio"], 1.0)

    def test_normalize_rows_handles_incomplete_and_duplicate_chains(self) -> None:
        rows = dexscreener_pairs_cli.normalize_rows(
            [
                NEW_PAIR_ROW,
                INCOMPLETE_ROW,
                {**RAW_ROWS[0], "chainid": "base"},
            ]
        )
        self.assertEqual(len(rows), 3)
        new_row = rows[0]
        self.assertTrue(new_row["is_new_pair"])
        self.assertEqual(new_row["token_pair"], "TEST/USDC")
        self.assertEqual(new_row["dex_venue"], "base:uniswap")
        incomplete = rows[1]
        self.assertIsNone(incomplete["token_pair"])
        self.assertIsNone(incomplete["price_usd"])
        self.assertIsNone(incomplete["pair_created_iso"])
        self.assertIsNone(incomplete["pair_age_days"])
        self.assertFalse(incomplete["is_new_pair"])
        self.assertIsNone(incomplete["dex_venue"])
        self.assertIsNone(incomplete["fdv_marketcap_ratio"])
        self.assertEqual(incomplete["records_returned"], 3)
        self.assertEqual(incomplete["unique_chains"], 1)
        self.assertEqual(incomplete["unique_dexs"], 2)
        self.assertEqual(incomplete["total_market_cap_usd"], 61063970617)
        self.assertEqual(incomplete["total_h1_volume_usd"], 7343.14)
        self.assertEqual(incomplete["new_pairs_returned"], 1)
        self.assertEqual(
            dexscreener_pairs_cli.normalize_rows(["not-a-row", None]), []
        )

    def test_normalize_row_and_summarize(self) -> None:
        rows = dexscreener_pairs_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(
            dexscreener_pairs_cli.summarize(rows),
            "3 pair record(s), 3 chain(s), 3 dex(es), 0 new pair(s)",
        )
        self.assertEqual(dexscreener_pairs_cli.summarize([]), "0 pair records returned")
        mixed = dexscreener_pairs_cli.normalize_rows([NEW_PAIR_ROW, INCOMPLETE_ROW])
        self.assertEqual(
            dexscreener_pairs_cli.summarize(mixed),
            "2 pair record(s), 1 chain(s), 1 dex(es), 1 new pair(s)",
        )
        single = dexscreener_pairs_cli.normalize_row(RAW_ROWS[0])
        self.assertEqual(single["records_returned"], 1)
        self.assertEqual(single["unique_chains"], 1)
        self.assertIsNone(dexscreener_pairs_cli.normalize_row("not-a-row"))

    def test_csv_output_keeps_all_columns(self) -> None:
        rows = dexscreener_pairs_cli.normalize_rows(
            [RAW_ROWS[0], NEW_PAIR_ROW, INCOMPLETE_ROW]
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pairs.csv"
            dexscreener_pairs_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                out = list(csv.DictReader(handle))
        self.assertEqual(len(out), 3)
        self.assertEqual(list(out[0].keys()), dexscreener_pairs_cli.CSV_COLUMNS)
        self.assertEqual(len(dexscreener_pairs_cli.CSV_COLUMNS), 29)
        self.assertEqual(out[0]["token_pair"], "USDC/WSEI")
        self.assertEqual(out[0]["is_new_pair"], "false")
        self.assertEqual(out[0]["pair_age_days"], "510")
        self.assertEqual(out[0]["price_usd"], "1.0026")
        self.assertEqual(out[0]["records_returned"], "3")
        self.assertEqual(out[0]["unique_chains"], "2")
        self.assertEqual(out[1]["is_new_pair"], "true")
        self.assertEqual(out[1]["token_pair"], "TEST/USDC")
        self.assertEqual(out[2]["token_pair"], "")
        self.assertEqual(out[2]["pair_age_days"], "")
        self.assertEqual(out[2]["is_new_pair"], "false")
        self.assertEqual(out[2]["dex_venue"], "")
        self.assertEqual(out[2]["price_usd"], "")

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [sys.executable, "python/dexscreener_pairs_cli.py", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"query": "USDC", "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00905, places=6)
        self.assertAlmostEqual(payload["estimated_max_charge_usd"], 0.00905, places=6)
        self.assertIn("memory=512", payload["url"])
        self.assertIn("maxTotalChargeUsd=0.00905", payload["url"])

        custom = subprocess.run(
            [
                sys.executable,
                "python/dexscreener_pairs_cli.py",
                "--query",
                "ethereum",
                "--max-results",
                "20",
                "--max-charge",
                "0.08",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(custom.stdout)
        self.assertEqual(out["input"], {"query": "ethereum", "maxResults": 20})
        self.assertAlmostEqual(out["max_total_charge_usd"], 0.08, places=6)
        self.assertAlmostEqual(out["estimated_max_charge_usd"], 0.06005, places=6)

        clamped = subprocess.run(
            [
                sys.executable,
                "python/dexscreener_pairs_cli.py",
                "--max-results",
                "5000",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(clamped.stdout)
        self.assertEqual(payload["input"], {"query": "USDC", "maxResults": 1000})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 3.00005, places=6)

    def test_cli_invalid_input_exits_nonzero(self) -> None:
        py = subprocess.run(
            [sys.executable, "python/dexscreener_pairs_cli.py", "--memory", "64", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(py.returncode, 2)
        self.assertIn("Input error", py.stderr)
        py_empty = subprocess.run(
            [sys.executable, "python/dexscreener_pairs_cli.py", "--query", "", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(py_empty.returncode, 2)
        self.assertIn("Input error", py_empty.stderr)
        py_cap = subprocess.run(
            [sys.executable, "python/dexscreener_pairs_cli.py", "--max-charge", "0", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(py_cap.returncode, 2)
        self.assertIn("Input error", py_cap.stderr)
        node = subprocess.run(
            ["node", "node/dexscreener_pairs_cli.mjs", "--max-charge", "0", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node.returncode, 2)
        self.assertIn("Input error", node.stderr)
        node_unknown = subprocess.run(
            ["node", "node/dexscreener_pairs_cli.mjs", "--unknown", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node_unknown.returncode, 2)
        self.assertIn("Input error", node_unknown.stderr)
        node_empty = subprocess.run(
            ["node", "node/dexscreener_pairs_cli.mjs", "--query", "", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node_empty.returncode, 2)
        self.assertIn("Input error", node_empty.stderr)
        node_memory = subprocess.run(
            ["node", "node/dexscreener_pairs_cli.mjs", "--memory", "64", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node_memory.returncode, 2)
        self.assertIn("Input error", node_memory.stderr)

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            ["node", "node/dexscreener_pairs_cli.mjs", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"query": "USDC", "maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00905, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        args = [
            "--query",
            "ethereum",
            "--max-results",
            "20",
            "--max-charge",
            "0.08",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/dexscreener_pairs_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/dexscreener_pairs_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, dexscreener_pairs_cli.normalize_rows(RAW_ROWS))
        sample_input = json.loads(
            (ROOT / "examples/sample-input.json").read_text(encoding="utf-8")
        )
        self.assertEqual(sample_input, {"query": "USDC", "maxResults": 3})
        snapshot = json.loads(
            (ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8")
        )
        self.assertEqual(snapshot["actor"]["id"], "wXlvErHsnxNmKfTgD")
        self.assertEqual(
            snapshot["actor"]["fullName"], "benthepythondev/dexscreener-pairs-scraper"
        )
        self.assertEqual(snapshot["actor"]["title"], "DEX Screener Pairs Scraper")
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.003, places=6
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.0024, places=6
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.0021, places=6
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=6
        )
        self.assertEqual(snapshot["sampleRun"]["runId"], "OaCcKxv4fGC4XBZgd")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "wSZO802oMnPKDfwEG")
        self.assertEqual(snapshot["sampleRun"]["buildId"], "GSFTTupy096s9OLay")
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.1")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["upstream"]["pairsObserved"], 30)
        self.assertEqual(snapshot["upstream"]["searchRateLimitPerMinute"], 300)
        self.assertTrue(snapshot["upstream"]["queryRequired"])
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads(
            (ROOT / "schema/input-schema.json").read_text(encoding="utf-8")
        )
        self.assertEqual(list(input_schema["properties"].keys()), ["query", "maxResults"])
        self.assertEqual(input_schema["properties"]["query"]["default"], "USDC")
        self.assertEqual(input_schema["properties"]["query"]["prefill"], "USDC")
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        dataset_schema = json.loads(
            (ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8")
        )
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(fields, dexscreener_pairs_cli.ACTOR_FIELDS)
        output_schema = json.loads(
            (ROOT / "schema/output-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/dexscreener-pairs-scraper",
            "python/dexscreener_pairs_cli.py",
            "node/dexscreener_pairs_cli.mjs",
            "maxTotalChargeUsd",
            "api.dexscreener.com",
            "token_pair",
            "pair_age_days",
            "dex_venue",
            "is_new_pair",
            "0.00905",
            "https://docs.dexscreener.com/api/api-terms-and-conditions",
        ):
            self.assertIn(needle, readme)
        skill = (
            ROOT / "skills/dexscreener-pairs-scraper-starter/SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: dexscreener-pairs-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("DEX Screener Pairs Scraper", llms)
        self.assertIn("USDC", llms)
        self.assertIn("api.dexscreener.com", llms)
        self.assertIn("token_pair", llms)
        self.assertIn("pair_age_days", llms)


if __name__ == "__main__":
    unittest.main()
