"""Alpha Arena Orchestrator - Coordinates 5-minute trading cycles"""

import asyncio
import logging
import os
from typing import List, Dict
from datetime import datetime
import sys

from src.alpha_arena.core.ai_agent import AIAgent
from src.alpha_arena.agents.qwen_agent import QwenAgent
from src.alpha_arena.agents.deepseek_agent import DeepSeekAgent
from src.alpha_arena.agents.grok_agent import GrokAgent
from src.alpha_arena.data.market_feed import MarketDataFeed
from src.alpha_arena.database.arena_db import ArenaDatabase
from src.alpha_arena.core.models import Trade, TradeAction
from src.alpha_arena.core.risk_monitor import RiskMonitor
from src.alpha_arena.utils.leaderboard import LeaderboardCalculator
from src.alpha_arena.utils.performance import PerformanceCalculator


class AlphaArenaOrchestrator:
    """
    Orchestrates the Alpha Arena competition.
    Runs continuous 5-minute trading cycles where AI agents compete.
    """

    def __init__(self):
        self.agents: List[AIAgent] = []
        self.market_feed = MarketDataFeed()
        self.db = ArenaDatabase()
        self.leaderboard = LeaderboardCalculator()
        self.performance = PerformanceCalculator()
        self.risk_monitor = RiskMonitor(self.market_feed, self.db, check_interval=60)
        self.is_running = False
        self.cycle_count = 0
        self.logger = self._setup_logger()
        self.risk_monitor_task = None

        # WebSocket broadcast callback (set by dashboard)
        self.broadcast_callback = None

    def _setup_logger(self):
        """Setup logging"""
        logger = logging.getLogger("AlphaArena")
        logger.setLevel(logging.INFO)

        # Console handler
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        ch.setFormatter(formatter)
        logger.addHandler(ch)

        # File handler
        fh = logging.FileHandler('logs/alpha_arena.log')
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(formatter)
        logger.addHandler(fh)

        return logger

    def _is_agent_enabled(self, agent_name: str) -> bool:
        """Check if an agent is enabled via environment variable"""
        env_var = f"ENABLE_{agent_name.upper()}_AGENT"
        value = os.getenv(env_var, "false").lower()
        return value in ("true", "1", "yes", "on")

    def register_agents(self):
        """Initialize competing AI agents based on configuration"""
        self.logger.info("Registering AI agents...")

        # Check which agents are enabled
        agents_config = [
            ("QWEN", QwenAgent, "Qwen3 Max"),
            ("DEEPSEEK", DeepSeekAgent, "DeepSeek V3.1"),
            ("GROK", GrokAgent, "Grok 4")
        ]

        enabled_count = 0
        for env_name, AgentClass, display_name in agents_config:
            if not self._is_agent_enabled(env_name):
                self.logger.info(f"⊘ Skipped: {display_name} (disabled in config)")
                continue

            try:
                agent = AgentClass()
                self.agents.append(agent)
                self.db.register_agent(agent.agent_id, agent.name, agent.model_name, agent.initial_balance)
                self.logger.info(f"✓ Registered: {agent.name}")

                # Load saved portfolio state if exists
                self._load_portfolio_state(agent)

                enabled_count += 1
            except Exception as e:
                self.logger.error(f"✗ Failed to register {display_name}: {e}")

        if enabled_count == 0:
            self.logger.error("❌ No agents registered! Please enable at least one agent in .env")
            raise RuntimeError("No agents available for competition")

        self.logger.info(f"\n✓ Total agents registered: {enabled_count}")

        if not self.agents:
            raise RuntimeError("No agents registered! Check API keys.")

        self.logger.info(f"Total agents registered: {len(self.agents)}")

    async def start_competition(self):
        """Start the Alpha Arena competition (runs continuously)"""
        self.is_running = True

        print("\n" + "="*70)
        print("🏁  ALPHA ARENA - AI TRADING COMPETITION")
        print("="*70)
        print(f"🤖 Competing AI Models: {len(self.agents)}")
        for agent in self.agents:
            print(f"   - {agent.name} ({agent.model_name})")
        print(f"💰 Initial Balance: ${self.agents[0].initial_balance:,.2f} per agent")
        print(f"📊 Trading Symbols: BTC, ETH, SOL, BNB, ADA, XRP, DOGE")
        print(f"⏱️  Cycle Interval: 5 minutes")
        print(f"🛡️  Risk Monitor: Active (checking every 60s)")
        print(f"🎯 Goal: Maximize portfolio returns")
        print("="*70)
        print("🚀 Competition starting...\n")

        try:
            # Start risk monitor in background
            self.risk_monitor_task = asyncio.create_task(self.risk_monitor.start_monitoring(self.agents))

            while self.is_running:
                await self.run_trading_cycle()
                self.logger.info("⏳ Waiting 5 minutes until next cycle...")
                await asyncio.sleep(300)  # 5 minutes

        except KeyboardInterrupt:
            self.logger.info("\n⚠️  Stopping Alpha Arena (Ctrl+C detected)")
            self.is_running = False
        except Exception as e:
            self.logger.error(f"Fatal error in competition: {e}", exc_info=True)
            self.is_running = False
        finally:
            # Stop risk monitor
            if self.risk_monitor_task:
                self.risk_monitor.stop()
                try:
                    await asyncio.wait_for(self.risk_monitor_task, timeout=5.0)
                except asyncio.TimeoutError:
                    self.logger.warning("Risk monitor did not stop cleanly")
                    self.risk_monitor_task.cancel()

    async def run_trading_cycle(self):
        """Execute one 5-minute trading cycle"""
        self.cycle_count += 1
        cycle_start = datetime.now()

        self.logger.info("\n" + "━"*70)
        self.logger.info(f"🔄 TRADING CYCLE #{self.cycle_count}")
        self.logger.info(f"   Time: {cycle_start.strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info("━"*70)

        try:
            # Step 1: Fetch market data
            self.logger.info("📊 Fetching market data...")
            market_data = await self.market_feed.get_latest_data()

            # Log current prices
            self.logger.info("   Current Prices:")
            for symbol, price in market_data.prices.items():
                change = market_data.price_change_24h.get(symbol, 0)
                self.logger.info(f"   {symbol:12} ${price:>10,.2f}  ({change:>+6.2f}%)")

            # Save market data
            for symbol, price in market_data.prices.items():
                self.db.save_market_data(
                    symbol, price,
                    market_data.volume_24h.get(symbol, 0),
                    market_data.price_change_24h.get(symbol, 0),
                    market_data.indicators.get(symbol, {})
                )

            # Step 2: Update agent portfolios with current prices
            self.logger.info("\n💼 Updating portfolios...")
            for agent in self.agents:
                agent.update_portfolio(market_data.prices)
                self.logger.info(
                    f"   {agent.name:20} "
                    f"Value: ${agent.portfolio.total_value:>10,.2f}  "
                    f"Return: {agent.portfolio.get_total_return_pct(agent.initial_balance):>+7.2f}%"
                )

            # Step 3: Load trade history for each agent and get decisions (parallel)
            self.logger.info("\n🤖 Consulting AI agents...")

            # Update each agent's trade history before making decisions
            for agent in self.agents:
                agent.trade_history = self.db.get_agent_trades(agent.agent_id, limit=10)

            # Get decisions from all AI agents in parallel
            decision_tasks = [agent.make_decision(market_data) for agent in self.agents]
            all_decisions = await asyncio.gather(*decision_tasks, return_exceptions=True)

            # Save portfolio reviews after getting decisions
            for agent in self.agents:
                if agent.last_portfolio_review:
                    self.db.save_portfolio_review(
                        agent_id=agent.agent_id,
                        review_text=agent.last_portfolio_review,
                        cycle_number=self.cycle_count,
                        portfolio_value=agent.portfolio.total_value
                    )

                # Filtered decisions tracking removed - AI agents make all decisions without interruption

            # Step 4: Execute trades for each agent
            self.logger.info("\n💰 Executing trades...")
            trades_executed = 0

            # Cash reserve requirement
            REQUIRED_CASH_BUFFER = 0.20  # Keep 20% cash reserve

            for agent, decisions in zip(self.agents, all_decisions):
                if isinstance(decisions, Exception):
                    self.logger.error(f"   {agent.name}: Error - {decisions}")
                    continue

                if not decisions:
                    self.logger.info(f"   {agent.name}: HOLD (no trades)")
                    continue

                # Check if trading is suspended (circuit breaker)
                if agent.portfolio.trading_suspended:
                    self.logger.warning(f"   {agent.name}: Trading SUSPENDED (circuit breaker active)")
                    continue

                # Calculate available cash for trading (excluding 20% buffer)
                available_for_trading = agent.portfolio.cash_balance * (1 - REQUIRED_CASH_BUFFER)

                # Execute each decision
                for decision in decisions:
                    # Save decision to database
                    decision_id = self.db.save_decision(decision)

                    # Execute the trade
                    success = False
                    price = market_data.prices[decision.symbol]
                    volatility_24h = abs(market_data.price_change_24h.get(decision.symbol, 0))

                    if decision.action == TradeAction.LONG:
                        # Check cash buffer for LONG positions
                        if decision.amount > available_for_trading:
                            self.logger.warning(
                                f"   {agent.name}: Skipping LONG {decision.symbol} - "
                                f"Amount ${decision.amount:,.2f} exceeds available trading cash "
                                f"${available_for_trading:,.2f} (keeping 20% buffer)"
                            )
                            continue

                        success = agent.execute_long(decision.symbol, decision.amount, price, decision.leverage, volatility_24h)

                        if success:
                            amount_crypto = decision.amount / price
                            # Calculate transaction fee (0.1%)
                            fee = decision.amount * 0.001
                            trade = Trade(
                                agent_id=agent.agent_id,
                                symbol=decision.symbol,
                                action='LONG',
                                amount=amount_crypto,
                                price=price,
                                value=decision.amount,
                                timestamp=datetime.now(),
                                reasoning=decision.reasoning,
                                fee=fee
                            )
                            self.db.save_trade(trade, decision_id)
                            self.db.mark_decision_executed(decision_id)
                            trades_executed += 1

                            self.logger.info(
                                f"   {agent.name}: LONG 📈 {amount_crypto:.6f} {decision.symbol} "
                                f"@ ${price:,.2f} (${decision.amount:,.2f})"
                            )
                            self.logger.info(f"      Reason: {decision.reasoning[:80]}...")

                    elif decision.action == TradeAction.SHORT:
                        # Check cash buffer for SHORT positions
                        if decision.amount > available_for_trading:
                            self.logger.warning(
                                f"   {agent.name}: Skipping SHORT {decision.symbol} - "
                                f"Amount ${decision.amount:,.2f} exceeds available trading cash "
                                f"${available_for_trading:,.2f} (keeping 20% buffer)"
                            )
                            continue

                        success = agent.execute_short(decision.symbol, decision.amount, price, decision.leverage, volatility_24h)

                        if success:
                            amount_crypto = decision.amount / price
                            # Calculate transaction fee (0.1%)
                            fee = decision.amount * 0.001
                            trade = Trade(
                                agent_id=agent.agent_id,
                                symbol=decision.symbol,
                                action='SHORT',
                                amount=amount_crypto,
                                price=price,
                                value=decision.amount,
                                timestamp=datetime.now(),
                                reasoning=decision.reasoning,
                                fee=fee
                            )
                            self.db.save_trade(trade, decision_id)
                            self.db.mark_decision_executed(decision_id)
                            trades_executed += 1

                            self.logger.info(
                                f"   {agent.name}: SHORT 📉 {amount_crypto:.6f} {decision.symbol} "
                                f"@ ${price:,.2f} (${decision.amount:,.2f})"
                            )
                            self.logger.info(f"      Reason: {decision.reasoning[:80]}...")

                    elif decision.action == TradeAction.CLOSE:
                        # Get position before closing to log details
                        position = agent.portfolio.positions.get(decision.symbol)
                        if position:
                            # Store position info before closing
                            direction = position.direction.value
                            position_amount = position.amount

                            # Execute close and get P&L info
                            close_info = agent.execute_close(decision.symbol, price)

                            if close_info and close_info.get('success'):
                                direction_emoji = "📈" if direction == "LONG" else "📉"
                                realized_pnl = close_info.get('realized_pnl', 0.0)
                                entry_price = close_info.get('entry_price', 0.0)
                                leverage = close_info.get('leverage', 1.0)

                                # Calculate transaction fee (0.1%)
                                close_value = position_amount * price
                                fee = close_value * 0.001

                                trade = Trade(
                                    agent_id=agent.agent_id,
                                    symbol=decision.symbol,
                                    action=f'CLOSE_{direction}',
                                    amount=position_amount,
                                    price=price,
                                    value=close_value,
                                    timestamp=datetime.now(),
                                    reasoning=decision.reasoning,
                                    realized_pnl=realized_pnl,
                                    entry_price=entry_price,
                                    leverage=leverage,
                                    fee=fee
                                )
                                self.db.save_trade(trade, decision_id)
                                self.db.mark_decision_executed(decision_id)
                                trades_executed += 1

                                pnl_sign = "+" if realized_pnl >= 0 else ""
                                self.logger.info(
                                    f"   {agent.name}: CLOSE {direction_emoji} {position_amount:.6f} {decision.symbol} "
                                    f"@ ${price:,.2f} (P&L: {pnl_sign}${realized_pnl:,.2f})"
                                )
                                self.logger.info(f"      Reason: {decision.reasoning[:80]}...")

            self.logger.info(f"\n   Total trades executed: {trades_executed}")

            # Step 5: Calculate performance metrics
            self.logger.info("\n📈 Calculating performance...")
            for agent in self.agents:
                perf = self.performance.calculate_performance(agent, self.db)
                self.db.save_performance(perf)

            # Step 6: Update leaderboard
            self.logger.info("\n🏆 Updating leaderboard...")
            rankings = self.leaderboard.calculate_rankings(self.agents)
            self.db.save_leaderboard(rankings)

            # Display leaderboard
            self.logger.info("\n   Rankings:")
            for i, ranking in enumerate(rankings, 1):
                self.logger.info(
                    f"   #{i}  {ranking['name']:20}  "
                    f"${ranking['total_value']:>10,.2f}  "
                    f"({ranking['return_pct']:>+7.2f}%)"
                )

            # Step 7: Broadcast updates to dashboard (if connected)
            if self.broadcast_callback:
                await self.broadcast_update(rankings, market_data)

            # Step 8: Save portfolio snapshots to database
            self.logger.info("\n💾 Saving portfolio states...")
            self._save_portfolio_states()

            # Cycle summary
            cycle_duration = (datetime.now() - cycle_start).total_seconds()
            self.logger.info(f"\n✅ Cycle #{self.cycle_count} completed in {cycle_duration:.2f}s")
            self.logger.info(f"   Leader: {rankings[0]['name']} ({rankings[0]['return_pct']:+.2f}%)")

        except Exception as e:
            self.logger.error(f"Error in trading cycle: {e}", exc_info=True)

    def _save_portfolio_states(self):
        """Save current portfolio states for all agents"""
        for agent in self.agents:
            # Convert positions to serializable format
            positions_dict = {}
            for symbol, position in agent.portfolio.positions.items():
                positions_dict[symbol] = {
                    'direction': position.direction.value,
                    'amount': position.amount,
                    'entry_price': position.entry_price,
                    'entry_time': position.entry_time.isoformat(),
                    'current_price': position.current_price,
                    'unrealized_pnl': position.unrealized_pnl,
                    'unrealized_pnl_pct': position.unrealized_pnl_pct,
                    'leverage': position.leverage,
                    'stop_loss_pct': position.stop_loss_pct,
                    'cycles_in_loss': position.cycles_in_loss,
                    'max_cycles_in_loss': position.max_cycles_in_loss
                }

            self.db.save_portfolio_snapshot(
                agent_id=agent.agent_id,
                cash=agent.portfolio.cash_balance,
                total_value=agent.portfolio.total_value,
                unrealized_pnl=agent.portfolio.unrealized_pnl,
                realized_pnl=agent.portfolio.realized_pnl,
                positions=positions_dict
            )

    def _load_portfolio_state(self, agent):
        """Load saved portfolio state for an agent"""
        saved_portfolio = self.db.load_latest_portfolio(agent.agent_id)

        if saved_portfolio:
            self.logger.info(f"   📂 Loading saved portfolio for {agent.name}")
            self.logger.info(f"      Last saved: {saved_portfolio['timestamp']}")

            # Restore cash and P&L
            agent.portfolio.cash_balance = saved_portfolio['cash_balance']
            agent.portfolio.total_value = saved_portfolio['total_value']
            agent.portfolio.unrealized_pnl = saved_portfolio['unrealized_pnl']
            agent.portfolio.realized_pnl = saved_portfolio['realized_pnl']

            # Restore positions
            from src.alpha_arena.core.models import Position, PositionDirection
            agent.portfolio.positions = {}

            for symbol, pos_data in saved_portfolio['positions'].items():
                agent.portfolio.positions[symbol] = Position(
                    symbol=symbol,
                    direction=PositionDirection[pos_data['direction']],
                    amount=pos_data['amount'],
                    entry_price=pos_data['entry_price'],
                    entry_time=datetime.fromisoformat(pos_data['entry_time']),
                    current_price=pos_data['current_price'],
                    unrealized_pnl=pos_data['unrealized_pnl'],
                    unrealized_pnl_pct=pos_data['unrealized_pnl_pct'],
                    leverage=pos_data.get('leverage', 1.0),  # Default to 1.0 for old positions
                    stop_loss_pct=pos_data.get('stop_loss_pct', 10.0),
                    cycles_in_loss=pos_data.get('cycles_in_loss', 0),
                    max_cycles_in_loss=pos_data.get('max_cycles_in_loss', 6)
                )

            self.logger.info(
                f"      Restored: ${agent.portfolio.cash_balance:,.2f} cash, "
                f"{len(agent.portfolio.positions)} positions, "
                f"Total: ${agent.portfolio.total_value:,.2f}"
            )
        else:
            self.logger.info(f"   📝 No saved portfolio found for {agent.name} - starting fresh")

    async def broadcast_update(self, rankings: List[Dict], market_data):
        """Broadcast updates to connected dashboard clients"""
        if not self.broadcast_callback:
            return

        # Get detailed portfolios for each agent
        agent_portfolios = []
        for agent in self.agents:
            portfolio_data = {
                'agent_id': agent.agent_id,
                'name': agent.name,
                'cash_balance': agent.portfolio.cash_balance,
                'total_value': agent.portfolio.total_value,
                'unrealized_pnl': agent.portfolio.unrealized_pnl,
                'realized_pnl': agent.portfolio.realized_pnl,
                'return_pct': agent.portfolio.get_total_return_pct(agent.initial_balance),
                'positions': [
                    {
                        'symbol': symbol,
                        'direction': pos.direction.value,
                        'amount': pos.amount,
                        'entry_price': pos.entry_price,
                        'current_price': pos.current_price,
                        'unrealized_pnl': pos.unrealized_pnl,
                        'unrealized_pnl_pct': pos.unrealized_pnl_pct
                    }
                    for symbol, pos in agent.portfolio.positions.items()
                ]
            }
            agent_portfolios.append(portfolio_data)

        update_data = {
            'type': 'cycle_complete',
            'timestamp': datetime.now().isoformat(),
            'cycle': self.cycle_count,
            'leaderboard': rankings,
            'agent_portfolios': agent_portfolios,
            'market_prices': market_data.prices,
            'recent_trades': self.db.get_all_recent_trades(limit=20)
        }

        await self.broadcast_callback(update_data)

    def stop(self):
        """Stop the competition"""
        self.is_running = False
        self.logger.info("🛑 Competition stopped")

    def get_status(self) -> Dict:
        """Get current competition status"""
        return {
            'is_running': self.is_running,
            'cycle_count': self.cycle_count,
            'num_agents': len(self.agents),
            'agents': [agent.get_performance_summary() for agent in self.agents]
        }
