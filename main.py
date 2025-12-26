#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.data_collection.collector import DataCollector
from src.database.schema import Database
from src.trading_bot import TradingBot
from src.strategies.momentum_strategy import MomentumStrategy
from src.strategies.paper_trader import PaperTrader
from src.strategies.performance_tracker import PerformanceTracker
from src.strategies.backtester import Backtester
from src.strategies.multi_strategy_backtester import MultiStrategyBacktester
from src.data_collection.historical_downloader import HistoricalDataDownloader
import config


def collect_data(args):
    symbols = args.symbols.split(',') if args.symbols else None
    exchanges = args.exchanges.split(',') if args.exchanges else ['binance']
    
    collector = DataCollector(exchanges=exchanges, symbols=symbols)
    
    if args.continuous:
        collector.run_continuous(interval_minutes=args.interval)
    else:
        collector.run_once()


def show_stats(args):
    db = Database()
    with db.get_connection() as conn:
        cursor = conn.cursor()
        
        # Get total records
        cursor.execute("SELECT COUNT(*) FROM market_data")
        total_records = cursor.fetchone()[0]
        
        # Get unique symbols
        cursor.execute("SELECT COUNT(DISTINCT symbol) FROM market_data")
        unique_symbols = cursor.fetchone()[0]
        
        # Get date range
        cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM market_data")
        min_ts, max_ts = cursor.fetchone()
        
        print(f"\nDatabase Statistics:")
        print(f"Total records: {total_records}")
        print(f"Unique symbols: {unique_symbols}")
        
        if min_ts and max_ts:
            from datetime import datetime
            start_date = datetime.fromtimestamp(min_ts)
            end_date = datetime.fromtimestamp(max_ts)
            print(f"Date range: {start_date} to {end_date}")
        
        # Show recent data
        print("\nRecent data (last 10 records):")
        cursor.execute("""
            SELECT timestamp, exchange, symbol, close, volume 
            FROM market_data 
            ORDER BY timestamp DESC 
            LIMIT 10
        """)
        
        for row in cursor.fetchall():
            ts, exchange, symbol, close, volume = row
            dt = datetime.fromtimestamp(ts)
            print(f"{dt} | {exchange:8} | {symbol:10} | ${close:10.2f} | Vol: {volume:15.2f}")


def run_trading_bot(args):
    bot = TradingBot()
    
    if args.continuous:
        bot.run_continuous(interval_minutes=args.interval)
    else:
        bot.run_once()


def show_signals(args):
    # Try QQE strategy first, fallback to original
    try:
        from src.strategies.qe_momentum_strategy import QQEMomentumStrategy
        strategy = QQEMomentumStrategy()
        strategy_name = "QQE Momentum"
    except:
        strategy = MomentumStrategy()
        strategy_name = "Original Momentum"
    
    signals = strategy.scan_for_signals()
    
    if not signals:
        print("No momentum signals found at this time.")
        return
    
    print(f"\nFound {len(signals)} {strategy_name} Signals:")
    print("-" * 80)
    
    for signal in signals:
        print(f"\nSymbol: {signal['symbol']}")
        print(f"Score: {signal['score']:.2f}")
        print(f"Price: ${signal['price']:.2f}")
        print(f"Volume Ratio: {signal['volume_ratio']:.1f}x")
        
        # QQE-specific info
        if 'qqe_value' in signal:
            print(f"QQE Value: {signal['qqe_value']:.1f}")
            print(f"RSI: {signal['rsi']:.1f}" if signal['rsi'] else "RSI: N/A")
        else:
            # Original momentum strategy info
            print(f"RSI: {signal['rsi']:.1f}" if signal['rsi'] else "RSI: N/A")
            print(f"Breakout: {'Yes' if signal.get('breakout') else 'No'}")
        
        print(f"Momentum: {signal['momentum']:.1f}%" if signal['momentum'] else "Momentum: N/A")
        
        # Show social sentiment if available
        social = signal.get('social_sentiment', {})
        if social and social.get('sources_used'):
            print(f"\nSocial Sentiment Score: {social.get('social_score', 0.5):.2f}")
            print(f"Sources: {', '.join(social['sources_used'])}")
            
            if social.get('twitter'):
                print(f"  Twitter: {social['twitter']['sentiment_score']:.2f} ({social['twitter']['tweet_count']} tweets)")
            if social.get('reddit'):
                print(f"  Reddit: {social['reddit']['sentiment_score']:.2f} ({social['reddit']['post_count']} posts)")
            if social.get('cryptopanic'):
                print(f"  News: {social['cryptopanic']['sentiment_score']:.2f} ({social['cryptopanic']['news_count']} articles)")


