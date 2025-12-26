"""Data models for Alpha Arena AI trading agents"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum


class PositionDirection(Enum):
    """Position direction: Long (做多) or Short (做空)"""
    LONG = "LONG"   # 做多 - Profit when price rises
    SHORT = "SHORT" # 做空 - Profit when price falls


class TradeAction(Enum):
    """Trading actions for long/short positions"""
    LONG = "LONG"           # 做多 - Open long position (buy crypto, profit from price increase)
    SHORT = "SHORT"         # 做空 - Open short position (sell borrowed crypto, profit from price decrease)
    CLOSE = "CLOSE"         # Close existing position (works for both long and short)
    HOLD = "HOLD"           # No action this cycle


@dataclass
class MarketData:
    """Market data provided to AI agents every 5 minutes"""
    timestamp: datetime
    prices: Dict[str, float]  # {'BTC/USDT': 67234.12, ...}
    volume_24h: Dict[str, float]
    price_change_24h: Dict[str, float]  # Percentage
    price_change_1h: Dict[str, float]
    indicators: Dict[str, Dict[str, float]]  # Technical indicators per symbol

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'timestamp': self.timestamp.isoformat(),
            'prices': self.prices,
            'volume_24h': self.volume_24h,
            'price_change_24h': self.price_change_24h,
            'price_change_1h': self.price_change_1h,
            'indicators': self.indicators
        }


@dataclass
class Position:
    """An open trading position (Long or Short)"""
    symbol: str
    direction: PositionDirection  # LONG (做多) or SHORT (做空)
    amount: float  # Amount of crypto (always positive, represents size)
    entry_price: float
    entry_time: datetime
    current_price: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    leverage: float = 1.0  # Leverage multiplier (1x = no leverage, 2x, 3x, 5x, 10x)
    stop_loss_pct: float = 10.0  # Stop-loss threshold percentage (default 10%)
    cycles_in_loss: int = 0  # Number of consecutive cycles this position has been losing
    max_cycles_in_loss: int = 6  # Close position after this many losing cycles (30 minutes with 5min cycles)

    def update_price(self, current_price: float):
        """
        Update position with current price.

        LONG positions (做多): profit when price rises
        SHORT positions (做空): profit when price falls

        Leverage (杠杆) multiplies both gains AND losses:
        - 2x leverage = 2x returns (but also 2x risk)
        - 5x leverage = 5x returns (but also 5x risk)
        """
        self.current_price = current_price

        if self.direction == PositionDirection.LONG:
            # Long: Buy low, sell high - profit when price increases
            base_pnl = (current_price - self.entry_price) * self.amount
            self.unrealized_pnl = base_pnl * self.leverage
        else:  # SHORT
            # Short: Sell high, buy low - profit when price decreases
            base_pnl = (self.entry_price - current_price) * self.amount
            self.unrealized_pnl = base_pnl * self.leverage

        # Calculate percentage based on entry value (WITHOUT leverage multiplier for the base)
        entry_value = self.entry_price * self.amount
        self.unrealized_pnl_pct = (self.unrealized_pnl / entry_value) * 100

        # Track cycles in loss for time-based stop
        if self.unrealized_pnl < 0:
            self.cycles_in_loss += 1
        else:
            self.cycles_in_loss = 0  # Reset if profitable

    def should_stop_out(self, current_price: float) -> bool:
        """
        Check if position should be stopped out based on stop-loss.

        Uses leverage-adjusted stop-loss:
        - Higher leverage = tighter stops to prevent account wipeout
        - Example: 10x leverage with 10% stop = triggers at -1% price move
                   (because -1% × 10x = -10% account loss)

        Returns:
            True if stop-loss should be triggered, False otherwise
        """
        # Leverage-adjusted stop-loss
        # The actual price move allowed = stop_loss_pct / leverage
        # This ensures total loss doesn't exceed stop_loss_pct
        adjusted_stop = self.stop_loss_pct / self.leverage

        if self.direction == PositionDirection.LONG:
            # For LONG: stop if price drops below entry by adjusted_stop %
            price_change_pct = ((current_price - self.entry_price) / self.entry_price) * 100
            return price_change_pct < -adjusted_stop
        else:  # SHORT
            # For SHORT: stop if price rises above entry by adjusted_stop %
            price_change_pct = ((current_price - self.entry_price) / self.entry_price) * 100
            return price_change_pct > adjusted_stop

    def get_stop_loss_price(self) -> float:
        """
        Calculate the stop-loss price for this position.

        Returns:
            The price at which stop-loss would be triggered
        """
        adjusted_stop = self.stop_loss_pct / self.leverage

        if self.direction == PositionDirection.LONG:
            # For LONG: stop-loss is below entry price
            return self.entry_price * (1 - adjusted_stop / 100)
        else:  # SHORT
            # For SHORT: stop-loss is above entry price
            return self.entry_price * (1 + adjusted_stop / 100)

    def should_time_stop(self) -> bool:
        """
        Check if position should be closed due to time-based stop.

        If a position has been losing for too many consecutive cycles,
        close it to prevent holding losers indefinitely.

        Returns:
            True if position has been losing for >= max_cycles_in_loss
        """
        return self.cycles_in_loss >= self.max_cycles_in_loss and self.unrealized_pnl < 0


@dataclass
class Portfolio:
    """AI agent's portfolio state"""
    agent_id: str
    cash_balance: float
    positions: Dict[str, Position] = field(default_factory=dict)
    total_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    max_daily_loss_pct: float = 20.0  # Circuit breaker at -20% loss
    trading_suspended: bool = False  # Set to True when circuit breaker triggers

    def update_total_value(self, current_prices: Dict[str, float]):
        """Recalculate total portfolio value"""
        positions_value = 0.0
        self.unrealized_pnl = 0.0

        for symbol, position in self.positions.items():
            if symbol in current_prices:
                position.update_price(current_prices[symbol])
                # For leveraged positions, use equity value (entry + P&L), not market value
                entry_value = position.amount * position.entry_price
                position_equity = entry_value + position.unrealized_pnl
                positions_value += position_equity
                self.unrealized_pnl += position.unrealized_pnl

        self.total_value = self.cash_balance + positions_value

    def get_total_return_pct(self, initial_balance: float) -> float:
        """Calculate total return percentage"""
        return ((self.total_value - initial_balance) / initial_balance) * 100

    def is_circuit_breaker_triggered(self, initial_balance: float) -> bool:
        """
        Check if portfolio has lost too much and should halt trading.

        Circuit breaker protects against catastrophic losses by stopping
        all trading when losses exceed max_daily_loss_pct.

        Args:
            initial_balance: The starting balance to compare against

        Returns:
            True if losses exceed threshold, False otherwise
        """
        if initial_balance <= 0:
            return False

        current_loss_pct = ((initial_balance - self.total_value) / initial_balance) * 100
        return current_loss_pct >= self.max_daily_loss_pct

    def get_current_loss_pct(self, initial_balance: float) -> float:
        """
        Get current loss percentage relative to initial balance.

        Args:
            initial_balance: The starting balance

        Returns:
            Loss percentage (positive number means loss)
        """
        if initial_balance <= 0:
            return 0.0

        return ((initial_balance - self.total_value) / initial_balance) * 100


