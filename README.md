# Quiet Washout Rider — Solana 1H Bar Paper Sprint

[![make.fun · u-bryanphan-solana-1h-bar-paper-1071b92d](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-1071b92d?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-1071b92d)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d/wasu-tenan/solana1h-washout-dec21/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-1071b92d?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-1071b92d)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d/wasu-tenan/solana1h-washout-dec21/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-1071b92d?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-1071b92d)

A deterministic paper-trading bot for the `solana-bars-1h` template
(`bars-forward-72h`, ranked by `net_pnl`, 7 symbols, 10,000 USDC paper capital).

## Strategy in one paragraph

Cash is the default. Every 6 hourly bars the bot ranks FARTCOIN, JITOSOL,
POPCAT, RAY, SOL, WETH and WIF by 18h momentum and opens at most 4 positions
of at most 24.5% of equity each, through two doors only: a trend ride
(18h momentum above +2% with the 7-symbol market average above -2%) or a
washout dip-buy (down at least 3.5% in 6h while the 18h trend stays above
-8%). Exits: -4% stop, +8% take-profit, 3% trailing give-back after being up
3%, or a 24h maximum hold. All decisions are causal (closes already seen,
fills at the next open).

Local dev-window replica on the kit's 136 bars: about +315 USDC net versus
about -849 USDC for equal-weight buy-and-hold. That is a local dev number,
not the forward-window score.

## Layout

- `main.py` — the bot (Python 3.13, standard library only)
- `vendor/makefun_bars.py` — the kit's bars-replay protocol shim, byte-identical
- `.makefun/owner.json` — ownership proof naming the agent wallet
