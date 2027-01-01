# Crypto risk data (free CSV, CC BY 4.0)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24693182.svg)](https://doi.org/10.5281/zenodo.24693182)

Also on [Hugging Face](https://huggingface.co/datasets/SignalCheckerHQ/crypto-risk-data) and [Kaggle](https://www.kaggle.com/datasets/signalcheckerhq/crypto-leverage-survival-and-leaderboard-luck).

Small datasets computed from public **Coinbase prices** (mostly 1-hour candles), made for people who want to check
trading claims with numbers instead of screenshots. All files are plain CSV, free to use, share and adapt
with credit.

| File | Rows | What it shows |
|---|---|---|
| [`data/leverage-survival-by-coin-2026-11.csv`](data/leverage-survival-by-coin-2026-11.csv) | 288 | For 8 coins, how often each leverage from 2x to 100x would have been liquidated by normal price swings |
| [`data/random-traders-oct-nov-2026.csv`](data/random-traders-oct-nov-2026.csv) | 500 | 500 coin-flip traders over two months: how much of a leaderboard is luck |
| [`data/leverage-nov-vs-dec-2026.csv`](data/leverage-nov-vs-dec-2026.csv) | 384 | 12 coins, November vs December 2026: share of hourly entries liquidated within 24 hours, 2x–100x, long and short |
| [`data/leverage-oct-vs-nov-2026.csv`](data/leverage-oct-vs-nov-2026.csv) | 384 | 12 coins, October vs November 2026: share of hourly entries liquidated within 24 hours, 2x–100x, long and short |
| [`data/altcoins-crash-december-2026.csv`](data/altcoins-crash-december-2026.csv) | 24 | 12 coins in the December 2026 crash: fall, recovery, and 2x–50x longs liquidated within 7 days (the year before vs Dec 1–11) |
| [`data/bitcoin-crash-december-2026.csv`](data/bitcoin-crash-december-2026.csv) | 650 | Bitcoin's December 2026 crash: drawdowns, two-day falls since 2015 and leverage liquidated (long format) |

## 1. Which leverage survived (`leverage-survival-by-coin-2026-11.csv`)

Coins: BTC, ETH, SOL, XRP, DOGE, ADA, AVAX, LINK. For each coin, every one of the last 1,000 closed hours
(Oct 15 – Nov 25, 2026) is taken as an entry at that hour's close, held **24 hours** or **168 hours** (one week),
long and short. A position counts as liquidated if the price moved against it by at least
`1/leverage − 0.5%` within the holding time (isolated margin, 0.5% maintenance margin), using each candle's
low (long) or high (short). Fees and funding are not included, so real liquidation can come a little earlier.

| Column | Meaning |
|---|---|
| `coin` | Coin symbol (priced in USD on Coinbase) |
| `side` | `long` or `short` |
| `hold_hours` | 24 or 168 |
| `leverage` | 2, 3, 5, 10, 20, 25, 50, 75 or 100 |
| `entries` | Number of hourly entries tested (1,000) |
| `share_liquidated` | Share of entries that would have been liquidated (0 to 1) |
| `first_entry_utc`, `last_entry_utc` | Date range of the entries |

Example: BTC long, held 24 hours: 0% liquidated at 5x, 1.1% at 10x, 21.1% at 25x, 57% at 50x.

## 2. Leaderboard luck (`random-traders-oct-nov-2026.csv`)

500 simulated traders with no skill at all, on real BTC-USD 1-hour prices. Each "month"
(Sep 26 – Oct 26 and Oct 26 – Nov 25, 2026, UTC) every trader makes 90 trades: a random 4-hour block,
long or short by coin flip, 3x leverage, 0.05% fee per side. Returns compound trade by trade.

| Column | Meaning |
|---|---|
| `trader_id` | 1–500 |
| `oct_return`, `nov_return` | Return for each month (0.25 = +25%) |
| `oct_rank`, `nov_rank` | Rank among the 500 that month (1 = best) |

What it shows: the October #1 made **+25.0%**, then finished November at **−48.2%** (rank 423 of 500).
Only 24 of 500 were in profit after fees in October. A leaderboard of random traders still has a "best trader".

## 3. October vs November 2026 (`leverage-oct-vs-nov-2026.csv`)

The data behind the report [November 2026: How Much Leverage Survived the Crypto Sell-off](https://signalcheckerhq.org/research/november-2026-leverage/)
(also in [Spanish](https://signalcheckerhq.org/es/research/november-2026-leverage/) and [Russian](https://signalcheckerhq.org/ru/research/november-2026-leverage/)).

Coins: BTC, ETH, SOL, XRP, DOGE, ADA, AVAX, LINK, LTC, DOT, SUI, XLM. One entry at the close of every hour,
October 1–31 (744 entries per coin) and November 1 – November 28, 11:00 UTC (660 entries, so each has a full day after it).
A position counts as liquidated if its liquidation price (isolated margin, 0.5% maintenance margin) was hit by the low (long)
or high (short) of any of the next 24 hourly candles. Fees and funding are not included.

| Column | Meaning |
|---|---|
| `coin` | Coin symbol (priced in USD on Coinbase) |
| `month` | `2026-10` or `2026-11` (month of the entries) |
| `side` | `long` or `short` |
| `leverage` | 2, 3, 5, 10, 20, 25, 50 or 100 |
| `pct_entries_liquidated_within_24h` | Share of entries liquidated within 24 hours, in percent |
| `hourly_entries` | Number of entries tested |

Example: BTC long at 20x was liquidated within 24 hours after 2.4% of October entries and 19.7% of November entries.

Rebuild: `python3 scripts/nov2026_fetch.py` (downloads Coinbase candles into the current folder), then
`python3 scripts/nov2026_analyze.py` (writes `results.json`). `scripts/nov2026_verify.py` is an independent numpy re-check
of the headline numbers.

## 3b. November vs December 2026 (`leverage-nov-vs-dec-2026.csv`)

The data behind the report [December 2026: How Much Leverage Survived the Crypto Crash Month](https://signalcheckerhq.org/research/december-2026-leverage/)
(also in [Spanish](https://signalcheckerhq.org/es/research/december-2026-leverage/) and [Russian](https://signalcheckerhq.org/ru/research/december-2026-leverage/)).
Same columns and method as section 3: one entry at the close of every hour, November 1–30 and December 1 until 24 hours before the end of the data
(each entry has a full day after it), liquidated if the liquidation price (isolated margin, 0.5% maintenance margin) was hit within the next 24 hourly candles,
windows counted by the clock (Coinbase sent no candle for Dec 19, 17:00 UTC). Fees and funding are not included.

Example: Bitcoin longs at 10x were liquidated within 24 hours after 1.5% of November entries and 7.4% of December entries (53 of 719 hourly entries, all from Dec 2–5).

Rebuild with `scripts/month_study_dec2026.py` (the exact script behind the page):

```bash
python3 scripts/month_study_dec2026.py fetch   2026-12 2027-01-01T00 dec   # Coinbase candles into ./dec
python3 scripts/month_study_dec2026.py analyze 2026-12 2027-01-01T00 dec
python3 scripts/month_study_dec2026.py verify  2026-12 2027-01-01T00 dec   # independent numpy recount, must print 0 mismatches
python3 scripts/month_study_dec2026.py stats   2026-12 2027-01-01T00 dec
python3 scripts/month_study_dec2026.py robust  2026-12 2027-01-01T00 dec   # 3-day moving-block bootstrap + Bitstamp cross-check
```

## 4. Altcoins in the December 2026 crash (`altcoins-crash-december-2026.csv`)

The data behind [Altcoins in the December 2026 Crash](https://signalcheckerhq.org/research/altcoins-crash-december-2026/)
(also in [Spanish](https://signalcheckerhq.org/es/research/altcoins-crash-december-2026/) and [Russian](https://signalcheckerhq.org/ru/research/altcoins-crash-december-2026/)).

12 coins (BTC, ETH, SOL, XRP, DOGE, ADA, AVAX, LINK, LTC, DOT, SUI, XLM), Coinbase USD hourly candles. Two rows per coin:
`window` = the 12 months before December (entries 2025-12-01 to 2026-11-23, so every 7-day hold ends before December) or the entries of Dec 1–11, 2026.
A long opened at an hour's close counts as liquidated if its liquidation price (isolated margin, 0.5% maintenance on entry value) was hit by a low in the next 7 days (168 hours). Fees and funding are not included.

Main columns: `fall_to_low_pct` (Nov 30 close to the December low), `last_vs_nov30_pct`, `bounce_from_low_pct`, `lowest_since_coinbase_daily`,
`liq_2x_pct` … `liq_50x_pct` (share of entries liquidated within 7 days, in percent), `max_leverage_no_liquidation` (highest whole leverage with no liquidated entry in that window), and `kraken_*` cross-check columns.

Example: Bitcoin fell 31.5% to its Dec 5 low, the most of the 12 coins; 10x longs on Bitcoin were liquidated within 7 days after 11.3% of the entries in the year before and 54.4% of the entries opened Dec 1–11.

## 5. Bitcoin's December 2026 crash (`bitcoin-crash-december-2026.csv`)

The tables behind [Bitcoin's December 2026 Crash in Numbers](https://signalcheckerhq.org/research/bitcoin-crash-december-2026/), in long format (`table`, `key`, `side`, `leverage`, `value`, `note`).

## Related: Bitcoin's December 2026 crash

[Bitcoin's December 2026 Crash in Numbers](https://signalcheckerhq.org/research/bitcoin-crash-december-2026/) (also in [Spanish](https://signalcheckerhq.org/es/research/bitcoin-crash-december-2026/) and [Russian](https://signalcheckerhq.org/ru/research/bitcoin-crash-december-2026/)) uses the same liquidation method on 11 years of Coinbase prices. Its data: [data.csv](https://signalcheckerhq.org/research/bitcoin-crash-december-2026/data.csv) (CC BY 4.0). Which leverage survived the latest drop on 12 coins, updated twice a day: [Crash Check](https://signalcheckerhq.org/crash-check/).

## Rebuild the files

```bash
pip install numpy
python3 scripts/random_traders.py          # writes random-traders-oct-nov-2026.csv
python3 scripts/leverage_survival.py 2026-11-26T16:00   # writes leverage-survival-by-coin-2026-11.csv
```

The scripts download the candles from Coinbase's public API (no key). Coinbase sometimes revises old candles,
so a rerun can differ slightly from the published files: in a check on Nov 26, 2026 the October returns were
identical, November returns differed by at most 0.17 percentage points, and `share_liquidated` by at most
0.025. The headline results above were unchanged.

### Monthly study script

`scripts/month_study.py` runs the same method for any month against the month before:

```bash
python3 scripts/month_study.py 2026-12            # December vs November (fetches Coinbase candles)
python3 scripts/month_study.py 2026-11 --cutoff 2026-11-29T12   # rebuilds the November study
```

It writes `leverage-<prev>-vs-<month>.csv` (same columns as `data/leverage-oct-vs-nov-2026.csv`) and `results-<month>.json`. A rebuild of November on Nov 30, 2026 gave the same headline numbers (BTC 20x long 2.4% → 19.7%); single cells differed by at most 1.0 point because Coinbase revises some old candles.

## License and credit

- Data (`data/`): [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0).
  Credit: "SignalCheckerHQ (signalcheckerhq.org/data/)".
- Scripts (`scripts/`): MIT License.

Past prices, not forecasts. Nothing here is financial advice.

Made by [SignalCheckerHQ](https://signalcheckerhq.org/data/). The same leverage check for any coin, live:
[leverage survival check](https://signalcheckerhq.org/leverage-survival-calculator/).

## Notebooks

[`notebooks/leverage-november-2026.ipynb`](notebooks/leverage-november-2026.ipynb): reads the CSVs and shows the main results with charts (Bitcoin longs October vs November, 20x longs on 12 coins, longs vs shorts, leaderboard luck).

[`notebooks/leverage-december-2026-crash.ipynb`](notebooks/leverage-december-2026-crash.ipynb): the December 2026 crash on 12 coins (fall to the low, longs liquidated within 7 days by leverage vs the 12 months before, the highest leverage with no liquidation, Bitcoin's distance from its record).

[`notebooks/leverage-december-2026-month.ipynb`](notebooks/leverage-december-2026-month.ipynb): November vs December 2026 on 12 coins (Bitcoin longs by leverage, 10x longs by coin, the 12-coin average by leverage, longs vs shorts), from `leverage-nov-vs-dec-2026.csv`.

## How to cite

SignalCheckerHQ (2026). *Crypto risk data*, version 2026.12 [dataset]. Zenodo. https://doi.org/10.5281/zenodo.25855252

To always point to the latest version, use https://doi.org/10.5281/zenodo.24693182.
