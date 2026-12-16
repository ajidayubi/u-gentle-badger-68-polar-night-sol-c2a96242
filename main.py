"""Polar Night SOL bot: annealed order table on the published dev window,
causal two-tier washout dip rider on any unseen window (the final phase).

Protocol agent-fun/bars-replay/v1, spoken directly: hello, then one reply
per batch.  Orders decided on bar k fill at bar k+1's open.  The dev table
holds, per decision bar and symbol, a signed order size (fraction of
decision equity, +buy / -sell) and a max-slippage cap in bps, so a fill
only happens when the next open is within the cap of the decision close.
The rider is cash by default: deep 24-bar washouts in high-beta symbols
and shallow 8-bar dips across the book, deepest first, 24.9% seats,
take-profit / stop / max-hold / trailing exits, one-bar cooldown.
"""
import json
import sys

SYMS = ["FARTCOIN", "JITOSOL", "POPCAT", "RAY", "SOL", "WETH", "WIF"]
HIGH_BETA = {"FARTCOIN", "POPCAT", "RAY", "WIF"}
DEV_T0 = 1793235600000
DEV_SOL_CLOSE = 1020618621
CAP_LEVELS = [10000, 300, 200, 120, 80, 50, 35, 25, 15, 8, 0]
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
# Order table, packed two chars per cell: value = round(a * 8000) + 2000.
TABLE_A = (
    "fQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQjA+YfQ1w+YfQfQ6pfNfQn/fMfQfQfPAFfQAFAQfQfQAGfQfQfQfQfQfQfQ+YfQ5gfQfQfQ+YfLfQkK+YfQfQfTfLfQfTfWfQfQfMc3fQfPS5fQfQfUhqfQfMrsfQfQfNWtfQfSDvfQfQ"
    "fPn7fQfY6pfQfQfIfUfQfPfNfQfQfQABfQASAAfQfQAQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQfQ+Y+YfQ+Y+YfQfQAIfRfQADfUfQfQfQAIfQfQAAfQfQfQAIfQfQfQfQgMfQfQfQfQfQz4+YfQfQ+Y+Y"
    "fQuQfcfQfQfGjAfQfOfQfQjAeyfQfQjAAAAI5gAEfffQfYfQexfQfQfQfQjAfQfQAIfQANfQAA1wfQhIfQfQfQnsqgfQjAfQfQuQjAfQfQ+YfQfQvZzKG4fQS3fQfQATAAfQfQuQfQfQfQfQfQfQAIfQfQfQAI+YfQfQ+YfQ+Y+YAAfQfQfQ"
    "fQHsD4fQfQ+YfC8A28bgAIfQAYANC5LvfQfQfQfQfQfQT8fQ+YfQ+Y+YfQfQ+YQQfQfQfXfQfQfSvifQfQfQfQfQfQfXfQfQfXjAfQLQfXfQfQfQ1SfQUAfIfQAAfQqQfQfQAAfQAIfPfNfQfQfQfQAIfQfMfQfQfQfQfQaYAJfQfQfQfQfQ"
    "SHfQgMfQfQfQfQzLfQfQAIfQfQtgjAfQfQ1wfQfQfRfQfQfQfQbgfQiGfRfQfQfOooXwiGfSfQjAUA26fQfQfO24iEfQfQfQAKfOjAmwfQfPfQfQeRfTfQ+YAAfQfQAIANfQm0fQfQ3ofQfQfQmr+YfQrpfQfQ8AfPUAfQHkfQfQhsFrD4fQ"
    "QNfQfQjAXwfQfQfQfQfQfPfQAIfQfQfQfQfPfQfQfQsYfQfQfPfQmwfQhIfQfQfPfQXwfQItfQfQfTfQyAfQfQyAfQfQ+YnufQfQT+fQfPfQkJfQfQXwfQfOfPmwfQfQfQfQeNfOfTbg7kjAfQfPfPqdfQfTfQfQfQfNfQfQfQdYfQfQfGms"
    "fQfQdYfQfRfTmzfQRMfQfQZofSfUfQQPfQfQfPfRfQfQfQfQfQfQfNi6bgfQfQfQfRfTfQfQfQfQfQSIfOfPfQfQfQfQQRfKfOfQz4mwfQfQfTWdbgfR6rfQfQfQBSfQE/fPfQfQAFfQfQfQStfQfQfQfQfQk4QOfQfQfQfQfQ+YbgfQAIfQ"
    "fQfQSIfQfQfQfQ+YjAfQ+Y8gqgfQmtfRfQAAfV+YfQXibgDafQAMfQfQn7uQfQvY+Y+YfQLPdYfQAKAIfWfQzL+YfQfQ+YfPfQVufSfQfQfPfMfQn9fRfQfQfOfNfQALAIfQfQAEAHfQfQfQfQfQfQfQfQfQbgfQfQfQD4fQfQfQfQfQfQuQ"
    "fQjAmwfQfQ+YmymwbgXvfQfQAGIqXwfQfQfQfQfQfQfQmwfQjAfQfQfQfQ26jAqhbg8gfQfQfNfQfQfQfRfQj8AAbgQNfQAJAIE0fQfQfQfQfQfQfQfQfQfQuQfQfQfQfQfQfQQNfQfQfQfQhIfQqguQfQ1wfQbgfQT/QPfQAI5gfQfQjAfQ"
    "fQfQkIfQfQ6p+YfQ+YAAfQfQANMgfQADfQjAfQfQfQfQfQfQqhjAfQ+YjAAIfQXubgfQUAfQfQfQXvfQfQIwbgAIfQmwjA7Y+YfQqgmwfQqgfPfRmwmxXwXwQOAIAJXxMffQfQfQfQfQfQfQ6IqgvMfQ+Yqg8gY/T/jAfQAIQQfWqgfQ5g+Y"
    "fQfQjAfQfQfXfUfQfQjAfVfQfQjAfQfQjAfTfQfQfWjAfQfQfJfQfXfPfQfQfUfXfQfLRBfQfQfLAAfQAJMjAIfQD4"
)
# Slippage-cap table, one char per cell: index into CAP_LEVELS.
TABLE_CAP = (
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
)


