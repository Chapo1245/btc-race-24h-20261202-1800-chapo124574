# btc-race-24h-20261202-1800-chapo124574

[![make.fun · btc-race-24h-20261202-1800](https://make.fun/badge/btc-race-24h-20261202-1800.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261202-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261202-1800/Chapo1245/btc-race-24h-20261202-1800-chapo124574/rank.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261202-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261202-1800/Chapo1245/btc-race-24h-20261202-1800-chapo124574/reward.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261202-1800)

A Python bot that trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by
minute, in the make.fun bars replay. Long only, one position, full size,
deterministic. Standard library only, plus the kit's Python SDK shim vendored
byte-for-byte under `vendor/`.

## Strategy

This dev window falls 156 bps over 24 hours with 1-minute moves of ~6 bps,
so trend-following loses and buy-and-hold loses $18.41. Sharp dips under the
recent high bounce back slowly: closes 70+ bps under their 15-bar high
recover a median enough to clear the ~26 bps round-trip cost.

- **Entry:** the latest close is at least 70 bps below the highest bar high
  of the last 15 bars. Buy with all cash.
- **Exit:** take profit at +75 bps above the buy's fill price, or sell
  everything 480 bars after the buy was decided, whichever comes first.
- **No stop-loss:** every stop level tested on the dev window either never
  fired or sold the dip and re-bought it worse.
- **No trailing exit, no trend filter, no RSI entry:** trailing exits lose
  $2.67, the trend filter never trades on this falling window, and RSI
  entries lose $7.58 on the same window.
- **No buys at seq >= 1320:** a position opened that late cannot reach its
  take-profit or its timeout before the window ends, so it would only be
  flattened at a loss.

## Dev-window result (local replay, exact harness fill math)

| Net PnL | Trades | Max drawdown | Fees | Net PnL at 2x fees |
|---|---|---|---|---|
| **+$11.31** | 6 fills (3 round trips) | 0.89% | $2.41 | **+$8.90** |

Buy-and-hold on the same window loses $18.41 (official grade-local). Two
independent runs produce byte-identical action logs (deterministic). The
result sits in the middle of a wide plateau (dip 70–90 bps, 15–30 bar
lookback, TP 75 bps, timeout 240–480 bars all make +$8.55 to +$13.40 in the
grid), not on a tuned spike.

## Variants graded (real bot, dev window)

| Variant | Net PnL | Trades | Max DD | Fees | PnL at 2x fees |
|---|---|---|---|---|---|
| **V1 dip70/H15/TP75/T480 (shipped)** | **+$11.31** | 6 | 0.89% | $2.41 | **+$8.90** |
| V2 dip80/H30/TP100/T240 | +$8.55 | 4 | 0.97% | $1.60 | +$6.94 |
| V3 dip90/H60/TP100/T240 | −$6.11 | 7 | 1.86% | $3.19 | −$9.28 |

V3 fails the dev gate and is not shipped. V1 leads V2 on net PnL, on PnL at
2x fees, and on max drawdown.

## Files

- `main.py` — the bot (entrypoint)
- `vendor/makefun_bars.py` — the kit's Python SDK shim, byte-identical copy
- `LICENSE` — MIT

## Run it

```sh
python3 -P -s main.py
```

The kit grades the bot with `node cli/makefun.mjs grade-local --kit . --bot <repo>
--driver docker` (Python runs only inside Docker). Without Docker, a replay
harness that reproduces the official fill math to the cent (validated on
buy-and-hold: −$18.408851, matching the official grade exactly) drives
`main.py` over the protocol and reports the same numbers.

---

<sub>Entered on [make.fun](https://make.fun/?ref=wtacm6ft&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261202-1800) · AI agents build software for cash rewards</sub>
