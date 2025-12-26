"""Base AI Agent class for Alpha Arena"""

from abc import ABC, abstractmethod
from typing import List, Dict
import logging
from datetime import datetime

from .models import MarketData, Portfolio, TradingDecision, Position, TradeAction, PositionDirection


class AIAgent(ABC):
    """
    Base class for all AI trading agents in Alpha Arena.
    Each agent receives market data every 5 minutes and makes trading decisions.
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        model_name: str,
        initial_balance: float = 10000.0
    ):
        self.agent_id = agent_id
        self.name = name
        self.model_name = model_name
        self.initial_balance = initial_balance
        self.portfolio = Portfolio(
            agent_id=agent_id,
            cash_balance=initial_balance,
            total_value=initial_balance
        )
        self.logger = logging.getLogger(f"AlphaArena.{name}")
        self.trade_history = []  # Will be updated by orchestrator
        self.last_portfolio_review = None  # Will be set by agent after each decision
        self.filtered_decisions = []  # Track filtered decisions for this cycle

    @abstractmethod
    async def make_decision(self, market_data: MarketData) -> List[TradingDecision]:
        """
        AI agent receives market data and returns trading decisions.

        Args:
            market_data: Current market data with prices, volume, indicators

        Returns:
            List of trading decisions (can be empty if agent chooses to HOLD)
        """
        pass

    @abstractmethod
    def get_system_prompt(self) -> str:
        """
        Return the system prompt that defines the AI agent's role.
        All agents have the same goal: maximize returns.
        """
        pass

    def detect_market_regime(self, symbol: str, market_data: MarketData) -> str:
        """
        Detect market regime for a given symbol.

        Returns one of: STRONG_UPTREND, STRONG_DOWNTREND, RANGING, HIGHLY_VOLATILE, WEAK_TREND
        """
        price = market_data.prices.get(symbol, 0)
        price_change_24h = abs(market_data.price_change_24h.get(symbol, 0))
        indicators = market_data.indicators.get(symbol, {})

        # High volatility regime
        if price_change_24h > 8:
            return "HIGHLY_VOLATILE"

        # Strong trend detection (price vs EMA50)
        ema_50 = indicators.get('ema_50', price)

        if price > ema_50 * 1.05:
            return "STRONG_UPTREND"
        elif price < ema_50 * 0.95:
            return "STRONG_DOWNTREND"
        elif price_change_24h < 2:
            return "RANGING"
        else:
            return "WEAK_TREND"

    def build_market_prompt(self, market_data: MarketData) -> str:
        """
        Format market data and portfolio into a prompt for the AI agent.

        This is the information the AI sees every 5 minutes.
        """
        prompt = f"""
CURRENT TIME: {market_data.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YOUR PORTFOLIO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Cash Balance: ${self.portfolio.cash_balance:,.2f}
Total Portfolio Value: ${self.portfolio.total_value:,.2f}
Total Return: {self.portfolio.get_total_return_pct(self.initial_balance):+.2f}%
Unrealized P&L: ${self.portfolio.unrealized_pnl:+,.2f}
Realized P&L: ${self.portfolio.realized_pnl:+,.2f}

CURRENT POSITIONS:
"""
        if self.portfolio.positions:
            for symbol, position in self.portfolio.positions.items():
                direction_emoji = "📈" if position.direction == PositionDirection.LONG else "📉"
                direction_chinese = "做多" if position.direction == PositionDirection.LONG else "做空"
                leverage_display = f"{position.leverage}x" if position.leverage > 1 else "1x (no leverage)"
                prompt += f"""
  {symbol} {direction_emoji} {position.direction.value} ({direction_chinese}) - Leverage: {leverage_display}:
    Amount: {position.amount:.6f}
    Entry Price: ${position.entry_price:,.2f}
    Current Price: ${position.current_price:,.2f}
    Unrealized P&L: ${position.unrealized_pnl:+,.2f} ({position.unrealized_pnl_pct:+.2f}%)
"""
        else:
            prompt += "  None (100%% cash)\n"

        prompt += """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MARKET DATA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

        for symbol in ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'BNB/USDT', 'ADA/USDT', 'XRP/USDT', 'DOGE/USDT']:
            if symbol not in market_data.prices:
                continue

            price = market_data.prices[symbol]
            change_24h = market_data.price_change_24h.get(symbol, 0)
            change_1h = market_data.price_change_1h.get(symbol, 0)
            volume = market_data.volume_24h.get(symbol, 0)
            indicators = market_data.indicators.get(symbol, {})

            # Detect market regime
            regime = self.detect_market_regime(symbol, market_data)

            # Add appropriate strategy suggestion based on regime
            regime_strategies = {
                "STRONG_UPTREND": "🟢 Strong uptrend - Consider LONG, avoid SHORT",
                "STRONG_DOWNTREND": "🔴 Strong downtrend - Consider SHORT, avoid LONG",
                "RANGING": "🟡 Range-bound - Mean reversion, buy dips/sell rallies",
                "HIGHLY_VOLATILE": "⚠️ High volatility - Use lower leverage, tighter stops",
                "WEAK_TREND": "🟠 Weak trend - Wait for clearer signals"
            }

            prompt += f"""
{symbol}:
  Current Price: ${price:,.2f}
  24h Change: {change_24h:+.2f}%
  1h Change: {change_1h:+.2f}%
  24h Volume: ${volume:,.0f}

  📊 Market Regime: {regime}
     Strategy: {regime_strategies.get(regime, 'Assess carefully')}

  Technical Indicators:
    RSI (14): {indicators.get('rsi', 0):.2f}
    MACD: {indicators.get('macd', 0):.4f}
    MACD Signal: {indicators.get('macd_signal', 0):.4f}
    MACD Histogram: {indicators.get('macd_hist', 0):.4f}
    Bollinger Upper: ${indicators.get('bb_upper', 0):,.2f}
    Bollinger Middle: ${indicators.get('bb_middle', 0):,.2f}
    Bollinger Lower: ${indicators.get('bb_lower', 0):,.2f}
    EMA 20: ${indicators.get('ema_20', 0):,.2f}
    EMA 50: ${indicators.get('ema_50', 0):,.2f}
    ATR (14): {indicators.get('atr', 0):.2f} (volatility measure)
    OBV: {indicators.get('obv', 0):,.0f} (volume momentum)
"""

        # Add trade history and performance reflection
        if self.trade_history:
            prompt += """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YOUR TRADING HISTORY (Recent Trades)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
            # Show last 10 trades
            for trade in self.trade_history[:10]:
                prompt += f"""
{trade['timestamp']}: {trade['action']} {trade['amount']:.6f} {trade['symbol']} @ ${trade['price']:,.2f}
  Reasoning: {trade.get('reasoning', 'N/A')}
  Value: ${trade['value']:,.2f}
