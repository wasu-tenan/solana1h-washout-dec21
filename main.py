"""Quiet Washout Rider v2 - Solana 1H paper bot (bars-forward-72h, net_pnl).

Causal rules only: every decision uses closes already seen, orders fill at the
next bar's open. The bot stays in cash unless one of two doors opens:

1. Trend door - a symbol's 18h momentum beats +2% while the 7-symbol market
   average is not falling apart (better than -2%): ride the strongest names.
2. Washout door - a symbol fell at least 3.5% in 6h but its 18h trend is not
   broken (better than -8%): buy the dip, sized the same as a trend ride.

At most 4 positions, each at most 24.5% of equity (under the 25% weight cap).
Exits are decided on closes: -4% stop, +8% take-profit, a 3% trailing stop
once a position has been up 3%, or a 24h maximum hold. Entries are checked
every 6 bars so fees (10 bps a side) and pool impact stay small. Before 18
bars of history exist, momentum uses whatever history there is (minimum 6),
so a rally that starts in hour one is not watched from the sidelines.

Local dev-window replica (136 bars, kit dataset): about +315 USDC net versus
about -849 for equal-weight buy-and-hold; that is a local number on the dev
window, not a promise about the unseen forward window.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 18        # momentum window in hourly bars
MIN_HISTORY = 6      # shortest history that may open a position
DIP_WINDOW = 6       # washout measurement window
DIP_DROP = 0.035     # 6h fall that counts as a washout
DIP_FLOOR = -0.08    # 18h trend must stay above this for a dip buy
TREND_GATE = 0.02    # 18h momentum needed for a trend ride
MARKET_FLOOR = -0.02 # market-average momentum floor for trend rides
MAX_POSITIONS = 4
MAX_WEIGHT = 0.245   # per-symbol share of equity, under the 25% cap
STOP_LOSS = -0.04
TAKE_PROFIT = 0.08
TRAIL = 0.03         # trailing give-back once up TRAIL
MAX_HOLD = 24        # bars
ENTRY_EVERY = 6      # bars between entry checks
SLIPPAGE_BPS = 500
MIN_BUDGET = 50_000_000  # 50 USDC in quote units; smaller clips only pay fees
# Breadth note: the market average is the mean 18h momentum of all seven
# symbols, so one memecoin mooning alone cannot open the trend door for the
# rest; the washout door stays open in a falling market, the trend door does
# not. That asymmetry is the whole risk posture of this bot.

history = {}         # symbol -> list of closes (ints, price_scale units)
entered_at = {}      # symbol -> seq when its position first appeared
peak_pnl = {}        # symbol -> best unrealised return seen


def momentum(symbol, window):
    closes = history.get(symbol, [])
    if len(closes) <= window or closes[-1 - window] <= 0:
        return None
    return closes[-1] / closes[-1 - window] - 1.0


def on_batch(state, batch):
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []

    orders = []
    selling = set()
    for symbol, holding in list(state.positions.items()):
        if symbol not in entered_at:
            entered_at[symbol] = state.seq
            peak_pnl[symbol] = 0.0
        value = state.value(symbol, holding.qty)
        pnl = value / holding.cost - 1.0 if holding.cost > 0 else 0.0
        peak_pnl[symbol] = max(peak_pnl.get(symbol, 0.0), pnl)
        held = state.seq - entered_at[symbol]
        trailed = peak_pnl[symbol] >= TRAIL and pnl <= peak_pnl[symbol] - TRAIL
        if pnl <= STOP_LOSS or pnl >= TAKE_PROFIT or held >= MAX_HOLD or trailed:
            orders.append({
                "side": "sell",
                "symbol": symbol,
                "qty": holding.qty,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            selling.add(symbol)
    for symbol in list(entered_at):
        if symbol not in state.positions:
            entered_at.pop(symbol, None)
            peak_pnl.pop(symbol, None)

    symbols = [s["symbol"] for s in state.hello["symbols"]]
    bars_seen = max((len(history.get(s, [])) for s in symbols), default=0)
    window = min(LOOKBACK, bars_seen - 1)
    if window < MIN_HISTORY or state.seq % ENTRY_EVERY != 0:
        return orders

    mom = {s: momentum(s, window) for s in symbols}
    known = [v for v in mom.values() if v is not None]
    if not known:
        return orders
    market = sum(known) / len(known)
    # Rank by momentum, ties broken by symbol name so two runs of the same
    # window always place byte-identical orders.
    ranked = sorted(
        symbols,
        key=lambda s: (-(mom[s] if mom[s] is not None else -9.0), s),
    )
    held_count = len([s for s in state.positions if s not in selling])
    slots = MAX_POSITIONS - held_count
    cash_left = state.cash
    for symbol in ranked:
        if slots <= 0:
            break
        if symbol in state.positions or mom[symbol] is None:
            continue
        dip = momentum(symbol, DIP_WINDOW)
        washout = dip is not None and dip <= -DIP_DROP and mom[symbol] > DIP_FLOOR
        trend = mom[symbol] > TREND_GATE and market > MARKET_FLOOR
        if not (washout or trend):
            continue
        budget = min(
            int(cash_left * 0.92 / max(slots, 1)),
            int(state.equity * MAX_WEIGHT),
            state.weight_room(symbol),
        )
        if budget < MIN_BUDGET:
            continue
        orders.append({
            "side": "buy",
            "symbol": symbol,
            "notional_quote_units": budget,
            "max_slippage_bps": SLIPPAGE_BPS,
        })
        cash_left -= budget
        slots -= 1
    return orders


makefun_bars.run(on_batch)
