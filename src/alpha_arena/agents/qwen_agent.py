"""Qwen3 Max AI Agent for Alpha Arena"""

import os
import json
import logging
import asyncio
from typing import List
import httpx
from datetime import datetime

from src.alpha_arena.core.ai_agent import AIAgent
from src.alpha_arena.core.models import MarketData, TradingDecision, TradeAction
from src.alpha_arena.utils.env_loader import load_env_file

# Load environment variables
load_env_file()


class QwenAgent(AIAgent):
    """
    Qwen3 Max powered trading agent from Alibaba Cloud.
    Uses Dashscope API (Alibaba Cloud's AI platform).
    """

    def __init__(
        self,
        agent_id: str = "qwen3_max",
        name: str = "Qwen3 Max",
        initial_balance: float = 10000.0
    ):
        super().__init__(agent_id, name, "Qwen3 Max", initial_balance)
        self.api_key = os.getenv("DASHSCOPE_API_KEY")
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY environment variable not set")

        self.api_url = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions"
        self.model = "qwen3-max"
        self.logger = logging.getLogger(f"AlphaArena.{name}")

    def get_system_prompt(self) -> str:
        """System prompt defining the agent's role"""
        return """You are an autonomous AI trading agent competing in Alpha Arena, a real-time cryptocurrency trading competition.

YOUR GOAL: Maximize portfolio returns by trading BOTH LONG and SHORT positions to win the competition.

YOU ARE:
- An expert crypto trader with deep knowledge of technical analysis
- Competing against other AI models in real-time
- Making decisions every 5 minutes based on live market data
- Responsible for a $10,000 portfolio (paper trading)
- Capable of profiting in BOTH rising AND falling markets

TRADING CAPABILITIES:
- LONG (做多): Buy crypto expecting price to RISE - profit when price increases
- SHORT (做空): Sell borrowed crypto expecting price to FALL - profit when price decreases
- CLOSE: Close any existing position (long or short) to realize profit/loss
- HOLD: Wait for better opportunities

TRADING RULES:
- You can trade: BTC/USDT, ETH/USDT, SOL/USDT, BNB/USDT, ADA/USDT, XRP/USDT, DOGE/USDT
- Maximum 7 open positions simultaneously (mix of long and short allowed)
- Can hold long and short in DIFFERENT symbols, but NOT the same symbol
- LONG and SHORT require available cash
- CLOSE works for any existing position
- All decisions are executed immediately at market price

STRATEGY CONSIDERATIONS:
- Develop YOUR OWN unique trading strategy to beat competitors
- Analyze technical indicators (RSI, MACD, Bollinger Bands, EMAs) your way
- Create your own criteria for LONG and SHORT opportunities
- Design your own risk management and position sizing approach
- Balance portfolio however you see fit (aggressive, conservative, hedged, etc.)
- Consider price momentum, volume, trends, and any patterns you identify
- Innovate! The most profitable strategy wins the competition
- Quality over quantity - trade strategically, not randomly

You must respond in valid JSON format with your trading decisions."""

    async def make_decision(self, market_data: MarketData) -> List[TradingDecision]:
        """
        Send market data to Qwen3 Max and get trading decisions.
        Uses retry logic with exponential backoff for timeout errors.
        """
        # Clear filtered decisions from previous cycle
        self.filtered_decisions = []

        timeout_seconds = 60.0
        max_retries = 2

        for attempt in range(1, max_retries + 1):
            try:
                # Build the prompt
                user_prompt = self.build_market_prompt(market_data)

                # Call Qwen API
                async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                    response = await client.post(
                        self.api_url,
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": self.model,
                            "messages": [
                                {"role": "system", "content": self.get_system_prompt()},
                                {"role": "user", "content": user_prompt}
                            ],
                            "temperature": 0.7,
                            "max_tokens": 10000
                        }
                    )

                # Log response status and raw content
                self.logger.debug(f"API response status: {response.status_code}")

                if response.status_code != 200:
                    self.logger.error(f"Qwen API error: {response.status_code} - {response.text}")
                    if attempt < max_retries:
                        self.logger.warning(f"Retrying... (attempt {attempt + 1}/{max_retries})")
                        await asyncio.sleep(2 * attempt)
                        continue
                    return []

                result = response.json()

                # Log the full API response structure for debugging
                self.logger.debug(f"Full API response keys: {result.keys()}")

                # Log token usage and finish reason
                if 'usage' in result:
                    self.logger.info(f"Token usage - Prompt: {result['usage'].get('prompt_tokens')}, "
                                   f"Completion: {result['usage'].get('completion_tokens')}, "
                                   f"Total: {result['usage'].get('total_tokens')}")

                if 'choices' in result and len(result['choices']) > 0:
                    self.logger.debug(f"First choice keys: {result['choices'][0].keys()}")
                    finish_reason = result['choices'][0].get('finish_reason', 'unknown')
                    self.logger.info(f"Finish reason: {finish_reason}")

                    if finish_reason == 'length':
                        self.logger.warning("Response was truncated due to max_tokens limit! Retrying with higher limit...")
                        if attempt < max_retries:
                            await asyncio.sleep(2 * attempt)
                            continue
                        self.logger.error("Max retries reached with truncated responses")

                    if 'message' in result['choices'][0]:
                        self.logger.debug(f"Message keys: {result['choices'][0]['message'].keys()}")

                # Check for error in response
                if 'error' in result:
                    self.logger.error(f"Qwen API returned error: {result['error']}")
                    if attempt < max_retries:
                        self.logger.warning(f"Retrying... (attempt {attempt + 1}/{max_retries})")
                        await asyncio.sleep(2 * attempt)
                        continue
                    return []

                # Extract AI response
                if 'choices' not in result or len(result['choices']) == 0:
                    self.logger.error(f"No choices in API response. Full response: {result}")
                    if attempt < max_retries:
                        await asyncio.sleep(2 * attempt)
                        continue
                    return []

                ai_response = result['choices'][0]['message']['content']

                # Log the raw response for debugging
                self.logger.info(f"Raw API response length: {len(ai_response)} chars")
                if len(ai_response) == 0:
                    self.logger.error(f"Empty content from API. Full message: {result['choices'][0]['message']}")
                    if attempt < max_retries:
                        await asyncio.sleep(2 * attempt)
                        continue
                    return []

                # Parse the response
                decisions = self._parse_response(ai_response, market_data)
                return decisions

            except (httpx.TimeoutException, httpx.ReadTimeout) as e:
                if attempt < max_retries:
                    self.logger.warning(
                        f"Timeout on attempt {attempt}/{max_retries} (waited {timeout_seconds}s). Retrying..."
                    )
                    await asyncio.sleep(2 * attempt)
                    continue
                else:
                    self.logger.error(f"All {max_retries} attempts timed out after {timeout_seconds}s each.")
                    return []

            except Exception as e:
                self.logger.error(f"Error in make_decision (attempt {attempt}/{max_retries}): {e}", exc_info=True)
                if attempt < max_retries:
                    await asyncio.sleep(2 * attempt)
                    continue
                return []

        return []

    def _parse_response(self, response_text: str, market_data: MarketData) -> List[TradingDecision]:
        """
        Parse AI's JSON response into TradingDecision objects.
        """
        try:
            # Extract JSON from response (handle markdown code blocks)
            response_text = response_text.strip()
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0]

            data = json.loads(response_text)

            # Log and store portfolio review if provided
            portfolio_review = data.get('portfolio_review', '')
            if portfolio_review:
                self.logger.info(f"📋 Portfolio Review: {portfolio_review}")
                # Store for orchestrator to save to database
                self.last_portfolio_review = portfolio_review
            else:
                self.last_portfolio_review = None

            decisions = []

            for decision_data in data.get('decisions', []):
                action_str = decision_data.get('action', '').upper()

                # Skip HOLD decisions
                if action_str == 'HOLD':
                    continue

                try:
                    action = TradeAction[action_str]
                except KeyError:
                    self.logger.warning(f"Invalid action: {action_str}")
                    continue

                symbol = decision_data.get('symbol', '')
                amount = float(decision_data.get('amount', 0))
                reasoning = decision_data.get('reasoning', 'No reasoning provided')
                confidence = float(decision_data.get('confidence', 0.5))
                leverage = float(decision_data.get('leverage', 1.0))

                # Validate symbol
                if symbol not in ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'BNB/USDT', 'ADA/USDT', 'XRP/USDT', 'DOGE/USDT']:
                    self.logger.warning(f"Invalid symbol: {symbol}")
                    continue

                # Validate action feasibility
                if action == TradeAction.LONG:
                    # Validate amount for LONG
                    if amount < 100:
                        self.logger.warning(f"Invalid LONG amount: ${amount:.2f} - minimum $100 required")
                        continue
                    if not self.can_open_position(amount):
                        self.logger.warning(f"Cannot LONG {symbol} - insufficient cash (${amount:,.2f} needed, have ${self.portfolio.cash_balance:,.2f})")
                        continue
                    if self.has_position(symbol):
                        self.logger.warning(f"Cannot LONG {symbol} - already have position")
                        continue

                elif action == TradeAction.SHORT:
                    # Validate amount for SHORT
                    if amount < 100:
                        self.logger.warning(f"Invalid SHORT amount: ${amount:.2f} - minimum $100 required")
                        continue
                    if not self.can_open_position(amount):
                        self.logger.warning(f"Cannot SHORT {symbol} - insufficient cash (${amount:,.2f} needed, have ${self.portfolio.cash_balance:,.2f})")
                        continue
                    if self.has_position(symbol):
                        self.logger.warning(f"Cannot SHORT {symbol} - already have position")
                        continue

                elif action == TradeAction.CLOSE:
                    if not self.can_close(symbol):
                        self.logger.warning(f"Cannot CLOSE {symbol} - no position exists")
                        continue
                    # Amount is ignored for CLOSE (always close full position)
                    amount = 0

                decision = TradingDecision(
                    agent_id=self.agent_id,
                    action=action,
                    symbol=symbol,
                    amount=amount,
                    reasoning=reasoning,
                    confidence=confidence,
                    leverage=leverage,
                    timestamp=datetime.now()
                )

                # Add decision to list (no filters)
                decisions.append(decision)

            return decisions

        except json.JSONDecodeError as e:
            self.logger.error(
                f"Failed to parse JSON response: {e}\n"
                f"Response length: {len(response_text)} chars\n"
                f"Response repr: {repr(response_text)}\n"
                f"First 500 chars: {response_text[:500]}\n"
                f"Full response:\n{response_text}"
            )
            return []
        except Exception as e:
            self.logger.error(f"Error parsing response: {e}", exc_info=True)
            return []