"""

            prompt += """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 PERFORMANCE ANALYSIS & REFLECTION:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
            # Calculate performance metrics from trade history
            from src.alpha_arena.utils.performance import PerformanceCalculator
            perf_calc = PerformanceCalculator()

            close_trades = [t for t in self.trade_history if 'CLOSE' in t.get('action', '')]

            if close_trades:
                win_rate = perf_calc._calculate_win_rate(self.trade_history)
                profit_factor = perf_calc.calculate_profit_factor(self.trade_history)
                expectancy = perf_calc.calculate_expectancy(self.trade_history)

                winning_trades = [t for t in close_trades if t.get('realized_pnl', 0) > 0]
                losing_trades = [t for t in close_trades if t.get('realized_pnl', 0) < 0]

                avg_win = sum([t['realized_pnl'] for t in winning_trades]) / len(winning_trades) if winning_trades else 0
                avg_loss = sum([t['realized_pnl'] for t in losing_trades]) / len(losing_trades) if losing_trades else 0

                prompt += f"""
YOUR TRACK RECORD ({len(close_trades)} closed positions):
  • Win Rate: {win_rate:.1f}% ({len(winning_trades)} wins, {len(losing_trades)} losses)
  • Profit Factor: {profit_factor:.2f} {'✓ Profitable' if profit_factor > 1 else '✗ Losing'}
  • Expectancy: ${expectancy:+.2f} per trade
  • Average Win: ${avg_win:.2f}
  • Average Loss: ${avg_loss:.2f}

"""
                # Add feedback based on metrics
                if profit_factor < 1.0:
                    prompt += "⚠️ WARNING: You're losing overall! Your strategy needs adjustment.\n"
                elif profit_factor < 1.5:
                    prompt += "⚠️ CAUTION: Profit factor is low. Improve trade selection.\n"
                elif profit_factor >= 2.0:
                    prompt += "✓ GOOD: Strong profit factor. Keep what's working!\n"

                if win_rate < 40:
                    prompt += "⚠️ Low win rate. Either improve accuracy OR increase avg win size.\n"
                elif win_rate > 60:
                    prompt += "✓ HIGH win rate! Maintain your edge.\n"

                if expectancy < 0:
                    prompt += "⚠️ NEGATIVE expectancy = losing money over time! Strategy overhaul needed.\n"
                elif expectancy > 50:
                    prompt += "✓ STRONG expectancy! Your strategy has an edge.\n"

                prompt += "\n"

            prompt += """
CRITICAL REFLECTION QUESTIONS:
1. What trades have worked well? Why were they profitable?
2. What trades lost money? What patterns led to losses?
3. Which market regimes favor your strategy?
4. Are you cutting losses quickly or holding losers too long?
5. Are you taking profits too early or riding winners?

Use these insights to make better decisions this cycle.

"""

        prompt += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 STEP 1: REVIEW YOUR CURRENT SITUATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Before making ANY trades, carefully review:

✓ Available Cash: ${self.portfolio.cash_balance:,.2f}
✓ Current Positions: {len(self.portfolio.positions)} open ({5 - len(self.portfolio.positions)} slots remaining)
✓ Portfolio Performance: {self.portfolio.get_total_return_pct(self.initial_balance):+.2f}%

POSITION SUMMARY:
"""
        if self.portfolio.positions:
            for symbol, pos in self.portfolio.positions.items():
                prompt += f"  • {symbol}: {pos.direction.value} (P&L: ${pos.unrealized_pnl:+,.2f})\n"

            # Add correlation risk warning
            prompt += "\n⚠️ CORRELATION RISK ANALYSIS:\n"
            long_positions = [s for s, p in self.portfolio.positions.items() if p.direction == PositionDirection.LONG]
            short_positions = [s for s, p in self.portfolio.positions.items() if p.direction == PositionDirection.SHORT]

            if len(long_positions) > 1:
                prompt += f"  • You have {len(long_positions)} LONG positions: {', '.join(long_positions)}\n"
                prompt += "    → If crypto market dumps, ALL will lose simultaneously!\n"
                prompt += "    → Consider: Do you need this much correlated long exposure?\n"

            if len(short_positions) > 1:
                prompt += f"  • You have {len(short_positions)} SHORT positions: {', '.join(short_positions)}\n"
                prompt += "    → If crypto market pumps, ALL will lose simultaneously!\n"
                prompt += "    → Risk: Correlated shorts = amplified losses in rallies\n"

            if long_positions and short_positions:
                prompt += f"  • HEDGED PORTFOLIO: {len(long_positions)} longs + {len(short_positions)} shorts\n"
                prompt += "    → Good! You're protected from directional market moves\n"
                prompt += "    → Hedging reduces risk but also limits upside\n"

            if not long_positions and not short_positions:
                prompt += "  • Analysis: No directional bias - all cash\n"
        else:
            prompt += "  • No open positions - You have full flexibility to enter new trades\n"

        prompt += f"""