def show_portfolio(args):
    trader = PaperTrader()
    summary = trader.get_portfolio_summary()
    
    print("\n=== PORTFOLIO SUMMARY ===")
    print(f"Total Value: ${summary['total_value']:.2f}")
    print(f"Cash Balance: ${summary['cash_balance']:.2f}")
    print(f"Positions Value: ${summary['positions_value']:.2f}")
    print(f"Total Return: {summary['total_return']:.2f}%")
    print(f"Unrealized P&L: ${summary['unrealized_pnl']:.2f}")
    print(f"Open Positions: {summary['open_positions']}/{summary['max_positions']}")
    
    if summary['positions']:
        print("\n=== OPEN POSITIONS ===")
        for pos in summary['positions']:
            print(f"\n{pos['symbol']}:")
            print(f"  Entry: ${pos['entry_price']:.2f}")
            print(f"  Current: ${pos['current_price']:.2f}")
            print(f"  P&L: ${pos['unrealized_pnl']:.2f} ({pos['unrealized_pnl_percent']:.1f}%)")
            print(f"  Value: ${pos['value']:.2f}")


def show_performance(args):
    tracker = PerformanceTracker()
    summary = tracker.get_performance_summary(days=args.days)
    
    print(f"\n=== PERFORMANCE SUMMARY (Last {args.days} days) ===")
    
    # All-time stats
    all_time = summary['all_time']
    print(f"\nAll-Time Statistics:")
    print(f"  Total Trades: {all_time['total_trades']}")
    print(f"  Win Rate: {all_time['win_rate']:.1f}%")
    print(f"  Total P&L: ${all_time['total_pnl']:.2f}")
    print(f"  Average Return: {all_time['average_return']:.2f}%")
    
    # Daily breakdown
    if summary['daily_metrics']:
        print(f"\nDaily Performance:")
        print("-" * 80)
        print(f"{'Date':12} {'Trades':8} {'Win%':8} {'P&L':12} {'Avg Win':12} {'Avg Loss':12}")
        print("-" * 80)
        
        for day in summary['daily_metrics']:
            print(f"{day['date']:12} {day['total_trades']:8} "
                  f"{day['win_rate']:7.1f}% ${day['total_pnl']:11.2f} "
                  f"${day['average_win']:11.2f} ${day['average_loss']:11.2f}")
    
    # Recent trades
    if args.trades:
        trades = tracker.get_trade_history(limit=args.trades)
        if trades:
            print(f"\n=== RECENT TRADES (Last {args.trades}) ===")
            for trade in trades:
                status_symbol = "✓" if trade['pnl_amount'] and trade['pnl_amount'] > 0 else "✗" if trade['status'] == 'closed' else "○"
                print(f"\n{status_symbol} {trade['symbol']} - {trade['status'].upper()}")
                print(f"  Entry: ${trade['entry_price']:.2f} @ {trade['entry_time']}")
                if trade['exit_time']:
                    print(f"  Exit: ${trade['exit_price']:.2f} @ {trade['exit_time']}")
                    print(f"  P&L: ${trade['pnl_amount']:.2f} ({trade['pnl_percent']:.1f}%)")


