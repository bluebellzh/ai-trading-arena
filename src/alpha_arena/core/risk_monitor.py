"""Risk Monitor - Continuous position monitoring for stop-loss and circuit breakers"""

import asyncio
import logging
from typing import List
from datetime import datetime

from src.alpha_arena.core.ai_agent import AIAgent
from src.alpha_arena.data.market_feed import MarketDataFeed
from src.alpha_arena.database.arena_db import ArenaDatabase
from src.alpha_arena.core.models import Trade


class RiskMonitor:
    """
    Monitors positions between trading cycles for risk management.

    Features:
    - Stop-loss monitoring (checks every minute)
    - Circuit breaker enforcement
    - Emergency position closing
    - Risk alerts logging
    """

    def __init__(self, market_feed: MarketDataFeed, database: ArenaDatabase, check_interval: int = 60):
        """
        Initialize risk monitor.

        Args:
            market_feed: Market data feed for price updates
            database: Database for logging emergency closes
            check_interval: How often to check positions (seconds, default: 60)
        """
        self.market_feed = market_feed
        self.db = database
        self.check_interval = check_interval
        self.is_running = False
        self.logger = logging.getLogger("AlphaArena.RiskMonitor")
        self.agents = []

    async def start_monitoring(self, agents: List[AIAgent]):
        """
        Start continuous position monitoring.

        Args:
            agents: List of AI agents to monitor
        """
        self.agents = agents
        self.is_running = True
        self.logger.info(f"🛡️ Risk Monitor started - checking every {self.check_interval}s")

        try:
            while self.is_running:
                await self._check_all_positions()
                await asyncio.sleep(self.check_interval)
        except Exception as e:
            self.logger.error(f"Risk monitor error: {e}", exc_info=True)

    async def _check_all_positions(self):
        """Check all positions for stop-loss and circuit breakers"""
        try:
            # Fetch current market data
            market_data = await self.market_feed.get_latest_data()

            for agent in self.agents:
                # Skip if agent has no positions
                if not agent.portfolio.positions:
                    continue

                # Update portfolio with current prices
                agent.update_portfolio(market_data.prices)

                # Check circuit breaker first
                if agent.portfolio.is_circuit_breaker_triggered(agent.initial_balance):
                    if not agent.portfolio.trading_suspended:
                        await self._trigger_circuit_breaker(agent, market_data.prices)
                    continue  # Skip further checks if suspended

                # Check each position for stop-loss and time-based stop
                positions_to_close = []
                for symbol, position in agent.portfolio.positions.items():
                    current_price = market_data.prices.get(symbol)
                    if not current_price:
                        continue

                    # Check price-based stop-loss
                    if position.should_stop_out(current_price):
                        positions_to_close.append((symbol, current_price, position, 'PRICE_STOP'))
                    # Check time-based stop-loss
                    elif position.should_time_stop():
                        positions_to_close.append((symbol, current_price, position, 'TIME_STOP'))

                # Close positions that hit stop-loss
                for symbol, price, position, stop_type in positions_to_close:
                    await self._execute_stop_loss(agent, symbol, price, position, stop_type)

        except Exception as e:
            self.logger.error(f"Error checking positions: {e}", exc_info=True)

    async def _execute_stop_loss(self, agent: AIAgent, symbol: str, current_price: float, position, stop_type: str = 'PRICE_STOP'):
        """
        Execute stop-loss for a position.

        Args:
            agent: The AI agent
            symbol: Trading symbol
            current_price: Current market price
            position: Position object
            stop_type: Type of stop ('PRICE_STOP' or 'TIME_STOP')
        """
        try:
            # Calculate loss info before closing
            entry_value = position.amount * position.entry_price
            position.update_price(current_price)
            unrealized_pnl = position.unrealized_pnl
            pnl_pct = position.unrealized_pnl_pct

            if stop_type == 'TIME_STOP':
                self.logger.warning(
                    f"⏰ TIME-BASED STOP TRIGGERED: {agent.name} - {symbol} {position.direction.value}\n"
                    f"   Entry: ${position.entry_price:,.2f} | Current: ${current_price:,.2f}\n"
                    f"   Leverage: {position.leverage}x | Cycles in loss: {position.cycles_in_loss}\n"
                    f"   Loss: ${unrealized_pnl:,.2f} ({pnl_pct:.2f}%)\n"
                    f"   Reason: Position losing for {position.cycles_in_loss} consecutive cycles (max: {position.max_cycles_in_loss})"
                )
            else:
                self.logger.warning(
                    f"🛑 PRICE STOP-LOSS TRIGGERED: {agent.name} - {symbol} {position.direction.value}\n"
                    f"   Entry: ${position.entry_price:,.2f} | Current: ${current_price:,.2f}\n"
                    f"   Leverage: {position.leverage}x | Stop-Loss: {position.stop_loss_pct}%\n"
                    f"   Loss: ${unrealized_pnl:,.2f} ({pnl_pct:.2f}%)\n"
                    f"   Reason: Leverage-adjusted stop hit at {position.get_stop_loss_price():.2f}"
                )

            # Execute close
            close_info = agent.execute_close(symbol, current_price)

            if close_info and close_info.get('success'):
                # Log to database with appropriate action
                action_name = f'{stop_type}_{position.direction.value}'

                if stop_type == 'TIME_STOP':
                    reasoning = (f"TIME-BASED STOP: Position losing for {position.cycles_in_loss} cycles. "
                               f"Entry: ${position.entry_price:,.2f}, "
                               f"Leverage: {position.leverage}x")
                else:
                    reasoning = (f"PRICE STOP-LOSS: Leverage-adjusted stop triggered. "
                               f"Entry: ${position.entry_price:,.2f}, "
                               f"Leverage: {position.leverage}x, "
                               f"Max loss: {position.stop_loss_pct}%")

                trade = Trade(
                    agent_id=agent.agent_id,
                    symbol=symbol,
                    action=action_name,
                    amount=position.amount,
                    price=current_price,
                    value=position.amount * current_price,
                    timestamp=datetime.now(),
                    reasoning=reasoning,
                    realized_pnl=close_info['realized_pnl'],
                    entry_price=position.entry_price,
                    leverage=position.leverage
                )

                # Save to database without decision_id (emergency close)
                self.db.save_trade(trade, decision_id=None)

                self.logger.info(
                    f"   ✓ Stop-loss executed - Portfolio value: ${agent.portfolio.total_value:,.2f}"
                )

        except Exception as e:
            self.logger.error(f"Failed to execute stop-loss for {agent.name} {symbol}: {e}", exc_info=True)

    async def _trigger_circuit_breaker(self, agent: AIAgent, current_prices: dict):
        """
        Trigger circuit breaker - close all positions and suspend trading.

        Args:
            agent: The AI agent
            current_prices: Current market prices
        """
        try:
            loss_pct = agent.portfolio.get_current_loss_pct(agent.initial_balance)

            self.logger.error(
                f"⚠️ CIRCUIT BREAKER TRIGGERED: {agent.name}\n"
                f"   Portfolio value: ${agent.portfolio.total_value:,.2f}\n"
                f"   Initial balance: ${agent.initial_balance:,.2f}\n"
                f"   Loss: {loss_pct:.2f}% (threshold: {agent.portfolio.max_daily_loss_pct}%)\n"
                f"   Action: CLOSING ALL POSITIONS & SUSPENDING TRADING"
            )

            # Close all positions
            positions_closed = 0
            for symbol in list(agent.portfolio.positions.keys()):
                current_price = current_prices.get(symbol)
                if current_price:
                    position = agent.portfolio.positions[symbol]
                    close_info = agent.execute_close(symbol, current_price)

                    if close_info and close_info.get('success'):
                        # Log circuit breaker close
                        trade = Trade(
                            agent_id=agent.agent_id,
                            symbol=symbol,
                            action=f'CIRCUIT_BREAKER_{position.direction.value}',
                            amount=position.amount,
                            price=current_price,
                            value=position.amount * current_price,
                            timestamp=datetime.now(),
                            reasoning=f"CIRCUIT BREAKER: Portfolio loss {loss_pct:.2f}% exceeded "
                                     f"{agent.portfolio.max_daily_loss_pct}% threshold. Emergency close.",
                            realized_pnl=close_info['realized_pnl'],
                            entry_price=position.entry_price,
                            leverage=position.leverage
                        )
                        self.db.save_trade(trade, decision_id=None)
                        positions_closed += 1

            # Suspend trading
            agent.portfolio.trading_suspended = True

            self.logger.error(
                f"   ✓ Circuit breaker executed - {positions_closed} positions closed\n"
                f"   Final portfolio value: ${agent.portfolio.total_value:,.2f}\n"
                f"   🛑 Trading SUSPENDED for {agent.name}"
            )

        except Exception as e:
            self.logger.error(f"Failed to trigger circuit breaker for {agent.name}: {e}", exc_info=True)

    def stop(self):
        """Stop the risk monitor"""
        self.is_running = False
        self.logger.info("🛑 Risk Monitor stopped")