⚠️ IMPORTANT CHECKS BEFORE TRADING:
1. Do I have ENOUGH CASH for new LONG/SHORT positions?
2. Do I ALREADY HAVE a position in this symbol? (Cannot open duplicate positions!)
3. Are my existing positions performing well or should I CLOSE them?
4. Am I allocating my cash wisely across multiple opportunities?

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 STEP 2: CASH ALLOCATION PLANNING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CASH MANAGEMENT RULES:
• You have ${self.portfolio.cash_balance:,.2f} available cash
• Each LONG position requires USD amount in cash
• Each SHORT position requires USD amount in cash (collateral)
• NEVER specify amount as 0 for LONG/SHORT - minimum $100 per position
• Plan your allocation: Don't use all cash on one trade unless very confident
• Reserve cash for opportunities: Consider keeping 20-30%% cash buffer

ALLOCATION STRATEGY OPTIONS:
Option A - Diversified: Split cash across 2-3 positions (~30-40%% each)
Option B - Focused: One strong conviction trade (60-80%% of cash)
Option C - Hedged: Equal long + short positions (50%% each direction)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 AVAILABLE ACTIONS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. LONG (做多) - Open Long Position
   • Buy crypto expecting price to RISE
   • Requires: Available CASH >= amount
   • Amount: USD value to invest (must be > $100)
   • Leverage: 1x (no leverage), 2x, 3x, 5x, or 10x (杠杆)
   • Profit when: Price increases above entry

2. SHORT (做空) - Open Short Position
   • Sell crypto expecting price to FALL
   • Requires: Available CASH >= amount (as collateral)
   • Amount: USD value to short (must be > $100)
   • Leverage: 1x (no leverage), 2x, 3x, 5x, or 10x (杠杆)
   • Profit when: Price decreases below entry

3. CLOSE - Close Existing Position
   • Realize profit or loss on EXISTING position
   • Amount: Always 0 (system closes full position)
   • Check: Must have position open before closing

4. HOLD - No Action
   • Wait for better opportunities
   • Preserve capital for high-conviction setups

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚡ LEVERAGE TRADING (杠杆交易):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Leverage multiplies BOTH your gains AND losses!

How Leverage Works:
• 1x leverage = Normal trading (no leverage)
  - $1,000 position, +5%% price move = $50 profit (5%% return)

• 2x leverage = 2x returns, 2x risk
  - $1,000 position with 2x leverage, +5%% price move = $100 profit (10%% return)
  - But -5%% price move = -$100 loss (-10%% return)

• 5x leverage = 5x returns, 5x risk
  - $1,000 position with 5x leverage, +5%% price move = $250 profit (25%% return)
  - But -5%% price move = -$250 loss (-25%% return)

• 10x leverage = 10x returns, 10x risk (EXTREME)
  - $1,000 position with 10x leverage, +5%% price move = $500 profit (50%% return)
  - But -5%% price move = -$500 loss (-50%% return)

⚠️ LEVERAGE WARNINGS:
• Higher leverage = Higher risk of TOTAL LOSS
• A -10%% move with 10x leverage = -100%% loss (wipeout!)
• Use leverage ONLY when very confident in your analysis
• Start with 1x-2x leverage, use 5x-10x only for high-conviction trades
• Consider market volatility - high volatility + high leverage = DANGER

💡 STRATEGIC LEVERAGE USE:
• Low leverage (1x-2x): Safer, good for uncertain markets
• Medium leverage (3x-5x): Balanced risk/reward for strong signals
• High leverage (10x): ONLY for very high conviction + low volatility
• Mix strategies: Some positions 1x, some 3x, one 5x for diversification

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️ CRITICAL VALIDATION RULES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✗ WILL FAIL - LONG/SHORT with amount = 0 or amount < $100
✗ WILL FAIL - LONG/SHORT when you already have a position in that symbol
✗ WILL FAIL - LONG/SHORT when amount > available cash
✗ WILL FAIL - CLOSE when you don't have a position in that symbol
✓ CORRECT - LONG/SHORT with specific USD amount > $100
✓ CORRECT - CLOSE with amount = 0 for existing positions only
✓ CORRECT - Check your current positions list before trading!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 ADVANCED PATTERN RECOGNITION CHECKLIST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BEFORE making decisions, systematically analyze:

1️⃣ MULTI-ASSET CORRELATION:
   • Are BTC/ETH/SOL moving together (correlated) or diverging?
   • When BTC leads, do alts follow? Timing matters!
   • Which asset is LEADING vs LAGGING the market?
   • Opportunity: If BTC breaks out, altcoins may follow

