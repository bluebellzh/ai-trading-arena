#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from datetime import datetime
from src.trading_bot import TradingBot
from src.trading_journal import TradeRecorder
from src.strategies.paper_trader import PaperTrader


def execute_initial_trades():
    """Execute the BTC and ETH trades we identified"""
    print("\n=== Executing Initial QQE Trades ===")
    print(f"Time: {datetime.now()}")
    
    # Initialize components
    bot = TradingBot(use_qqe=True)
    recorder = TradeRecorder()
    
    # Define our initial trades based on analysis
    initial_signals = [
        {
            'symbol': 'BTC/USDT',
            'exchange': 'binance',
            'score': 0.60,
            'price': 117690.92,
            'qqe_value': 56.8,
            'rsi': 56.8,
            'volume_ratio': 3.0,
            'momentum': 0.04
        },
        {
            'symbol': 'ETH/USDT',
            'exchange': 'binance',
            'score': 0.60,
            'price': 2956.32,
            'qqe_value': 55.9,
            'rsi': 59.5,
            'volume_ratio': 2.6,
            'momentum': 0.13
        }
    ]
    
    print("\nExecuting trades...")
    
    for signal in initial_signals:
        # Generate trading signal
        trading_signal = bot.strategy.generate_trading_signal(signal)
        
        # Save signal to database
        signal_id = bot.strategy.save_signal(trading_signal)
        
        # Open paper trade position
        trade_id = bot.trader.open_position(
            signal_id,
            trading_signal['entry_price'],
            trading_signal['symbol']
        )
        
        if trade_id:
            print(f"\n✅ Trade Executed: {trading_signal['symbol']}")
            print(f"   Entry Price: ${trading_signal['entry_price']:,.2f}")
            print(f"   Stop Loss: ${trading_signal['stop_loss']:,.2f} (-1.2%)")
            print(f"   Take Profit: ${trading_signal['take_profit']:,.2f} (+2.5%)")
            print(f"   QQE Value: {signal['qqe_value']:.1f}")
            print(f"   Signal Score: {signal['score']:.2f}")
            
            # Record in journal
            recorder.record_signal(signal, trade_id)
            
            # Track QQE value for exit signals
            bot.open_positions[trading_signal['symbol']] = {
                'qqe_value': signal['qqe_value'],
                'entry_time': datetime.now()
            }
    
    # Show portfolio status
    print("\n=== Portfolio Status After Trades ===")
    summary = bot.trader.get_portfolio_summary()
    
    print(f"Total Value: ${summary['total_value']:,.2f}")
    print(f"Cash Balance: ${summary['cash_balance']:,.2f}")
    print(f"Positions Value: ${summary['positions_value']:,.2f}")
    print(f"Open Positions: {summary['open_positions']}/{summary['max_positions']}")
    
    print("\n📝 Initial trades executed and recorded!")
    print("The automated trading system will now monitor these positions and look for new opportunities.")
    
    return True


if __name__ == '__main__':
    execute_initial_trades()