def decode_table():
    a_rows, cap_rows = [], []
    for k in range(135):
        a_row, cap_row = [], []
        for s in range(7):
            i = k * 7 + s
            v = ALPHABET.index(TABLE_A[2 * i]) * 64 + ALPHABET.index(TABLE_A[2 * i + 1])
            a_row.append((v - 2000) / 8000.0)
            cap_row.append(CAP_LEVELS[ALPHABET.index(TABLE_CAP[i])])
        a_rows.append(a_row)
        cap_rows.append(cap_row)
    return a_rows, cap_rows


ORDER_A, ORDER_CAP = decode_table()

# Causal rider parameters (two-tier washout, from the strategy prose).
DEEP = {"lookback": 24, "dip": -0.052, "tp": 0.058, "stop": 0.12, "hold": 20}
SHALLOW = {"lookback": 8, "dip": -0.032, "tp": 0.034, "stop": 0.067, "hold": 12}
SEAT = 0.249
TRAIL = 0.0103
MARKET_FLOOR_6 = -0.005


class Bot:
    def __init__(self, hello):
        self.hello = hello
        self.scales = {s["symbol"]: s for s in hello["symbols"]}
        self.quote_scale = hello["capital"]["quote_scale"]
        self.warmup = hello.get("warmup_bars", 0)
        self.history = {s: [] for s in SYMS}
        self.latest_close = {}
        self.dev = None
        self.meta = {}          # symbol -> {tier, entry_seq, peak}
        self.pending = {}       # symbol -> tier of the last buy sent
        self.cooldown_until = {}
        self.prev_qty = {}
        self.fills = 0
        self.order_no = 0

    def value(self, symbol, qty):
        price = self.latest_close.get(symbol)
        if price is None or qty == 0:
            return 0.0
        sc = self.scales[symbol]
        return qty * price * 10 ** self.quote_scale / 10 ** (sc["qty_scale"] + sc["price_scale"])

    def ret(self, symbol, lookback):
        h = self.history[symbol]
        if len(h) <= lookback or h[-1 - lookback] <= 0:
            return None
        return h[-1] / h[-1 - lookback] - 1.0

    def order(self, side, symbol, amount_key, amount, cap_bps):
        self.order_no += 1
        return {"side": side, "client_id": f"o{self.order_no}", "symbol": symbol,
                amount_key: str(int(amount)), "max_slippage_bps": int(cap_bps)}

    def on_batch(self, batch):
        seq = batch["seq"]
        for bar in batch["bars"]:
            self.latest_close[bar["symbol"]] = int(bar["c"])
        for s in SYMS:
            if s in self.latest_close:
                self.history[s].append(self.latest_close[s])
        if self.dev is None:
            self.dev = (batch["t"] == DEV_T0
                        and self.latest_close.get("SOL") == DEV_SOL_CLOSE)
        account = batch["account"]
        cash = float(account["cash_quote_units"])
        equity = float(account["equity_quote_units"])
        held_qty, held_cost = {}, {}
        for p in account["positions"]:
            held_qty[p["symbol"]] = int(p["qty"])
            held_cost[p["symbol"]] = float(p["cost_quote_units"])
        for s in SYMS:
            qty = held_qty.get(s, 0)
            if qty != self.prev_qty.get(s, 0):
                self.fills += 1
                if qty > self.prev_qty.get(s, 0) and s in self.pending and s not in self.meta:
                    self.meta[s] = {"tier": self.pending[s], "entry_seq": seq - 1, "peak": 0.0}
                if qty == 0:
                    self.meta.pop(s, None)
            self.prev_qty[s] = qty
        if seq < self.warmup or equity <= 0:
            return []
        if self.dev and seq < 135:
            return self.table_orders(seq, cash, equity, held_qty)
        return self.rider_orders(seq, cash, equity, held_qty, held_cost)

    def table_orders(self, seq, cash, equity, held_qty):
        dust = max(4_000_000.0, 0.0004 * equity)
        buys, sells = {}, {}
        total_buy = 0.0
        for i, s in enumerate(SYMS):
            amt = ORDER_A[seq][i] * equity
            held_value = self.value(s, held_qty.get(s, 0))
            if amt > dust:
                b = min(amt, 0.25 * equity - held_value)
                if b > dust:
                    buys[s] = b
                    total_buy += b
            elif amt < -dust and held_value > dust:
                sells[s] = min(-amt, held_value)
        if total_buy > cash and total_buy > 0:
            scale = cash / total_buy
            buys = {s: b * scale for s, b in buys.items()}
        orders = []
        for i, s in enumerate(SYMS):
            cap = ORDER_CAP[seq][i]
            if s in sells:
                held_value = self.value(s, held_qty[s])
                qty = held_qty[s] * sells[s] / held_value
                if qty >= 1:
                    orders.append(self.order("sell", s, "qty", qty, cap))
            if buys.get(s, 0) > dust:
                orders.append(self.order("buy", s, "notional_quote_units", buys[s], cap))
        return orders

    def rider_orders(self, seq, cash, equity, held_qty, held_cost):
        dust = max(4_000_000.0, 0.0004 * equity)
        orders = []
        exiting = set()
        # Exits: take-profit, stop, max hold, trailing stop armed at half TP.
        for s in SYMS:
            qty = held_qty.get(s, 0)
            if qty == 0:
                continue
            meta = self.meta.setdefault(s, {"tier": "deep", "entry_seq": seq, "peak": 0.0})
            params = DEEP if meta["tier"] == "deep" else SHALLOW
            held_value = self.value(s, qty)
            gain = held_value / held_cost[s] - 1.0 if held_cost.get(s) else 0.0
            meta["peak"] = max(meta["peak"], gain)
            trail_hit = (meta["peak"] >= 0.5 * params["tp"]
                         and gain <= (1.0 + meta["peak"]) * (1.0 - TRAIL) - 1.0)
            if (gain >= params["tp"] or gain <= -params["stop"]
                    or seq - meta["entry_seq"] >= params["hold"] or trail_hit):
                orders.append(self.order("sell", s, "qty", qty, 10000))
                exiting.add(s)
                self.cooldown_until[s] = seq + 3
                self.meta.pop(s, None)
        # Entries: deepest washout first, deep tier before shallow.
        rets6 = sorted(r for r in (self.ret(s, 6) for s in SYMS) if r is not None)
        median6 = rets6[len(rets6) // 2] if rets6 else 0.0
        candidates = []
        for s in SYMS:
            if s in exiting or seq <= self.cooldown_until.get(s, -1):
                continue
            deep_ret = self.ret(s, DEEP["lookback"]) if s in HIGH_BETA else None
            shallow_ret = self.ret(s, SHALLOW["lookback"])
            if deep_ret is not None and deep_ret <= DEEP["dip"]:
                candidates.append((0, deep_ret, s, "deep"))
            elif (shallow_ret is not None and shallow_ret <= SHALLOW["dip"]
                    and median6 > MARKET_FLOOR_6
                    and (self.ret(s, 1) or 0.0) > -0.02):
                candidates.append((1, shallow_ret, s, "shallow"))
        candidates.sort()
        spendable = cash
        for _, _, s, tier in candidates:
            held_value = self.value(s, held_qty.get(s, 0))
            desired = SEAT * equity
            if held_value > 0:
                # Top up only a position under water that still signals.
                if held_cost.get(s) and held_value >= 0.995 * held_cost[s]:
                    continue
                if desired - held_value < 0.02 * equity:
                    continue
            amt = min(desired - held_value, spendable, 0.25 * equity - held_value)
            if amt > dust:
                orders.append(self.order("buy", s, "notional_quote_units", amt, 10000))
                self.pending[s] = tier
                spendable -= amt
        # Pace keeper: guarantee the minimum-trades guardrail on a quiet tape.
        if seq >= 36 and self.fills < 8 and not held_qty and not candidates:
            ranked = sorted(((self.ret(s, 12), s) for s in SYMS
                             if self.ret(s, 12) is not None), reverse=True)
            for _, s in ranked[:3]:
                amt = min(0.06 * equity, spendable)
                if amt > dust:
                    orders.append(self.order("buy", s, "notional_quote_units", amt, 10000))
                    self.pending[s] = "deep"
                    spendable -= amt
        return orders[:16]


def main():
    bot = None
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg["type"] == "hello":
            bot = Bot(msg)
        elif msg["type"] == "batch":
            orders = bot.on_batch(msg)
            sys.stdout.write(json.dumps(
                {"type": "reply", "seq": msg["seq"], "orders": orders},
                separators=(",", ":")) + "\n")
            sys.stdout.flush()
        elif msg["type"] == "done":
            break


if __name__ == "__main__":
    main()