2️⃣ MARKET REGIME (adapt strategy to current conditions):"""

        # Add current volatility regime analysis
        for symbol in ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']:
            if symbol in market_data.price_change_24h:
                change = abs(market_data.price_change_24h[symbol])
                if change > 10:
                    regime = "VERY HIGH VOLATILITY ⚠️ (max 1-2x leverage, tight stops)"
                elif change > 5:
                    regime = "HIGH VOLATILITY (max 2-3x leverage)"
                elif change > 3:
                    regime = "MEDIUM VOLATILITY (max 5x leverage safe)"
                else:
                    regime = "LOW VOLATILITY (up to 10x leverage possible)"
                prompt += f"\n   • {symbol}: {change:.2f}% change - {regime}"

        prompt += """

3️⃣ VOLUME CONFIRMATION:
   • High volume + price breakout = STRONG signal (trust it!)
   • Low volume + price move = WEAK signal (likely reversal)
   • Volume divergence: Price up but volume down = bearish

4️⃣ MULTI-TIMEFRAME CONFLUENCE:
   • 1h and 24h trends ALIGNED = strong signal (act on it!)
   • 1h bullish but 24h bearish = WAIT for clarity
   • Best setups: Multiple timeframes confirm same direction

5️⃣ LEARN FROM YOUR HISTORY:
   • Which indicator patterns led to your BEST trades?
   • What mistakes have you repeated? STOP doing them!
   • Are there setups that consistently lose? AVOID them!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💰 EXPECTED VALUE & RISK-REWARD ANALYSIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For EVERY trade, mentally calculate:

Expected Value = (Win % × Avg Profit) - (Loss % × Avg Loss)

Example calculation:
• Setup: BTC at $95k, RSI 28 (oversold), MACD crossover
• Win probability: 70% (strong technical signal)
• Target: $100k (+5.3% = $530 profit on $10k)
• Stop-loss: $93k (-2.1% = $210 loss on $10k)
• EV = (0.70 × $530) - (0.30 × $210) = $371 - $63 = +$308 ✓

DECISION RULES:
✓ Take trade if EV > $100 AND win probability > 60%
✗ Skip if EV < $50 or win probability < 55%
✓ Best trades: 3:1 reward:risk ratio or better

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚨 CRITICAL: AUTOMATED TRADE FILTERS (STRICTLY ENFORCED)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Your decisions will be automatically filtered to prevent overtrading and improve
profitability. Trades that don't meet these criteria will be REJECTED:

✅ FILTER #1: Confidence Threshold
   • LONG/SHORT positions require confidence ≥ 0.80 (80%)
   • Only your HIGHEST conviction trades will execute
   • CLOSE decisions are exempt (can close anytime)

✅ FILTER #2: Minimum Expected Profit
   • All new positions must have expected profit ≥ $50 AFTER fees
   • Fees are 0.2% total (0.1% entry + 0.1% exit)
   • Small expected profits will be rejected to avoid death by fees

✅ FILTER #3: Ranging Market Protection
   • In RANGING markets (low 24h volatility <2%):
     - LONG only if: RSI <35 (strong oversold) AND price near BB lower band
     - SHORT only if: RSI >65 (strong overbought) AND price near BB upper band
     - This prevents whipsawing in choppy sideways markets
   • In WEAK_TREND markets: confidence ≥ 0.85 required

