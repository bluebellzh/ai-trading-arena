import json
import os
from datetime import datetime
from typing import Dict, List, Optional
import pandas as pd


class TradingJournal:
    """Record and track all trading activities"""
    
    def __init__(self, journal_file="data/trading_journal.json"):
        self.journal_file = journal_file
        self.ensure_file_exists()
    
    def ensure_file_exists(self):
        """Create journal file if it doesn't exist"""
        os.makedirs(os.path.dirname(self.journal_file), exist_ok=True)
        if not os.path.exists(self.journal_file):
            with open(self.journal_file, 'w') as f:
                json.dump({
                    'start_date': datetime.now().isoformat(),
                    'initial_balance': 10000,
                    'strategy': 'QQE_MOMENTUM',
                    'trades': [],
                    'daily_snapshots': []
                }, f, indent=2)
    
    def record_trade_entry(self, trade_data: Dict):
        """Record a new trade entry"""
        with open(self.journal_file, 'r') as f:
            journal = json.load(f)
        
        trade = {
            'id': len(journal['trades']) + 1,
            'entry_time': datetime.now().isoformat(),
            'symbol': trade_data['symbol'],
            'strategy': trade_data.get('strategy', 'QQE_MOMENTUM'),
            'signal_score': trade_data['signal_score'],
            'entry_price': trade_data['entry_price'],
            'position_size': trade_data['position_size'],
            'stop_loss': trade_data['stop_loss'],
            'take_profit': trade_data['take_profit'],
            'qqe_value': trade_data.get('qqe_value'),
            'rsi_value': trade_data.get('rsi_value'),
            'volume_ratio': trade_data.get('volume_ratio'),
            'status': 'OPEN',
            'exit_time': None,
            'exit_price': None,
            'exit_reason': None,
            'pnl': None,
            'pnl_percent': None,
            'notes': trade_data.get('notes', '')
        }
        
        journal['trades'].append(trade)
        
        with open(self.journal_file, 'w') as f:
            json.dump(journal, f, indent=2)
        
        return trade['id']
    
    def record_trade_exit(self, trade_id: int, exit_data: Dict):
        """Record trade exit"""
        with open(self.journal_file, 'r') as f:
            journal = json.load(f)
        
        for trade in journal['trades']:
            if trade['id'] == trade_id:
                trade['exit_time'] = datetime.now().isoformat()
                trade['exit_price'] = exit_data['exit_price']
                trade['exit_reason'] = exit_data['exit_reason']
                trade['pnl'] = exit_data['pnl']
                trade['pnl_percent'] = exit_data['pnl_percent']
                trade['status'] = 'CLOSED'
                trade['notes'] += f" | Exit: {exit_data.get('notes', '')}"
                break
        
        with open(self.journal_file, 'w') as f:
            json.dump(journal, f, indent=2)
    
    def record_daily_snapshot(self, snapshot_data: Dict):
        """Record daily portfolio snapshot"""
        with open(self.journal_file, 'r') as f:
            journal = json.load(f)
        
        snapshot = {
            'date': datetime.now().isoformat(),
            'total_value': snapshot_data['total_value'],
            'cash_balance': snapshot_data['cash_balance'],
            'positions_value': snapshot_data['positions_value'],
            'total_return': snapshot_data['total_return'],
            'open_positions': snapshot_data['open_positions'],
            'day_trades': snapshot_data.get('day_trades', 0),
            'day_pnl': snapshot_data.get('day_pnl', 0)
        }
        
        journal['daily_snapshots'].append(snapshot)
        
        with open(self.journal_file, 'w') as f:
            json.dump(journal, f, indent=2)
    
    def get_summary(self) -> Dict:
        """Get trading summary"""
        with open(self.journal_file, 'r') as f:
            journal = json.load(f)
        
        trades = journal['trades']
        closed_trades = [t for t in trades if t['status'] == 'CLOSED']
        
        if not closed_trades:
            return {
                'total_trades': 0,
                'open_trades': len([t for t in trades if t['status'] == 'OPEN']),
                'win_rate': 0,
                'total_pnl': 0,
                'best_trade': None,
                'worst_trade': None
            }
        
        winning_trades = [t for t in closed_trades if t['pnl'] > 0]
        
        return {
            'total_trades': len(closed_trades),
            'open_trades': len([t for t in trades if t['status'] == 'OPEN']),
            'win_rate': len(winning_trades) / len(closed_trades) * 100,
            'total_pnl': sum(t['pnl'] for t in closed_trades),
            'average_pnl': sum(t['pnl'] for t in closed_trades) / len(closed_trades),
            'best_trade': max(closed_trades, key=lambda x: x['pnl']),
            'worst_trade': min(closed_trades, key=lambda x: x['pnl'])
        }
    
    def generate_report(self) -> str:
        """Generate detailed trading report"""
        with open(self.journal_file, 'r') as f:
            journal = json.load(f)
        
        summary = self.get_summary()
        
        report = f"""
=== QQE MOMENTUM TRADING REPORT ===
Start Date: {journal['start_date']}
Strategy: {journal['strategy']}
Initial Balance: ${journal['initial_balance']:,.2f}

=== PERFORMANCE SUMMARY ===
Total Trades: {summary['total_trades']}
Open Positions: {summary['open_trades']}
Win Rate: {summary['win_rate']:.1f}%
Total P&L: ${summary['total_pnl']:.2f}

"""
        
        if summary['best_trade']:
            report += f"""=== BEST TRADE ===
Symbol: {summary['best_trade']['symbol']}
Entry: ${summary['best_trade']['entry_price']:.2f}
Exit: ${summary['best_trade']['exit_price']:.2f}
P&L: ${summary['best_trade']['pnl']:.2f} ({summary['best_trade']['pnl_percent']:.1f}%)
QQE at Entry: {summary['best_trade']['qqe_value']:.1f}

"""
        
        # Recent trades
        recent_trades = sorted(journal['trades'], key=lambda x: x['entry_time'], reverse=True)[:10]
        if recent_trades:
            report += "=== RECENT TRADES ===\n"
            for trade in recent_trades:
                status = "OPEN" if trade['status'] == 'OPEN' else f"{trade['pnl_percent']:.1f}%"
                report += f"{trade['symbol']}: {trade['entry_time'][:10]} - {status}\n"
        
        return report


