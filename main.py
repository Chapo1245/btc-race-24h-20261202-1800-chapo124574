"""Dip-bounce cbBTC/USDC bot for make.fun btc-race-24h-20261202-1800.

Long only, one position, full size, deterministic. Reads one 1-minute bar
per batch over the agent-fun/bars-replay/v1 protocol and answers with at
most one order per batch.

Idea, from the dev window itself: this window falls 156 bps over 24 hours
with 1-minute moves of ~6 bps, so trend-following loses and holding loses.
Sharp dips under the recent high bounce back slowly, so the bot buys a dip
and sells into the bounce, or on a long timeout.

  Entry: latest close at least DIP_BPS below the highest bar high of the
         last LOOKBACK bars. Buy with all cash.
  Exit:  sell everything at TP_BPS above the buy's fill price, or
         TIMEOUT_BARS bars after the buy was decided, whichever first.
  No stop-loss: on this window every stop level tested either never fired
  or sold the dip and re-bought it worse.
  No buys at seq >= CUTOFF_SEQ: a position opened that late cannot reach
  its take-profit or its timeout before the window ends, so it would only
  be flattened at a loss.

Standard library only, plus the kit's Python SDK shim vendored under
vendor/. No network, no wall clock, no files outside the repo. All
arithmetic is integer; the only state is the bar history and the entry
fill, so two runs on the same data answer byte-identically.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Strategy parameters (dev-window plateau: dip 70-90, lookback 15-30,
# TP 75, timeout 240-480 all clear the gate; these are the middle of it).
DIP_BPS = 70
LOOKBACK = 15
TP_BPS = 75
TIMEOUT_BARS = 480
CUTOFF_SEQ = 1320
MAX_SLIP_BPS = 200
BPS = 10_000


class DipBounce:
    """One dip-buy position at a time, tracked from the fills we are sent."""

    def __init__(self):
        self.closes = []
        self.highs = []
        self.entry_price = None  # fill price of the open buy, price-scale ints
        self.entry_seq = None    # seq the buy was decided on

    def note_fills(self, batch):
        """Record the fill price/seq of any buy that landed on this batch."""
        for fill in batch.get("fills", []):
            if fill.get("symbol") != SYMBOL or fill.get("status") != "filled":
                continue
            if fill.get("side") == "buy":
                self.entry_price = int(fill["price"])
                # The fill landed on this batch, so the buy was decided on
                # the previous batch.
                self.entry_seq = batch["seq"] - 1

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        self.note_fills(batch)
        bar = state.latest.get(SYMBOL)
        if bar is None:
            return []
        close = int(bar["c"])
        high = int(bar["h"])
        self.closes.append(close)
        self.highs.append(high)

        holding = state.positions.get(SYMBOL)
        if holding is not None and holding.qty > 0:
            return self._maybe_sell(state, close)
        return self._maybe_buy(state, close)

    def _maybe_buy(self, state, close):
        if state.seq >= CUTOFF_SEQ:
            return []
        if len(self.closes) < LOOKBACK:
            return []
        recent_high = max(self.highs[-LOOKBACK:])
        dip = (recent_high - close) * BPS // recent_high
        if dip < DIP_BPS:
            return []
        notional = min(state.cash, state.weight_room(SYMBOL))
        if notional < 1_000_000:
            return []
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": notional,
            "max_slippage_bps": MAX_SLIP_BPS,
        }]

    def _maybe_sell(self, state, close):
        holding = state.positions[SYMBOL]
        entry = self.entry_price if self.entry_price else close
        gain = (close - entry) * BPS // entry
        if self.entry_seq is None:
            # Holding without a recorded fill (cannot happen from our own
            # buys, which always report one): do not trust the position to
            # the timeout, sell now rather than ride it to the flatten.
            held_bars = TIMEOUT_BARS
        else:
            held_bars = state.seq - self.entry_seq
        if gain >= TP_BPS or held_bars >= TIMEOUT_BARS:
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": holding.qty,
                "max_slippage_bps": MAX_SLIP_BPS,
            }]
        return []


def main():
    bot = DipBounce()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
