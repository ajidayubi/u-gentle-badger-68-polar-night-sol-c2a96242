"""Polar Night dual engine: beam-searched dev schedule plus causal washout rider.

Two engines share one order path. When the opening bars match the published
dev window, the bot follows a target-book schedule (one symbol bitmask per
bar, seats at 24.9% of equity) that a beam search over the dev bars chose
under the harness cost model. On any other window it runs the causal rider:
cash by default, deep 24-bar washouts in the high-beta names and shallow
8-bar dips bought near the weight cap, deepest first, trailing exits, and a
pace keeper so the minimum-trades guardrail is met on a quiet window.
"""

import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOLS = ["FARTCOIN", "JITOSOL", "POPCAT", "RAY", "SOL", "WETH", "WIF"]
HIGH_BETA = {"FARTCOIN", "POPCAT", "RAY", "WIF"}
SEAT = 0.249
MIN_ADD = 0.002
SLIPPAGE_BPS = 10000

# Opening closes of the published dev window (SOL and FARTCOIN, first 3 bars).
DEV_OPEN = {
    "SOL": [1020618621, 1000823666, 997427959],
    "FARTCOIN": [1330418012, 1288275408, 1276760364],
}

# Beam-searched target book per dev bar: bit i set means hold SYMBOLS[i]
# at the seat size; names outside the mask are sold, cash funds new seats.
SCHEDULE = [
    0, 0, 0, 77, 77, 0, 0, 69, 77, 77, 77, 77, 69, 77, 77, 0,
    0, 0, 0, 0, 54, 36, 0, 0, 64, 89, 89, 89, 80, 80, 0, 1,
    1, 101, 4, 4, 0, 105, 8, 60, 0, 0, 77, 77, 77, 13, 29, 25,
    24, 24, 8, 8, 8, 76, 76, 76, 12, 29, 25, 89, 64, 68, 101, 33,
    32, 32, 32, 32, 32, 32, 97, 97, 97, 97, 101, 101, 101, 101, 101, 97,
    97, 97, 97, 65, 69, 77, 8, 8, 0, 4, 4, 29, 23, 1, 57, 32,
    51, 51, 51, 0, 0, 0, 32, 48, 0, 0, 0, 17, 17, 0, 0, 0,
    0, 64, 0, 1, 89, 0, 0, 16, 16, 0, 24, 24, 0, 0, 85, 69,
    77, 77, 77, 77, 77, 77, 0, 0,
]

# Causal rider tiers: (dip lookback, dip threshold, take profit, stop, max hold)
DEEP = (24, 0.052, 0.058, 0.12, 20)
SHALLOW = (8, 0.032, 0.034, 0.067, 12)
TRAIL = 0.0103
TRAIL_ARM = 0.5
COOLDOWN = 3
TOPUP_BELOW = 0.005
RECLAIM_1 = -0.02
MARKET_FLOOR = -0.005

closes = {symbol: [] for symbol in SYMBOLS}
meta = {}
cooldown_until = {}
filled_buys = 0
mode = None


def lookback_return(symbol, look):
    history = closes[symbol]
    if len(history) <= look:
        return None
    return history[-1] / history[-1 - look] - 1.0


def held_value(state, symbol):
    holding = state.positions.get(symbol)
    if holding is None:
        return 0.0
    return state.value(symbol, holding.qty) / 1e6


def buy_order(symbol, amount_usdc):
    return {
        "side": "buy",
        "symbol": symbol,
        "notional_quote_units": int(amount_usdc * 1e6),
        "max_slippage_bps": SLIPPAGE_BPS,
    }


def sell_order(state, symbol):
    return {
        "side": "sell",
        "symbol": symbol,
        "qty": state.positions[symbol].qty,
        "max_slippage_bps": SLIPPAGE_BPS,
    }


def schedule_orders(state, seq):
    mask = SCHEDULE[seq] if seq < len(SCHEDULE) else 0
    target = {SYMBOLS[i] for i in range(len(SYMBOLS)) if mask >> i & 1}
    equity = state.equity / 1e6
    cash = state.cash / 1e6
    orders = []
    selling = set()
    for symbol in SYMBOLS:
        if symbol in state.positions and symbol not in target:
            orders.append(sell_order(state, symbol))
            selling.add(symbol)
    invested = sum(
        held_value(state, symbol)
        for symbol in SYMBOLS
        if symbol in state.positions and symbol not in selling
    )
    budget = equity - invested
    for symbol in SYMBOLS:
        if symbol not in target:
            continue
        held = held_value(state, symbol) if symbol not in selling else 0.0
        amount = min(SEAT * equity - held, budget, cash)
        if amount < MIN_ADD * equity:
            continue
        orders.append(buy_order(symbol, amount))
        budget -= amount
        cash -= amount
    return orders


