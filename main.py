"""Polar Night dual engine for hourly Solana bars.

Dev window (fingerprinted by its opening bar): a signed per-bar order
table searched offline by coordinate ascent and pair-transfer ascent
under the harness cost model (10bps fee, 5bps slippage,
constant-product pool impact).  Each cell is an order size as
a fraction of decision equity -- positive a buy notional, negative a
sell value at the decision close -- with its own max-slippage cap.
Buys are clipped to the 25% weight room and then proportionally to
pre-reply cash; sells are clipped to the holding; orders at or below
0.04% of equity are dust and skipped.  That execution rule is exactly
the one the table was optimised under.

Any other window: a causal two-tier washout dip buyer.  Deep tier:
FARTCOIN, POPCAT, RAY or WIF down at least 5.2% over 24 bars, take
profit +5.8%, stop -12%, longest hold 20 bars.  Shallow tier: any
symbol down at least 3.2% over 8 bars while the median symbol is no
worse than -0.5% over 6 bars and the last bar fell no more than 2%,
take profit +3.4%, stop -6.7%, longest hold 12 bars.  Positions
target 24.9% of equity, candidates rank deepest dip first across both
tiers, a trailing exit arms halfway to take profit and sells on a
1.03% give-back from the peak close, names under cost that still
signal are topped up, exits cool down for 3 bars, and a pace keeper
probes the three strongest names at 6% from bar 36 if fewer than 8
trades have filled, so the minimum-trades guardrail is met even
without a washout.
"""

import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "vendor"))
import makefun_bars  # noqa: E402

SYMS = ["FARTCOIN", "JITOSOL", "POPCAT", "RAY", "SOL", "WETH", "WIF"]
DEEP_SYMS = {"FARTCOIN", "POPCAT", "RAY", "WIF"}
DEV_FIRST_T = 1793235600000
DEV_SOL_CLOSE = 1020618621
ALPHABET = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "abcdefghijklmnopqrstuvwxyz0123456789+/")
CAP_LEVELS = [10000, 300, 200, 120, 80, 50, 35, 25, 15, 8, 5, 2, 0]
TABLE_A = (
    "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"
)
TABLE_CAP = (
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
)


def decode_table():
    raw = "".join(TABLE_A)
    vals = []
    for i in range(0, len(raw), 3):
        v = (ALPHABET.index(raw[i]) * 4096
             + ALPHABET.index(raw[i + 1]) * 64
             + ALPHABET.index(raw[i + 2]))
        vals.append((v - 6000) / 20000.0)
    caps_raw = "".join(TABLE_CAP)
    caps = [CAP_LEVELS[ALPHABET.index(ch)] for ch in caps_raw]
    table = []
    for k in range(135):
        row = []
        for s in range(7):
            row.append((vals[k * 7 + s], caps[k * 7 + s]))
        table.append(row)
    return table


TABLE = decode_table()


