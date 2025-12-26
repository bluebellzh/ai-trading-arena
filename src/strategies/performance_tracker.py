import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from src.database.schema import Database


class PerformanceTracker:
    def __init__(self):
        self.db = Database()
        self.logger = logging.getLogger(__name__)
    
    def calculate_daily_metrics(self, date: str = None) -> Dict:
        """Calculate performance metrics for a specific date"""
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        start_ts = int(datetime.strptime(date, '%Y-%m-%d').timestamp())
        end_ts = start_ts + 86400  # 24 hours
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all closed trades for the day
            cursor.execute("""
                SELECT pnl_amount, pnl_percent 
                FROM paper_trades
                WHERE status = 'closed' 
                AND exit_time >= ? AND exit_time < ?
            """, (start_ts, end_ts))
            
            trades = cursor.fetchall()
            
            if not trades:
                return self._empty_metrics(date)
            
            # Calculate metrics
            total_trades = len(trades)
            winning_trades = sum(1 for trade in trades if trade[0] > 0)
            losing_trades = sum(1 for trade in trades if trade[0] <= 0)
            
            total_pnl = sum(trade[0] for trade in trades)
            win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
            
            # Average win/loss
            wins = [trade[0] for trade in trades if trade[0] > 0]
            losses = [trade[0] for trade in trades if trade[0] < 0]
            
            avg_win = sum(wins) / len(wins) if wins else 0
            avg_loss = sum(losses) / len(losses) if losses else 0
            
            # Sharpe ratio (simplified daily)
            returns = [trade[1] for trade in trades]
            if len(returns) > 1:
                avg_return = sum(returns) / len(returns)
                std_return = (sum((r - avg_return) ** 2 for r in returns) / len(returns)) ** 0.5
                sharpe_ratio = (avg_return / std_return) if std_return > 0 else 0
            else:
                sharpe_ratio = 0
            
            # Max drawdown for the day
            max_drawdown = self._calculate_max_drawdown_for_day(start_ts, end_ts)
            
            return {
                'date': date,
                'total_trades': total_trades,
                'winning_trades': winning_trades,
                'losing_trades': losing_trades,
                'total_pnl': total_pnl,
                'win_rate': win_rate,
                'average_win': avg_win,
                'average_loss': avg_loss,
                'sharpe_ratio': sharpe_ratio,
                'max_drawdown': max_drawdown
            }
    
    def _empty_metrics(self, date: str) -> Dict:
        return {
            'date': date,
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl': 0.0,
            'win_rate': 0.0,
            'average_win': 0.0,
            'average_loss': 0.0,
            'sharpe_ratio': 0.0,
            'max_drawdown': 0.0
        }
    
    def _calculate_max_drawdown_for_day(self, start_ts: int, end_ts: int) -> float:
        """Calculate maximum drawdown for a specific day"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT exit_time, pnl_amount
                FROM paper_trades
                WHERE status = 'closed'
                AND exit_time >= ? AND exit_time < ?
                ORDER BY exit_time
            """, (start_ts, end_ts))
            
            trades = cursor.fetchall()
            
            if not trades:
                return 0.0
            
            # Calculate cumulative P&L
            cumulative_pnl = []
            running_total = 0
            
            for _, pnl in trades:
                running_total += pnl
                cumulative_pnl.append(running_total)
            
            # Find max drawdown
            max_drawdown = 0
            peak = cumulative_pnl[0] if cumulative_pnl else 0
            
            for value in cumulative_pnl:
                if value > peak:
                    peak = value
                drawdown = peak - value
                if drawdown > max_drawdown:
                    max_drawdown = drawdown
            
            return max_drawdown
    
    def save_daily_metrics(self, metrics: Dict):
        """Save daily metrics to database"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO performance_metrics
                (date, total_trades, winning_trades, losing_trades, total_pnl,
                 win_rate, average_win, average_loss, sharpe_ratio, max_drawdown)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metrics['date'],
                metrics['total_trades'],
                metrics['winning_trades'],
                metrics['losing_trades'],
                metrics['total_pnl'],
                metrics['win_rate'],
                metrics['average_win'],
                metrics['average_loss'],
                metrics['sharpe_ratio'],
                metrics['max_drawdown']
            ))
            
            conn.commit()
    
    def get_performance_summary(self, days: int = 7) -> Dict:
        """Get performance summary for the last N days"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get metrics for date range
            cursor.execute("""
                SELECT * FROM performance_metrics
                WHERE date >= ? AND date <= ?
                ORDER BY date DESC
            """, (
                start_date.strftime('%Y-%m-%d'),
                end_date.strftime('%Y-%m-%d')
            ))
            
            daily_metrics = cursor.fetchall()
            
            # Get all-time statistics
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_trades,
                    SUM(CASE WHEN pnl_amount > 0 THEN 1 ELSE 0 END) as wins,
                    SUM(pnl_amount) as total_pnl,
                    AVG(pnl_percent) as avg_return
                FROM paper_trades
                WHERE status = 'closed'
            """)
            
            all_time = cursor.fetchone()
            
            # Build summary
            summary = {
                'period_days': days,
                'daily_metrics': [
                    {
                        'date': row[1],
                        'total_trades': row[2],
                        'winning_trades': row[3],
                        'losing_trades': row[4],
                        'total_pnl': row[5],
                        'win_rate': row[6],
                        'average_win': row[7],
                        'average_loss': row[8],
                        'sharpe_ratio': row[9],
                        'max_drawdown': row[10]
                    }
                    for row in daily_metrics
                ],
                'all_time': {
                    'total_trades': all_time[0] or 0,
                    'winning_trades': all_time[1] or 0,
                    'total_pnl': all_time[2] or 0,
                    'average_return': all_time[3] or 0,
                    'win_rate': ((all_time[1] or 0) / (all_time[0] or 1)) * 100 if all_time[0] else 0
                }
            }
            
            return summary
    
    def get_trade_history(self, limit: int = 50) -> List[Dict]:
        """Get recent trade history"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    pt.id,
                    s.symbol,
                    pt.entry_time,
                    pt.entry_price,
                    pt.exit_time,
                    pt.exit_price,
                    pt.position_size,
                    pt.pnl_amount,
                    pt.pnl_percent,
                    pt.status
                FROM paper_trades pt
                JOIN signals s ON pt.signal_id = s.id
                ORDER BY pt.entry_time DESC
                LIMIT ?
            """, (limit,))
            
            trades = []
            for row in cursor.fetchall():
                trades.append({
                    'id': row[0],
                    'symbol': row[1],
                    'entry_time': datetime.fromtimestamp(row[2]).isoformat(),
                    'entry_price': row[3],
                    'exit_time': datetime.fromtimestamp(row[4]).isoformat() if row[4] else None,
                    'exit_price': row[5],
                    'position_size': row[6],
                    'pnl_amount': row[7],
                    'pnl_percent': row[8],
                    'status': row[9]
                })
            
            return trades