@dataclass
class TradingDecision:
    """AI agent's trading decision"""
    agent_id: str
    action: TradeAction
    symbol: str
    amount: float  # Amount in USD for BUY, amount in crypto for SELL
    reasoning: str
    confidence: float  # 0-1
    leverage: float = 1.0  # Leverage multiplier (1x, 2x, 3x, 5x, 10x)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'agent_id': self.agent_id,
            'action': self.action.value,
            'symbol': self.symbol,
            'amount': self.amount,
            'reasoning': self.reasoning,
            'confidence': self.confidence,
            'leverage': self.leverage,
            'timestamp': self.timestamp.isoformat()
        }


@dataclass
class Trade:
    """Completed trade record"""
    agent_id: str
    symbol: str
    action: str  # 'BUY' or 'SELL' or 'CLOSE_LONG' or 'CLOSE_SHORT'
    amount: float  # Amount of crypto
    price: float
    value: float  # Total value in USD
    timestamp: datetime
    reasoning: str
    realized_pnl: float = 0.0  # Realized profit/loss for CLOSE trades (includes leverage)
    entry_price: float = 0.0  # Entry price for CLOSE trades
    leverage: float = 1.0  # Leverage used in the position
    fee: float = 0.0  # Transaction fee paid (0.1% of value)

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'agent_id': self.agent_id,
            'symbol': self.symbol,
            'action': self.action,
            'amount': self.amount,
            'price': self.price,
            'value': self.value,
            'timestamp': self.timestamp.isoformat(),
            'reasoning': self.reasoning,
            'realized_pnl': self.realized_pnl,
            'entry_price': self.entry_price,
            'leverage': self.leverage,
            'fee': self.fee
        }


@dataclass
class AgentPerformance:
    """Performance metrics for an AI agent"""
    agent_id: str
    agent_name: str
    total_value: float
    total_return_pct: float
    realized_pnl: float
    unrealized_pnl: float
    num_trades: int
    win_rate: float
    sharpe_ratio: float
    max_drawdown_pct: float
    current_positions: int
    last_updated: datetime
    total_fees_paid: float = 0.0  # Total transaction fees paid
    avg_leverage: float = 1.0  # Average leverage used
    avg_confidence: float = 0.0  # Average decision confidence
    biggest_win: float = 0.0  # Largest winning trade
    biggest_loss: float = 0.0  # Largest losing trade
    hold_time_long_pct: float = 0.0  # % time holding LONG
    hold_time_short_pct: float = 0.0  # % time holding SHORT
    hold_time_flat_pct: float = 0.0  # % time with no positions

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'agent_id': self.agent_id,
            'agent_name': self.agent_name,
            'total_value': self.total_value,
            'total_return_pct': self.total_return_pct,
            'realized_pnl': self.realized_pnl,
            'unrealized_pnl': self.unrealized_pnl,
            'num_trades': self.num_trades,
            'win_rate': self.win_rate,
            'sharpe_ratio': self.sharpe_ratio,
            'max_drawdown_pct': self.max_drawdown_pct,
            'current_positions': self.current_positions,
            'total_fees_paid': self.total_fees_paid,
            'avg_leverage': self.avg_leverage,
            'avg_confidence': self.avg_confidence,
            'biggest_win': self.biggest_win,
            'biggest_loss': self.biggest_loss,
            'hold_time_long_pct': self.hold_time_long_pct,
            'hold_time_short_pct': self.hold_time_short_pct,
            'hold_time_flat_pct': self.hold_time_flat_pct,
            'last_updated': self.last_updated.isoformat()
        }