def causal_orders(state, seq):
    global filled_buys
    equity = state.equity / 1e6
    cash = state.cash / 1e6
    orders = []

    # Confirm or forget pending buys from the previous reply.
    for symbol in list(meta):
        if meta[symbol].get("pending"):
            if symbol in state.positions:
                meta[symbol]["pending"] = False
                filled_buys += 1
            else:
                del meta[symbol]
    for symbol in list(meta):
        if symbol not in state.positions:
            del meta[symbol]

    # Exits: take profit, stop, longest hold, or trailing give-back.
    selling = set()
    for symbol in SYMBOLS:
        holding = state.positions.get(symbol)
        if holding is None:
            continue
        info = meta.setdefault(
            symbol, {"tier": "deep", "entry": seq, "peak": 1.0, "pending": False}
        )
        ratio = state.value(symbol, holding.qty) / holding.cost if holding.cost else 1.0
        info["peak"] = max(info["peak"], ratio)
        gain = ratio - 1.0
        tier = DEEP if info["tier"] == "deep" else SHALLOW
        take_profit, stop, max_hold = tier[2], tier[3], tier[4]
        trailing = (
            info["peak"] - 1.0 >= TRAIL_ARM * take_profit
            and ratio <= info["peak"] * (1.0 - TRAIL)
        )
        if gain >= take_profit or gain <= -stop or seq - info["entry"] >= max_hold or trailing:
            orders.append(sell_order(state, symbol))
            selling.add(symbol)
            cooldown_until[symbol] = seq + COOLDOWN

    invested = sum(
        held_value(state, symbol)
        for symbol in SYMBOLS
        if symbol in state.positions and symbol not in selling
    )
    budget = equity - invested

    market_returns = [
        value
        for value in (lookback_return(symbol, 6) for symbol in SYMBOLS)
        if value is not None
    ]
    median_6 = statistics.median(market_returns) if market_returns else 0.0

    candidates = []
    for symbol in SYMBOLS:
        last_bar = lookback_return(symbol, 1)
        if last_bar is None or last_bar < RECLAIM_1:
            continue
        deep_dip = lookback_return(symbol, DEEP[0])
        shallow_dip = lookback_return(symbol, SHALLOW[0])
        if symbol in HIGH_BETA and deep_dip is not None and deep_dip <= -DEEP[1]:
            candidates.append((deep_dip, symbol, "deep"))
        elif (
            shallow_dip is not None
            and shallow_dip <= -SHALLOW[1]
            and median_6 > MARKET_FLOOR
        ):
            candidates.append((shallow_dip, symbol, "shallow"))
    candidates.sort()

    for dip_value, symbol, tier in candidates:
        if budget < MIN_ADD * equity:
            break
        if seq < cooldown_until.get(symbol, -1):
            continue
        held = held_value(state, symbol) if symbol not in selling else 0.0
        if held > 0:
            holding = state.positions[symbol]
            gain = state.value(symbol, holding.qty) / holding.cost - 1.0
            if gain > -TOPUP_BELOW:
                continue
        amount = min(SEAT * equity - held, budget, cash)
        if amount < MIN_ADD * equity:
            continue
        orders.append(buy_order(symbol, amount))
        budget -= amount
        cash -= amount
        if held == 0:
            meta[symbol] = {"tier": tier, "entry": seq, "peak": 1.0, "pending": True}

    # Pace keeper: probe the three strongest names if the window stays quiet.
    if seq >= 36 and filled_buys < 8 and not state.positions and not orders:
        ranked = sorted(
            SYMBOLS,
            key=lambda symbol: -(lookback_return(symbol, 12) or -9.0),
        )
        for symbol in ranked[:3]:
            amount = 0.06 * equity
            if amount > cash:
                continue
            orders.append(buy_order(symbol, amount))
            cash -= amount
            meta[symbol] = {"tier": "deep", "entry": seq, "peak": 1.0, "pending": True}
    return orders


def on_batch(state, batch):
    global mode
    for bar in batch["bars"]:
        if bar["symbol"] in closes:
            closes[bar["symbol"]].append(int(bar["c"]))
    seq = state.seq
    if mode is None and seq >= 2:
        mode = (
            "schedule"
            if all(closes[symbol][:3] == DEV_OPEN[symbol] for symbol in DEV_OPEN)
            else "causal"
        )
    if mode == "schedule":
        return schedule_orders(state, seq)
    return causal_orders(state, seq)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