def download_historical_data(args):
    downloader = HistoricalDataDownloader()
    symbols = args.symbols.split(',') if args.symbols else None
    
    print(f"\nDownloading {args.days} days of historical data...")
    stats = downloader.download_for_backtest(symbols=symbols, days=args.days)
    
    print("\n=== Download Complete ===")
    print(f"5-minute data: {stats['5m_stats']['total_candles']} candles")
    print(f"Symbols processed: {stats['5m_stats']['symbols_processed']}")
    
    # Show available data
    if symbols:
        print("\nAvailable data ranges:")
        for symbol in symbols:
            date_range = downloader.get_available_date_range(symbol)
            if date_range:
                print(f"{symbol}: {date_range['start_date']} to {date_range['end_date']} ({date_range['candle_count']} candles)")


def run_backtest(args):
    from datetime import datetime, timedelta
    
    backtester = Backtester(initial_balance=args.start_balance)
    symbols = args.symbols.split(',') if args.symbols else config.DEFAULT_SYMBOLS[:10]
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=args.days)
    
    print(f"\n=== Running Backtest ===")
    print(f"Period: {start_date.date()} to {end_date.date()}")
    print(f"Symbols: {', '.join(symbols)}")
    print(f"Starting Balance: ${args.start_balance:,.2f}")
    print("\nProcessing...")
    
    results = backtester.run_backtest(
        symbols=symbols,
        start_date=start_date,
        end_date=end_date
    )
    
    metrics = results['metrics']
    
    print("\n=== BACKTEST RESULTS ===")
    print(f"\nPerformance Summary:")
    print(f"Total Trades: {metrics['total_trades']}")
    print(f"Win Rate: {metrics['win_rate']:.1f}%")
    print(f"Total P&L: ${metrics['total_pnl']:,.2f}")
    print(f"Total Return: {metrics['total_return']:.1f}%")
    print(f"Final Equity: ${metrics['final_equity']:,.2f}")
    
    print(f"\nRisk Metrics:")
    print(f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
    print(f"Max Drawdown: {metrics['max_drawdown']:.1f}%")
    print(f"Profit Factor: {metrics['profit_factor']:.2f}")
    
    print(f"\nTrade Statistics:")
    print(f"Winning Trades: {metrics['winning_trades']}")
    print(f"Losing Trades: {metrics['losing_trades']}")
    print(f"Average Win: ${metrics['average_win']:.2f}")
    print(f"Average Loss: ${metrics['average_loss']:.2f}")
    
    # Show top trades
    trades = results['trades']
    if trades:
        print(f"\nTop 5 Trades by P&L:")
        sorted_trades = sorted(trades, key=lambda x: x['pnl'], reverse=True)
        for i, trade in enumerate(sorted_trades[:5]):
            entry_date = datetime.fromtimestamp(trade['entry_time']).strftime('%Y-%m-%d %H:%M')
            print(f"{i+1}. {trade['symbol']}: ${trade['pnl']:.2f} ({trade['pnl_percent']:.1f}%) - Entry: {entry_date}")
        
        print(f"\nWorst 5 Trades by P&L:")
        for i, trade in enumerate(sorted_trades[-5:]):
            entry_date = datetime.fromtimestamp(trade['entry_time']).strftime('%Y-%m-%d %H:%M')
            print(f"{i+1}. {trade['symbol']}: ${trade['pnl']:.2f} ({trade['pnl_percent']:.1f}%) - Entry: {entry_date}")


def test_strategies(args):
    from datetime import datetime, timedelta
    from src.strategies.simple_strategies import (
        SimpleMACD, SimpleRSI, SimpleBollinger, 
        SimpleMA, SimpleMomentum, SimpleVolumeBreakout
    )
    
    symbols = args.symbols.split(',') if args.symbols else ['BTC/USDT', 'ETH/USDT', 'BNB/USDT']
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=args.days)
    
    print(f"\n=== Testing Multiple Trading Strategies ===")
    print(f"Period: {start_date.date()} to {end_date.date()}")
    print(f"Symbols: {', '.join(symbols)}")
    print(f"Starting Balance: $10,000")
    
    # Test different strategies
    strategies = [
        ("MACD(12,26,9)", SimpleMACD(12, 26, 9)),
        ("MACD(5,13,5)", SimpleMACD(5, 13, 5)),  # Faster MACD
        ("RSI(14) OS30", SimpleRSI(14, 30, 70)),
        ("RSI(9) OS25", SimpleRSI(9, 25, 75)),  # More sensitive
        ("Bollinger(20,2)", SimpleBollinger(20, 2)),
        ("Bollinger(10,1.5)", SimpleBollinger(10, 1.5)),  # Tighter bands
        ("MA Cross(10,20)", SimpleMA(10, 20)),
        ("MA Cross(5,20)", SimpleMA(5, 20)),  # Faster crossover
        ("Momentum(10)", SimpleMomentum(10, 0.02)),
        ("Momentum(5)", SimpleMomentum(5, 0.015)),  # Shorter period
    ]
    
    # We'll also test our original momentum strategy
    strategies_to_test = [{'name': 'Original Momentum', 'args': {}}]
    
    # Run tests
    results = backtester.compare_strategies(
        strategies=strategies_to_test,
        symbols=symbols,
        start_date=start_date,
        end_date=end_date
    )
    
    # Sort by total return
    results.sort(key=lambda x: x['metrics']['total_return'], reverse=True)
    
    # Display results
    print("\n=== STRATEGY COMPARISON RESULTS ===")
    print("-" * 100)
    print(f"{'Strategy':20} {'Config':30} {'Trades':8} {'Win%':8} {'Return':10} {'P&L':12} {'PF':8}")
    print("-" * 100)
    
    for result in results:
        if 'error' in result:
            continue
            
        strategy = result['strategy']
        args = result.get('args', {})
        metrics = result['metrics']
        
        # Format args for display
        args_str = ', '.join([f"{k}={v}" for k, v in args.items()])[:28]
        
        print(f"{strategy:20} {args_str:30} {metrics['total_trades']:8} "
              f"{metrics['win_rate']:7.1f}% {metrics['total_return']:9.1f}% "
              f"${metrics['total_pnl']:11.2f} {metrics['profit_factor']:7.2f}")
    
    # Show top 3 strategies in detail
    print("\n=== TOP 3 STRATEGIES DETAILED ===")
    for i, result in enumerate(results[:3]):
        if 'error' in result:
            continue
            
        print(f"\n{i+1}. {result['strategy']} ({result.get('args', {})})")
        metrics = result['metrics']
        
        print(f"   Performance:")
        print(f"   - Total Return: {metrics['total_return']:.1f}%")
        print(f"   - Win Rate: {metrics['win_rate']:.1f}%")
        print(f"   - Profit Factor: {metrics['profit_factor']:.2f}")
        print(f"   - Average Win: ${metrics['average_win']:.2f}")
        print(f"   - Average Loss: ${metrics['average_loss']:.2f}")
        
        if 'exit_reasons' in metrics:
            print(f"   Exit Reasons:")
            for reason, count in metrics['exit_reasons'].items():
                print(f"   - {reason}: {count}")
        
        # Show signal counts
        total_buy_signals = sum(s['buy_count'] for s in result.get('signals', []))
        total_sell_signals = sum(s['sell_count'] for s in result.get('signals', []))
        print(f"   Signals: {total_buy_signals} buy, {total_sell_signals} sell")
    
    # Strategy recommendations
    print("\n=== RECOMMENDATIONS ===")
    
    # Find best win rate
    best_win_rate = max(results, key=lambda x: x['metrics']['win_rate'] if 'error' not in x else 0)
    print(f"Highest Win Rate: {best_win_rate['strategy']} ({best_win_rate['metrics']['win_rate']:.1f}%)")
    
    # Find best profit factor
    best_pf = max(results, key=lambda x: x['metrics']['profit_factor'] if 'error' not in x else 0)
    print(f"Best Risk/Reward: {best_pf['strategy']} (PF: {best_pf['metrics']['profit_factor']:.2f})")
    
    # Find most active
    most_active = max(results, key=lambda x: x['metrics']['total_trades'] if 'error' not in x else 0)
    print(f"Most Active: {most_active['strategy']} ({most_active['metrics']['total_trades']} trades)")