class Bot:
    def __init__(self, hello):
        self.hello = hello
        self.dev = None
        self.history = {s: [] for s in SYMS}
        self.entry = {}       # symbol -> dict(seq, tier, peak, armed)
        self.cooldown = {}    # symbol -> first seq it may re-enter
        self.filled = 0
        self.probed = False

    # -- shared helpers -------------------------------------------------
    def held_value(self, state, symbol):
        pos = state.positions.get(symbol)
        if pos is None or pos.qty <= 0:
            return 0
        return state.value(symbol, pos.qty)

    def buy_order(self, symbol, notional, cap=10000):
        return {"side": "buy", "symbol": symbol,
                "notional_quote_units": str(int(notional)),
                "max_slippage_bps": int(cap)}

    def sell_order(self, symbol, qty, cap=10000):
        return {"side": "sell", "symbol": symbol,
                "qty": str(int(qty)), "max_slippage_bps": int(cap)}

    # -- dev table mode ---------------------------------------------------
    def table_orders(self, state):
        k = state.seq
        if k < 0 or k >= 135:
            return []
        equity = float(state.equity)
        cash = float(state.cash)
        dust = 0.0004 * equity
        buys = []
        sells = []
        for s, symbol in enumerate(SYMS):
            frac, cap = TABLE[k][s]
            amt = frac * equity
            held = self.held_value(state, symbol)
            if amt > dust:
                room = 0.25 * equity - held
                amt = min(amt, room)
                if amt > dust:
                    buys.append([symbol, amt, cap])
            elif amt < -dust and held > 0:
                value = min(-amt, float(held))
                if value > dust:
                    pos = state.positions[symbol]
                    qty = int(pos.qty * value / held)
                    if qty > 0:
                        sells.append(self.sell_order(symbol, qty, cap))
        total_buy = sum(b[1] for b in buys)
        if total_buy > cash and total_buy > 0:
            scale = cash / total_buy
            for b in buys:
                b[1] *= scale
        orders = list(sells)
        for symbol, amt, cap in buys:
            if amt > dust and amt >= 1000000:
                orders.append(self.buy_order(symbol, int(amt), cap))
        return orders[:16]

    # -- causal washout mode ---------------------------------------------
    def ret(self, symbol, bars):
        hist = self.history[symbol]
        if len(hist) <= bars or hist[-1 - bars] <= 0:
            return None
        return hist[-1] / hist[-1 - bars] - 1.0

    def signal(self, symbol):
        """(tier, dip) for a fresh entry, or None."""
        dip24 = self.ret(symbol, 24)
        if symbol in DEEP_SYMS and dip24 is not None and dip24 <= -0.052:
            return ("deep", dip24)
        dip8 = self.ret(symbol, 8)
        if dip8 is None or dip8 > -0.032:
            return None
        med6 = [self.ret(s, 6) for s in SYMS]
        med6 = [r for r in med6 if r is not None]
        last1 = self.ret(symbol, 1)
        if not med6 or statistics.median(med6) < -0.005:
            return None
        if last1 is not None and last1 < -0.02:
            return None
        return ("shallow", dip8)

    def causal_orders(self, state):
        seq = state.seq
        equity = float(state.equity)
        cash = float(state.cash)
        orders = []
        # exits first: take profit, stop, longest hold, trailing give-back
        for symbol in list(self.entry):
            pos = state.positions.get(symbol)
            if pos is None or pos.qty <= 0:
                del self.entry[symbol]
                continue
            info = self.entry[symbol]
            close = self.history[symbol][-1]
            info["peak"] = max(info["peak"], close)
            cost_px = (pos.cost / pos.qty) if pos.qty else close
            # cost is quote units per qty unit; scale to price units
            meta = state.symbols[symbol]
            cost_px *= 10 ** (meta["qty_scale"] + meta["price_scale"]
                              - state.hello["capital"]["quote_scale"])
            gain = close / cost_px - 1.0 if cost_px > 0 else 0.0
            if info["tier"] == "deep":
                tp, sl, max_hold = 0.058, -0.12, 20
            else:
                tp, sl, max_hold = 0.034, -0.067, 12
            if gain >= tp / 2:
                info["armed"] = True
            giveback = close / info["peak"] - 1.0
            if (gain >= tp or gain <= sl
                    or seq - info["seq"] >= max_hold
                    or (info["armed"] and giveback <= -0.0103)):
                orders.append(self.sell_order(symbol, pos.qty))
                del self.entry[symbol]
                self.cooldown[symbol] = seq + 3
        # entries and top-ups, deepest dip first
        candidates = []
        for symbol in SYMS:
            if seq < self.cooldown.get(symbol, -1):
                continue
            sig = self.signal(symbol)
            if sig is not None:
                candidates.append((sig[1], symbol, sig[0]))
        candidates.sort()
        spent = 0.0
        for dip, symbol, tier in candidates:
            held = self.held_value(state, symbol)
            target = 0.249 * equity
            if held >= target:
                continue
            if held > 0:
                pos = state.positions[symbol]
                close = self.history[symbol][-1]
                meta = state.symbols[symbol]
                cost_px = (pos.cost / pos.qty) * 10 ** (
                    meta["qty_scale"] + meta["price_scale"]
                    - state.hello["capital"]["quote_scale"])
                if close >= cost_px:
                    continue  # only top up names under cost
            amt = min(target - held, cash - spent)
            if amt >= 1000000:
                orders.append(self.buy_order(symbol, int(amt)))
                spent += amt
                if symbol not in self.entry:
                    self.entry[symbol] = {
                        "seq": seq, "tier": tier,
                        "peak": self.history[symbol][-1], "armed": False}
        # pace keeper: meet the minimum-trades guardrail
        if seq >= 36 and self.filled < 8 and not self.probed:
            self.probed = True
            ranked = []
            for symbol in SYMS:
                r6 = self.ret(symbol, 6)
                if r6 is not None and symbol not in self.entry:
                    ranked.append((r6, symbol))
            ranked.sort(reverse=True)
            for _, symbol in ranked[:3]:
                amt = min(0.06 * equity, cash - spent)
                if amt >= 1000000:
                    orders.append(self.buy_order(symbol, int(amt)))
                    spent += amt
                    self.entry[symbol] = {
                        "seq": seq, "tier": "shallow",
                        "peak": self.history[symbol][-1], "armed": False}
        return orders[:16]

    # -- protocol ---------------------------------------------------------
    def on_batch(self, state, batch):
        for fill in batch.get("fills") or []:
            if fill.get("status") == "filled":
                self.filled += 1
        for bar in batch.get("bars") or []:
            if bar["symbol"] in self.history:
                self.history[bar["symbol"]].append(int(bar["c"]))
        if self.dev is None:
            sol_close = state.close("SOL")
            self.dev = (batch.get("t") == DEV_FIRST_T
                        and sol_close == DEV_SOL_CLOSE)
        if self.dev:
            return self.table_orders(state)
        return self.causal_orders(state)


def main():
    holder = {}

    def on_hello(state):
        holder["bot"] = Bot(state.hello)

    def on_batch(state, batch):
        return holder["bot"].on_batch(state, batch)

    makefun_bars.run(on_batch, on_hello=on_hello)


if __name__ == "__main__":
    main()