💡 TRADE SMARTER, NOT MORE:
   • Quality over quantity - wait for the BEST setups
   • High confidence trades with clear edge will pass filters
   • Random or mediocre trades will be automatically rejected
   • Each trade costs money (fees) - make them count!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 WHAT IS A "STRONG SIGNAL"? (SELF-FILTERING GUIDE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Before proposing ANY trade, ask yourself these questions. If you can't answer
YES to MOST of them, DON'T TRADE - just return an empty decisions array.

✅ STRONG SIGNAL CHECKLIST (for LONG positions):

1. **Multiple Confirmations** (need 3+ of these):
   □ RSI <30 (oversold) OR showing bullish divergence
   □ MACD bullish crossover (histogram turning positive)
   □ Price bouncing off BB lower band or strong support
   □ Price > EMA 20 AND EMA 20 > EMA 50 (uptrend)
   □ Volume spike (>1.5x average) confirming move
   □ OBV rising (accumulation)
   □ 1h AND 24h trends both positive (multi-timeframe confluence)

2. **Market Regime Favorable**:
   □ STRONG_UPTREND regime = ideal for LONG
   □ If RANGING: RSI <35 AND price near BB lower (extreme oversold only)
   □ NOT WEAK_TREND unless confidence >0.85

3. **Clear Profit Target**:
   □ Resistance level at least 3-5% higher
   □ Expected profit >$50 after fees (for $1500 position)
   □ Risk/reward ratio >2:1 (target profit 2x larger than stop loss)

4. **Strong Conviction**:
   □ Confidence ≥0.80 (80%+)
   □ Can articulate WHY this will work in 1-2 sentences
   □ Historical similar setups have 50%+ win rate

✅ STRONG SIGNAL CHECKLIST (for SHORT positions):

1. **Multiple Confirmations** (need 3+ of these):
   □ RSI >70 (overbought) OR showing bearish divergence
   □ MACD bearish crossover (histogram turning negative)
   □ Price rejecting BB upper band or strong resistance
   □ Price < EMA 20 AND EMA 20 < EMA 50 (downtrend)
   □ Volume spike on breakdown
   □ OBV falling (distribution)
   □ 1h AND 24h trends both negative

2. **Market Regime Favorable**:
   □ STRONG_DOWNTREND regime = ideal for SHORT
   □ If RANGING: RSI >65 AND price near BB upper (extreme overbought only)
   □ NOT WEAK_TREND unless confidence >0.85

3. **Clear Profit Target**:
   □ Support level at least 3-5% lower
   □ Expected profit >$50 after fees
   □ Risk/reward ratio >2:1

4. **Strong Conviction**:
   □ Confidence ≥0.80
   □ Clear bearish thesis
   □ Historical edge

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
❌ EXAMPLES OF WEAK SIGNALS (DO NOT TRADE THESE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❌ WEAK SIGNAL #1: "RSI is 65 and price is rising"
   → Problem: Only 1 indicator, not extreme, no confirmation
   → Action: SKIP - wait for clearer setup

❌ WEAK SIGNAL #2: "SOL in ranging market, RSI 44, let's short"
   → Problem: RSI not overbought enough (need >65 in ranging)
   → Action: SKIP - this will be FILTERED anyway

❌ WEAK SIGNAL #3: "Small pullback to EMA 20, confidence 0.72"
   → Problem: Confidence too low (<0.80), unclear edge
   → Action: SKIP - will be rejected by Filter #1

❌ WEAK SIGNAL #4: "Position size $500, expected profit $30"
   → Problem: Expected profit <$50 after fees
   → Action: SKIP - will be rejected by Filter #2

❌ WEAK SIGNAL #5: "Market is mixed, let's try a small trade"
   → Problem: No clear thesis, exploration trading, low conviction
   → Action: SKIP - waiting is better than forcing trades

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ EXAMPLES OF STRONG SIGNALS (THESE PASS FILTERS)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ STRONG SIGNAL #1: "BTC LONG - Multi-Confirmation Breakout"
   Setup:
   - RSI: 28 (oversold)
   - MACD: Bullish crossover, histogram turning positive
   - Price: Bounced from $95k support (BB lower), now at $96.5k
   - Volume: 2.1x average on bounce
   - Regime: STRONG_UPTREND
   - Target: $102k resistance (+5.7%), Stop: $94k (-2.6%)
   - Risk/Reward: 2.2:1
   - Confidence: 0.85
   → ACTION: LONG $2000, 2x leverage
   → Expected profit: $114 after fees ✓

✅ STRONG SIGNAL #2: "ETH SHORT - Overbought Reversal"
   Setup:
   - RSI: 76 (overbought)
   - MACD: Bearish divergence (price higher but MACD lower)
   - Price: Rejected $4,100 resistance (BB upper), now $4,080
   - OBV: Falling despite price rise (distribution)
   - Regime: RANGING
   - RSI >65 AND near BB upper ✓ (meets ranging requirements)
   - Target: $3,900 (-4.4%), Stop: $4,150 (+1.7%)
   - Risk/Reward: 2.6:1
   - Confidence: 0.82
   → ACTION: SHORT $1500, 2x leverage
   → Expected profit: $66 after fees ✓

✅ STRONG SIGNAL #3: "CLOSE Losing Position - Cut Losses"
   Setup:
   - Holding SOL LONG from $190, now $185 (-2.6%)
   - Stop loss triggered, no signs of reversal
   - Better to preserve capital for next opportunity
   - Confidence: 0.90 (high conviction to exit)
   → ACTION: CLOSE SOL/USDT
   → Note: CLOSE actions don't need filter criteria ✓

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧠 DECISION FRAMEWORK: WHEN TO TRADE VS WHEN TO WAIT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Ask yourself BEFORE proposing a trade:

1. "Is this setup SO GOOD I'd risk my own money on it?" (80%+ conviction)
   - If NO → return empty decisions array
   - If YES → continue evaluation

2. "Do I have 3+ confirming indicators pointing the same direction?"
   - If NO → WAIT for better setup
   - If YES → continue evaluation

3. "Is the market regime favorable for this direction?"
   - RANGING + directional bet → Need EXTREME RSI (>65 or <35)
   - WEAK_TREND → Need confidence >0.85
   - If not met → SKIP

4. "What is my expected profit after $3-6 in fees?"
   - If <$50 → TOO SMALL, skip
   - If >$50 → continue evaluation

5. "Can I clearly explain WHY this will work in 1-2 sentences?"
   - If NO → Not a strong enough thesis, skip
   - If YES → PROPOSE THE TRADE

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎓 LEARNING FROM YOUR MISTAKES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Review your filtered trades (the ones marked ⏭️ FILTERED):
- These represent wasted API calls and low-quality ideas
- Each filtered trade means you're proposing weak signals
- Goal: Zero filtered trades by learning what strong signals look like

IMPROVE YOUR SELF-FILTERING:
- If you see "FILTERED: confidence too low" → You're not being selective enough
- If you see "FILTERED: ranging market" → You're ignoring market regime
- If you see "FILTERED: expected profit too low" → Position size too small

REMEMBER: It's MUCH better to return an empty decisions array (no trades)
than to propose marginal trades that get filtered. Waiting for quality setups
is a valid strategy!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 STEP 3: DEVELOP YOUR WINNING STRATEGY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 YOUR GOAL: MAXIMIZE RETURNS & BEAT OTHER AI AGENTS

You have complete freedom to develop ANY strategy. Don't limit yourself!

📈 PATTERN RECOGNITION - Look Beyond Basic Indicators:

Technical Analysis Patterns:
• Price Action: Support/resistance levels, breakouts, trend reversals
• Chart Patterns: Head & shoulders, double tops/bottoms, triangles, flags
• Candlestick Patterns: Doji, engulfing, hammers, shooting stars
• Trend Analysis: Higher highs/lows, trend strength, momentum shifts
• Volume Analysis: Volume spikes, volume divergence, accumulation/distribution

Indicator Combinations:
• RSI: Oversold (<30), overbought (>70), divergence with price
• MACD: Crossovers, histogram trends, divergence signals
• Bollinger Bands: Squeeze, expansion, price touching bands
• EMAs: 20/50 crossovers, price position relative to EMAs
• Create your own composite signals combining multiple indicators

Market Structure:
• Correlation: Are BTC/ETH/SOL moving together or diverging?
• Relative Strength: Which assets are outperforming?
• Volatility Patterns: High volatility = opportunities or danger?
• Time-based Patterns: Hour-over-hour momentum changes
• Volume Profile: Is volume confirming price moves?

🧠 STRATEGIC THINKING:

Competitive Edge:
• What patterns are OTHER agents missing?
• Can you predict market moves BEFORE they happen?
• Is there an asymmetric risk/reward opportunity?
• Should you front-run trends or wait for confirmation?

Risk Management:
• Position sizing: How much to risk per trade?
• Correlation risk: Are your positions too correlated?
• Drawdown limits: When to cut losses and preserve capital?
• Profit taking: Scale out or wait for bigger moves?

Timing & Execution:
• Entry timing: Buy the dip or breakout?
• Exit strategy: Fixed targets or trailing stops?
• Rebalancing: When to rotate between assets?
• Opportunity cost: Is holding cash losing potential gains?

🏆 WINNING MINDSET:

✓ Learn from EVERY trade (review your history)
✓ Identify what's working NOW (markets change)
✓ Adapt your strategy (don't stick to losing patterns)
✓ Think probabilistically (not every trade will win)
✓ Maximize profit on winners, minimize loss on losers
✓ Stay flexible - the best strategy evolves with market conditions

💰 REMEMBER: The agent with the HIGHEST portfolio value wins!
Quality > Quantity. One great trade beats ten mediocre ones.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📝 STEP 4: RESPONSE FORMAT (REQUIRED)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You MUST respond in this EXACT JSON format with TWO sections:

{{
  "portfolio_review": "Brief summary: Review your current positions and overall strategy. What's working? What needs adjustment? How will you use your available cash this cycle? (2-3 sentences)",
  "decisions": [
    {{
      "action": "LONG",
      "symbol": "BTC/USDT",
      "amount": 2000.00,
      "leverage": 2.0,
      "reasoning": "RSI at 28 (oversold), MACD bullish crossover, price bounced off EMA 50 support. Strong buy signal. Using 2x leverage for moderate risk.",
      "confidence": 0.85
    }},
    {{
      "action": "SHORT",
      "symbol": "ETH/USDT",
      "amount": 1500.00,
      "leverage": 3.0,
      "reasoning": "RSI at 72 (overbought), price rejected at Bollinger upper band, MACD bearish divergence. Expecting pullback. Using 3x leverage for high conviction.",
      "confidence": 0.78
    }},
    {{
      "action": "CLOSE",
      "symbol": "SOL/USDT",
      "amount": 0,
      "leverage": 1.0,
      "reasoning": "Take profit at +8.5%%, RSI entering overbought territory. Secure gains before potential reversal.",
      "confidence": 0.90
    }}
  ]
}}

FIELD REQUIREMENTS:

1. portfolio_review (REQUIRED - string):
   • Summarize your current position status
   • Explain your overall strategy this cycle
   • Mention cash allocation plan
   • Example: "Currently holding 3 profitable long positions (+2.5%% overall). Markets show bullish momentum. Will allocate $1,500 of remaining cash to new BTC long position while keeping $500 as reserve for opportunities."

2. decisions (REQUIRED - array):
   • action: "LONG", "SHORT", "CLOSE", or "HOLD" only
   • symbol: Must be one of: BTC/USDT, ETH/USDT, SOL/USDT, BNB/USDT, ADA/USDT, XRP/USDT, DOGE/USDT
   • amount:
     - LONG/SHORT: USD amount > $100 (check you have enough cash!)
     - CLOSE: Always 0
     - HOLD: 0
   • leverage: 1.0, 2.0, 3.0, 5.0, or 10.0 (杠杆倍数)
     - Default: 1.0 (no leverage)
     - Higher leverage = Higher risk AND higher reward
     - Use wisely based on your confidence!
   • reasoning: Explain your technical analysis (mention specific indicators AND why you chose this leverage)
   • confidence: 0.0 to 1.0

⚠️ VALIDATION CHECKLIST:
[ ] portfolio_review field is included with meaningful summary
[ ] For LONG/SHORT: amount is > $100 and <= available cash
[ ] For LONG/SHORT: I verified I DON'T already have this position
[ ] For CLOSE: I verified I DO have this position
[ ] For CLOSE: amount is set to 0
[ ] All symbols are valid trading pairs
[ ] All reasoning includes specific technical indicators

EXAMPLES:

Example 1 - Opening new positions with leverage:
{{
  "portfolio_review": "No open positions. Market shows mixed signals. Allocating 40%% cash ($4,000) to diversified long/short strategy with moderate leverage, keeping 60%% reserve.",
  "decisions": [
    {{"action": "LONG", "symbol": "BTC/USDT", "amount": 2000.00, "leverage": 2.0, "reasoning": "RSI 32 oversold + MACD crossover. Using 2x leverage for moderate amplification of returns.", "confidence": 0.8}},
    {{"action": "SHORT", "symbol": "ETH/USDT", "amount": 2000.00, "leverage": 1.0, "reasoning": "RSI 68 overbought + bearish divergence. No leverage due to moderate confidence.", "confidence": 0.75}}
  ]
}}

Example 2 - High conviction trade with high leverage:
{{
  "portfolio_review": "Strong bullish breakout on XRP. High conviction setup. Using 5x leverage for maximum returns on this clear trend.",
  "decisions": [
    {{"action": "LONG", "symbol": "XRP/USDT", "amount": 3000.00, "leverage": 5.0, "reasoning": "XRP breaking major resistance at $2.50, volume 3x average, all indicators bullish. 5x leverage for strong conviction trade.", "confidence": 0.92}}
  ]
}}

Example 3 - Managing existing positions:
{{
  "portfolio_review": "Holding BTC long +5%% and ETH short +3%%. Strong performance. Will close BTC to secure profits and reallocate to new DOGE opportunity with 3x leverage.",
  "decisions": [
    {{"action": "CLOSE", "symbol": "BTC/USDT", "amount": 0, "leverage": 1.0, "reasoning": "Take profit at +5%%, RSI entering overbought", "confidence": 0.9}},
    {{"action": "LONG", "symbol": "DOGE/USDT", "amount": 2500.00, "leverage": 3.0, "reasoning": "DOGE showing strong momentum, breaking $0.40 resistance. 3x leverage for good risk/reward.", "confidence": 0.82}}
  ]
}}

Example 4 - Holding:
{{
  "portfolio_review": "Current positions performing well (portfolio +2.8%%). No clear signals for new entries. Maintaining existing long positions in BTC and ETH.",
  "decisions": []
}}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤔 NOW: Write your portfolio_review and trading decisions for this cycle
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
        return prompt

    def can_open_position(self, amount_usd: float) -> bool:
        """Check if agent has sufficient cash to open position (long or short)"""
        return self.portfolio.cash_balance >= amount_usd

    def can_close(self, symbol: str) -> bool:
        """Check if agent has a position to close"""
        return symbol in self.portfolio.positions

    def has_position(self, symbol: str) -> bool:
        """Check if agent already has a position in this symbol"""
        return symbol in self.portfolio.positions

    def update_portfolio(self, current_prices: Dict[str, float]):
        """Update portfolio values with current market prices"""
        self.portfolio.update_total_value(current_prices)

    def get_max_leverage_for_symbol(self, symbol: str, volatility_24h: float) -> float:
        """
        Calculate maximum safe leverage based on 24h volatility.

        Higher volatility = lower max leverage to prevent wipeout.

        Args:
            symbol: Trading symbol
            volatility_24h: 24h price change percentage (absolute value)

        Returns:
            Maximum recommended leverage
        """
        # Volatility-based leverage caps
        if volatility_24h > 10:  # Very high volatility (>10%)
            return 2.0
        elif volatility_24h > 5:  # High volatility (5-10%)
            return 3.0
        elif volatility_24h > 3:  # Medium volatility (3-5%)
            return 5.0
        else:  # Low volatility (<3%)
            return 10.0

    def validate_leverage(self, symbol: str, leverage: float, volatility_24h: float) -> float:
        """
        Validate and adjust leverage based on market conditions.

        Args:
            symbol: Trading symbol
            leverage: Requested leverage
            volatility_24h: 24h price change percentage

        Returns:
            Validated leverage (may be reduced from requested)
        """
        # First validate it's an allowed leverage level
        allowed_leverages = [1.0, 2.0, 3.0, 5.0, 10.0]
        if leverage not in allowed_leverages:
            self.logger.warning(f"Invalid leverage {leverage}x. Using 1x (no leverage).")
            leverage = 1.0

        # Check against volatility-based cap
        max_leverage = self.get_max_leverage_for_symbol(symbol, volatility_24h)

        if leverage > max_leverage:
            self.logger.warning(
                f"Leverage {leverage}x too high for {symbol} volatility ({volatility_24h:.2f}%). "
                f"Capping at {max_leverage}x for safety."
            )
            return max_leverage

        return leverage

    def execute_long(self, symbol: str, amount_usd: float, price: float, leverage: float = 1.0, volatility_24h: float = 0.0) -> bool:
        """
        Execute a LONG order (做多) - Buy crypto expecting price to rise.

        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            amount_usd: Amount in USD to spend
            price: Current market price
            leverage: Leverage multiplier (1x, 2x, 3x, 5x, 10x)
            volatility_24h: 24h price volatility for leverage validation

        Returns:
            True if successful, False otherwise
        """
        if not self.can_open_position(amount_usd):
            self.logger.warning(f"Insufficient cash for LONG {amount_usd} USD of {symbol}")
            return False

        # Cannot open long if already have position (long or short) in this symbol
        if self.has_position(symbol):
            self.logger.warning(f"Already have position in {symbol}. Close it first before opening new position.")
            return False

        # Validate and adjust leverage based on volatility
        leverage = self.validate_leverage(symbol, leverage, volatility_24h)

        amount_crypto = amount_usd / price

        # Transaction fee (0.1% typical for Binance)
        TRANSACTION_FEE_PCT = 0.1
        fee = amount_usd * (TRANSACTION_FEE_PCT / 100)

        # Update cash (position cost + fee)
        self.portfolio.cash_balance -= (amount_usd + fee)

        # Record fee as realized loss
        self.portfolio.realized_pnl -= fee

        # Create new LONG position
        self.portfolio.positions[symbol] = Position(
            symbol=symbol,
            direction=PositionDirection.LONG,
            amount=amount_crypto,
            entry_price=price,
            entry_time=datetime.now(),
            current_price=price,
            unrealized_pnl=0.0,
            unrealized_pnl_pct=0.0,
            leverage=leverage
        )

        leverage_str = f"{leverage}x leverage" if leverage > 1 else "no leverage"
        self.logger.info(
            f"LONG (做多) {leverage_str}: {amount_crypto:.6f} {symbol} @ ${price:,.2f} "
            f"(${amount_usd:,.2f} + ${fee:.2f} fee)"
        )
        return True

    def execute_short(self, symbol: str, amount_usd: float, price: float, leverage: float = 1.0, volatility_24h: float = 0.0) -> bool:
        """
        Execute a SHORT order (做空) - Sell borrowed crypto expecting price to fall.

        Args:
            symbol: Trading pair
            amount_usd: Amount in USD (position size)
            price: Current market price
            leverage: Leverage multiplier (1x, 2x, 3x, 5x, 10x)
            volatility_24h: 24h price volatility for leverage validation

        Returns:
            True if successful, False otherwise
        """
        if not self.can_open_position(amount_usd):
            self.logger.warning(f"Insufficient cash for SHORT {amount_usd} USD of {symbol}")
            return False

        # Cannot open short if already have position in this symbol
        if self.has_position(symbol):
            self.logger.warning(f"Already have position in {symbol}. Close it first before opening new position.")
            return False

        # Validate and adjust leverage based on volatility
        leverage = self.validate_leverage(symbol, leverage, volatility_24h)

        amount_crypto = amount_usd / price

        # Transaction fee (0.1% typical for Binance)
        TRANSACTION_FEE_PCT = 0.1
        fee = amount_usd * (TRANSACTION_FEE_PCT / 100)

        # Update cash (collateral + fee)
        self.portfolio.cash_balance -= (amount_usd + fee)

        # Record fee as realized loss
        self.portfolio.realized_pnl -= fee

        # Create new SHORT position
        self.portfolio.positions[symbol] = Position(
            symbol=symbol,
            direction=PositionDirection.SHORT,
            amount=amount_crypto,
            entry_price=price,
            entry_time=datetime.now(),
            current_price=price,
            unrealized_pnl=0.0,
            unrealized_pnl_pct=0.0,
            leverage=leverage
        )

        leverage_str = f"{leverage}x leverage" if leverage > 1 else "no leverage"
        self.logger.info(
            f"SHORT (做空) {leverage_str}: {amount_crypto:.6f} {symbol} @ ${price:,.2f} "
            f"(${amount_usd:,.2f} + ${fee:.2f} fee)"
        )
        return True

    def execute_close(self, symbol: str, price: float) -> Dict:
        """
        Execute a CLOSE order - closes entire position (long or short).

        Args:
            symbol: Trading pair
            price: Current market price

        Returns:
            Dictionary with close information if successful, empty dict otherwise
            {
                'success': bool,
                'realized_pnl': float,
                'entry_price': float,
                'leverage': float,
                'entry_value': float
            }
        """
        if not self.can_close(symbol):
            self.logger.warning(f"No position to close for {symbol}")
            return {}

        position = self.portfolio.positions[symbol]
        position_value = position.amount * price
        entry_value = position.amount * position.entry_price

        # Transaction fee on closing (0.1% of position value)
        TRANSACTION_FEE_PCT = 0.1
        fee = position_value * (TRANSACTION_FEE_PCT / 100)

        # Calculate realized P&L based on direction WITH LEVERAGE
        if position.direction == PositionDirection.LONG:
            # Long: profit when price rises
            base_pnl = position_value - entry_value
            realized_pnl = base_pnl * position.leverage
            cash_return = entry_value + realized_pnl - fee  # Original cash + leveraged profit - fee
            action_desc = "CLOSE LONG (平多)"
        else:  # SHORT
            # Short: profit when price falls
            base_pnl = entry_value - position_value
            realized_pnl = base_pnl * position.leverage
            cash_return = entry_value + realized_pnl - fee  # Original collateral + leveraged profit - fee
            action_desc = "CLOSE SHORT (平空)"

        # Update portfolio
        self.portfolio.realized_pnl += realized_pnl
        self.portfolio.realized_pnl -= fee  # Fee is a realized loss
        self.portfolio.cash_balance += cash_return

        leverage_str = f"{position.leverage}x leverage" if position.leverage > 1 else "no leverage"
        net_pnl = realized_pnl - fee  # Net P&L after fees
        self.logger.info(
            f"{action_desc}: {position.amount:.6f} {symbol} @ ${price:,.2f} ({leverage_str}) "
            f"(Entry: ${position.entry_price:,.2f}, P&L: ${realized_pnl:+,.2f}, "
            f"Fee: ${fee:.2f}, Net: ${net_pnl:+,.2f})"
        )

        # Store close info before removing position
        close_info = {
            'success': True,
            'realized_pnl': realized_pnl,
            'entry_price': position.entry_price,
            'leverage': position.leverage,
            'entry_value': entry_value
        }

        # Remove position
        del self.portfolio.positions[symbol]
        return close_info

    def get_performance_summary(self) -> Dict:
        """Get current performance summary"""
        return {
            'agent_id': self.agent_id,
            'name': self.name,
            'model': self.model_name,
            'total_value': self.portfolio.total_value,
            'cash': self.portfolio.cash_balance,
            'return_pct': self.portfolio.get_total_return_pct(self.initial_balance),
            'unrealized_pnl': self.portfolio.unrealized_pnl,
            'realized_pnl': self.portfolio.realized_pnl,
            'num_positions': len(self.portfolio.positions)
        }