class TradeRecorder:
    """Integration with trading bot to record trades automatically"""
    
    def __init__(self):
        self.journal = TradingJournal()
        self.trade_mapping = {}  # Map internal trade IDs to journal IDs
    
    def record_signal(self, signal: Dict, trade_id: int) -> int:
        """Record when a signal triggers a trade"""
        journal_id = self.journal.record_trade_entry({
            'symbol': signal['symbol'],
            'signal_score': signal['score'],
            'entry_price': signal['price'],
            'position_size': 1000,  # Default $1000 per position
            'stop_loss': signal['price'] * 0.988,  # 1.2% stop
            'take_profit': signal['price'] * 1.025,  # 2.5% target
            'qqe_value': signal.get('qqe_value'),
            'rsi_value': signal.get('rsi'),
            'volume_ratio': signal.get('volume_ratio'),
            'notes': f"QQE Signal - Score: {signal['score']:.2f}"
        })
        
        self.trade_mapping[trade_id] = journal_id
        return journal_id
    
    def record_exit(self, trade_id: int, exit_data: Dict):
        """Record when a trade is closed"""
        if trade_id in self.trade_mapping:
            journal_id = self.trade_mapping[trade_id]
            self.journal.record_trade_exit(journal_id, exit_data)
    
    def daily_update(self, portfolio_summary: Dict):
        """Record daily portfolio snapshot"""
        self.journal.record_daily_snapshot(portfolio_summary)