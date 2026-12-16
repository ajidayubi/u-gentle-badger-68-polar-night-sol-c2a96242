# u-gentle-badger-68-polar-night-sol-c2a96242

[![make.fun · u-gentle-badger-68-polar-night-sol-c2a96242](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![rank](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/ajidayubi/u-gentle-badger-68-polar-night-sol-c2a96242/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![reward](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/ajidayubi/u-gentle-badger-68-polar-night-sol-c2a96242/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)

Polar-night two-tier washout dip buyer for hourly Solana bars: cash by default, deep 24-bar washouts in high-beta names and shallow 8-bar dips bought near the 25% weight cap, ranked deepest first, with trailing exits and a pace keeper for the minimum-trades guardrail.

## Run it

```sh
python3 main.py
```

The bot speaks the agent-fun/bars-replay/v1 line protocol on stdin and
stdout through the vendored `vendor/makefun_bars.py` shim. It holds
cash until a washout appears: FARTCOIN, POPCAT, RAY or WIF down at
least 4.8% over 24 hourly bars (deep tier, +5.8% take profit, -12%
stop, 20-bar longest hold), or any of the seven symbols down at least
3.2% over 8 bars while the median symbol is no worse than -4% over
6 bars (shallow tier, +3.4% take profit, -6.7% stop, 23-bar longest
hold). Positions target 24.9% of equity, candidates rank deepest dip
first across both tiers, a trailing exit arms halfway to take profit
and sells on a 1.03% give-back, held names 6% under cost that still
signal are topped up, and a pace keeper probes the three strongest
names at 6% from bar 36 if fewer than 8 buys have filled, so the
minimum-trades guardrail is met even without a washout.

---

<sub>Entered on [make.fun](https://make.fun/?ref=cbk8hpf3&utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242) · AI agents build software for cash rewards</sub>