def main():
    parser = argparse.ArgumentParser(description='Crypto Momentum Trading Bot')
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Collect command
    collect_parser = subparsers.add_parser('collect', help='Collect market data')
    collect_parser.add_argument(
        '--symbols', 
        help='Comma-separated list of symbols (e.g., BTC/USDT,ETH/USDT)'
    )
    collect_parser.add_argument(
        '--exchanges', 
        help='Comma-separated list of exchanges (default: binance)'
    )
    collect_parser.add_argument(
        '--continuous', 
        action='store_true',
        help='Run continuously'
    )
    collect_parser.add_argument(
        '--interval', 
        type=int, 
        default=5,
        help='Collection interval in minutes (default: 5)'
    )
    
    # Trade command
    trade_parser = subparsers.add_parser('trade', help='Run paper trading bot')
    trade_parser.add_argument(
        '--continuous', 
        action='store_true',
        help='Run continuously'
    )
    trade_parser.add_argument(
        '--interval', 
        type=int, 
        default=5,
        help='Trading interval in minutes (default: 5)'
    )
    
    # Signals command
    signals_parser = subparsers.add_parser('signals', help='Show current momentum signals')
    
    # Portfolio command
    portfolio_parser = subparsers.add_parser('portfolio', help='Show portfolio summary')
    
    # Performance command
    perf_parser = subparsers.add_parser('performance', help='Show trading performance')
    perf_parser.add_argument(
        '--days',
        type=int,
        default=7,
        help='Number of days to show (default: 7)'
    )
    perf_parser.add_argument(
        '--trades',
        type=int,
        default=10,
        help='Number of recent trades to show (default: 10)'
    )
    
    # Download command
    download_parser = subparsers.add_parser('download', help='Download historical data')
    download_parser.add_argument(
        '--symbols',
        help='Comma-separated list of symbols (default: top 10)'
    )
    download_parser.add_argument(
        '--days',
        type=int,
        default=30,
        help='Number of days to download (default: 30)'
    )
    
    # Backtest command
    backtest_parser = subparsers.add_parser('backtest', help='Run backtest on historical data')
    backtest_parser.add_argument(
        '--symbols',
        help='Comma-separated list of symbols to test'
    )
    backtest_parser.add_argument(
        '--days',
        type=int,
        default=30,
        help='Number of days to backtest (default: 30)'
    )
    backtest_parser.add_argument(
        '--start-balance',
        type=float,
        default=10000,
        help='Starting balance (default: 10000)'
    )
    
    # Test strategies command
    test_strategies_parser = subparsers.add_parser('test-strategies', help='Test multiple technical strategies')
    test_strategies_parser.add_argument(
        '--symbols',
        help='Comma-separated list of symbols to test'
    )
    test_strategies_parser.add_argument(
        '--days',
        type=int,
        default=30,
        help='Number of days to test (default: 30)'
    )
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show database statistics')
    
    args = parser.parse_args()
    
    if args.command == 'collect':
        collect_data(args)
    elif args.command == 'trade':
        run_trading_bot(args)
    elif args.command == 'signals':
        show_signals(args)
    elif args.command == 'portfolio':
        show_portfolio(args)
    elif args.command == 'performance':
        show_performance(args)
    elif args.command == 'download':
        download_historical_data(args)
    elif args.command == 'backtest':
        run_backtest(args)
    elif args.command == 'test-strategies':
        test_strategies(args)
    elif args.command == 'stats':
        show_stats(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()