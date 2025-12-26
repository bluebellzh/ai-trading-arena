#!/usr/bin/env python3
"""
Chan Theory Trading Strategy Backtest
缠论交易策略回测分析
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

class ChanTheoryBacktest:
    def __init__(self, symbol: str, start_date: str, end_date: str, initial_capital: float = 100000):
        self.symbol = symbol
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = initial_capital
        self.position_size = 0.1  # 10% of capital per trade
        self.stop_loss = 0.02  # 2% stop loss
        self.take_profit = 0.05  # 5% take profit
        
        # Parameters
        self.short_ma = 5
        self.long_ma = 20
        self.macd_fast = 12
        self.macd_slow = 26
        self.macd_signal = 9
        self.fractal_lookback = 5
        
        # Data storage
        self.data = None
        self.signals = None
        self.trades = []
        self.equity_curve = []
        
    def fetch_data(self):
        """Fetch historical data"""
        print(f"Fetching data for {self.symbol} from {self.start_date} to {self.end_date}")
        self.data = yf.download(self.symbol, start=self.start_date, end=self.end_date)
        if self.data.empty:
            raise ValueError("No data fetched. Please check symbol and date range.")
        print(f"Fetched {len(self.data)} data points")
        
    def calculate_indicators(self):
        """Calculate technical indicators"""
        df = self.data.copy()
        
        # Moving Averages
        df['SMA_short'] = df['Close'].rolling(window=self.short_ma).mean()
        df['SMA_long'] = df['Close'].rolling(window=self.long_ma).mean()
        
        # MACD
        exp1 = df['Close'].ewm(span=self.macd_fast, adjust=False).mean()
        exp2 = df['Close'].ewm(span=self.macd_slow, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['MACD_signal'] = df['MACD'].ewm(span=self.macd_signal, adjust=False).mean()
        df['MACD_hist'] = df['MACD'] - df['MACD_signal']
        
        # Fractals
        df['Top_Fractal'] = self._identify_fractals(df, 'High', True)
        df['Bottom_Fractal'] = self._identify_fractals(df, 'Low', False)
        
        # Divergence
        df['Top_Divergence'] = self._detect_divergence(df, True)
        df['Bottom_Divergence'] = self._detect_divergence(df, False)
        
        # Trend
        df['Trend_Up'] = df['SMA_short'] > df['SMA_long']
        df['Trend_Down'] = df['SMA_short'] < df['SMA_long']
        
        self.data = df
        
    def _identify_fractals(self, df: pd.DataFrame, column: str, is_top: bool) -> pd.Series:
        """Identify fractal patterns"""
        fractals = pd.Series(False, index=df.index)
        
        for i in range(2, len(df) - 2):
            if is_top:
                # Top fractal: middle high > surrounding highs
                if (df[column].iloc[i] > df[column].iloc[i-1] and 
                    df[column].iloc[i] > df[column].iloc[i-2] and
                    df[column].iloc[i] > df[column].iloc[i+1] and
                    df[column].iloc[i] > df[column].iloc[i+2]):
                    fractals.iloc[i] = True
            else:
                # Bottom fractal: middle low < surrounding lows
                if (df[column].iloc[i] < df[column].iloc[i-1] and 
                    df[column].iloc[i] < df[column].iloc[i-2] and
                    df[column].iloc[i] < df[column].iloc[i+1] and
                    df[column].iloc[i] < df[column].iloc[i+2]):
                    fractals.iloc[i] = True
                    
        return fractals
        
    def _detect_divergence(self, df: pd.DataFrame, is_top: bool) -> pd.Series:
        """Detect MACD divergence"""
        divergence = pd.Series(False, index=df.index)
        
        if is_top:
            fractal_col = 'Top_Fractal'
            price_col = 'High'
            compare_op = lambda curr, prev: curr > prev  # Price higher
            macd_op = lambda curr, prev: curr < prev  # MACD lower
        else:
            fractal_col = 'Bottom_Fractal'
            price_col = 'Low'
            compare_op = lambda curr, prev: curr < prev  # Price lower
            macd_op = lambda curr, prev: curr > prev  # MACD higher
            
        fractal_indices = df[df[fractal_col]].index
        
        for i in range(1, len(fractal_indices)):
            curr_idx = fractal_indices[i]
            prev_idx = fractal_indices[i-1]
            
            # Check if within lookback period
            days_diff = (curr_idx - prev_idx).days if hasattr(curr_idx - prev_idx, 'days') else 30
            if days_diff <= 30:
                curr_price = df.loc[curr_idx, price_col]
                prev_price = df.loc[prev_idx, price_col]
                curr_macd = df.loc[curr_idx, 'MACD_hist']
                prev_macd = df.loc[prev_idx, 'MACD_hist']
                
                if compare_op(curr_price, prev_price) and macd_op(curr_macd, prev_macd):
                    divergence.loc[curr_idx] = True
                    
        return divergence
        
    def generate_signals(self):
        """Generate trading signals"""
        df = self.data.copy()
        
        # Initialize signal columns with False
        df['Buy_Signal1'] = False
        df['Buy_Signal2'] = False
        df['Buy_Signal3'] = False
        df['Sell_Signal1'] = False
        df['Sell_Signal2'] = False
        df['Sell_Signal3'] = False
        
        # Buy signals with proper boolean handling
        mask1 = (df['Bottom_Fractal'] == True) & (df['Trend_Up'] == True)
        df.loc[mask1, 'Buy_Signal1'] = True
        
        divergence_mask = df['Bottom_Divergence'].shift(2).fillna(False) == True
        df.loc[divergence_mask, 'Buy_Signal2'] = True
        
        ma_cross_mask = (df['SMA_short'] > df['SMA_long']) & (df['SMA_short'].shift(1) <= df['SMA_long'].shift(1))
        df.loc[ma_cross_mask, 'Buy_Signal3'] = True
        
        # Sell signals with proper boolean handling
        mask2 = (df['Top_Fractal'] == True) & (df['Trend_Down'] == True)
        df.loc[mask2, 'Sell_Signal1'] = True
        
        divergence_mask2 = df['Top_Divergence'].shift(2).fillna(False) == True
        df.loc[divergence_mask2, 'Sell_Signal2'] = True
        
        ma_cross_mask2 = (df['SMA_short'] < df['SMA_long']) & (df['SMA_short'].shift(1) >= df['SMA_long'].shift(1))
        df.loc[ma_cross_mask2, 'Sell_Signal3'] = True
        
        # Combined signals
        df['Buy_Signal'] = df[['Buy_Signal1', 'Buy_Signal2', 'Buy_Signal3']].fillna(False).any(axis=1)
        df['Sell_Signal'] = df[['Sell_Signal1', 'Sell_Signal2', 'Sell_Signal3']].fillna(False).any(axis=1)
        
        self.signals = df
        
    def backtest(self):
        """Run backtest simulation"""
        position = 0
        cash = self.initial_capital
        entry_price = 0
        equity = []
        
        for i in range(len(self.signals)):
            current_price = self.signals['Close'].iloc[i]
            
            # Check for buy signal
            if self.signals['Buy_Signal'].iloc[i] == True and position == 0:
                shares = int((cash * self.position_size) / current_price)
                if shares > 0:
                    position = shares
                    entry_price = current_price
                    cash -= shares * current_price
                    
                    self.trades.append({
                        'Date': self.signals.index[i],
                        'Type': 'BUY',
                        'Price': current_price,
                        'Shares': shares,
                        'Cash': cash
                    })
            
            # Check for sell signal or stop loss/take profit
            elif position > 0:
                # Stop loss
                if current_price <= entry_price * (1 - self.stop_loss):
                    cash += position * current_price
                    self.trades.append({
                        'Date': self.signals.index[i],
                        'Type': 'STOP_LOSS',
                        'Price': current_price,
                        'Shares': position,
                        'Cash': cash,
                        'PnL': position * (current_price - entry_price)
                    })
                    position = 0
                    
                # Take profit
                elif current_price >= entry_price * (1 + self.take_profit):
                    cash += position * current_price
                    self.trades.append({
                        'Date': self.signals.index[i],
                        'Type': 'TAKE_PROFIT',
                        'Price': current_price,
                        'Shares': position,
                        'Cash': cash,
                        'PnL': position * (current_price - entry_price)
                    })
                    position = 0
                    
                # Sell signal
                elif self.signals['Sell_Signal'].iloc[i] == True:
                    cash += position * current_price
                    self.trades.append({
                        'Date': self.signals.index[i],
                        'Type': 'SELL_SIGNAL',
                        'Price': current_price,
                        'Shares': position,
                        'Cash': cash,
                        'PnL': position * (current_price - entry_price)
                    })
                    position = 0
            
            # Calculate current equity
            current_equity = cash + position * current_price
            equity.append(current_equity)
            
        self.equity_curve = equity
        
    def calculate_metrics(self) -> Dict:
        """Calculate performance metrics"""
        if not self.trades:
            return {'Error': 'No trades executed'}
            
        trades_df = pd.DataFrame(self.trades)
        
        # Filter completed trades
        completed_trades = trades_df[trades_df['Type'].isin(['STOP_LOSS', 'TAKE_PROFIT', 'SELL_SIGNAL'])]
        
        if completed_trades.empty:
            return {'Error': 'No completed trades'}
            
        # Calculate metrics
        total_trades = len(completed_trades)
        winning_trades = len(completed_trades[completed_trades['PnL'] > 0])
        losing_trades = len(completed_trades[completed_trades['PnL'] < 0])
        
        win_rate = winning_trades / total_trades * 100 if total_trades > 0 else 0
        
        total_pnl = completed_trades['PnL'].sum()
        avg_win = completed_trades[completed_trades['PnL'] > 0]['PnL'].mean() if winning_trades > 0 else 0
        avg_loss = completed_trades[completed_trades['PnL'] < 0]['PnL'].mean() if losing_trades > 0 else 0
        
        # Calculate returns
        final_equity = self.equity_curve[-1] if self.equity_curve else self.initial_capital
        total_return = (final_equity - self.initial_capital) / self.initial_capital * 100
        
        # Calculate max drawdown
        equity_series = pd.Series(self.equity_curve)
        rolling_max = equity_series.expanding().max()
        drawdown = (equity_series - rolling_max) / rolling_max * 100
        max_drawdown = drawdown.min()
        
        # Calculate Sharpe ratio (simplified)
        returns = equity_series.pct_change().dropna()
        sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
        
        return {
            'Total Trades': total_trades,
            'Winning Trades': winning_trades,
            'Losing Trades': losing_trades,
            'Win Rate (%)': round(win_rate, 2),
            'Total P&L': round(total_pnl, 2),
            'Average Win': round(avg_win, 2),
            'Average Loss': round(avg_loss, 2),
            'Total Return (%)': round(total_return, 2),
            'Max Drawdown (%)': round(max_drawdown, 2),
            'Sharpe Ratio': round(sharpe_ratio, 2),
            'Final Equity': round(final_equity, 2)
        }
        
    def plot_results(self):
        """Plot backtest results"""
        fig, axes = plt.subplots(3, 1, figsize=(15, 12))
        
        # Plot 1: Price and signals
        ax1 = axes[0]
        ax1.plot(self.signals.index, self.signals['Close'], label='Close Price', color='black', linewidth=1)
        ax1.plot(self.signals.index, self.signals['SMA_short'], label=f'SMA {self.short_ma}', color='blue', alpha=0.7)
        ax1.plot(self.signals.index, self.signals['SMA_long'], label=f'SMA {self.long_ma}', color='red', alpha=0.7)
        
        # Plot buy/sell signals
        buy_signals = self.signals[self.signals['Buy_Signal']]
        sell_signals = self.signals[self.signals['Sell_Signal']]
        ax1.scatter(buy_signals.index, buy_signals['Close'], color='green', marker='^', s=100, label='Buy Signal')
        ax1.scatter(sell_signals.index, sell_signals['Close'], color='red', marker='v', s=100, label='Sell Signal')
        
        ax1.set_title(f'{self.symbol} - Chan Theory Strategy Signals')
        ax1.set_ylabel('Price')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: MACD
        ax2 = axes[1]
        ax2.plot(self.signals.index, self.signals['MACD'], label='MACD', color='blue')
        ax2.plot(self.signals.index, self.signals['MACD_signal'], label='Signal', color='red')
        ax2.bar(self.signals.index, self.signals['MACD_hist'], label='Histogram', alpha=0.3)
        ax2.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        ax2.set_title('MACD Indicator')
        ax2.set_ylabel('MACD')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Equity Curve
        ax3 = axes[2]
        ax3.plot(self.signals.index, self.equity_curve, label='Equity', color='green', linewidth=2)
        ax3.axhline(y=self.initial_capital, color='red', linestyle='--', alpha=0.5, label='Initial Capital')
        ax3.fill_between(self.signals.index, self.initial_capital, self.equity_curve, 
                        where=[e > self.initial_capital for e in self.equity_curve], 
                        color='green', alpha=0.3)
        ax3.fill_between(self.signals.index, self.initial_capital, self.equity_curve, 
                        where=[e <= self.initial_capital for e in self.equity_curve], 
                        color='red', alpha=0.3)
        ax3.set_title('Equity Curve')
        ax3.set_ylabel('Equity ($)')
        ax3.set_xlabel('Date')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('chan_theory_backtest_results.png', dpi=300)
        plt.show()
        
    def generate_report(self):
        """Generate backtest report"""
        metrics = self.calculate_metrics()
        
        print("\n" + "="*60)
        print("CHAN THEORY STRATEGY BACKTEST REPORT")
        print("="*60)
        print(f"Symbol: {self.symbol}")
        print(f"Period: {self.start_date} to {self.end_date}")
        print(f"Initial Capital: ${self.initial_capital:,.2f}")
        print("\n" + "-"*60)
        print("PERFORMANCE METRICS:")
        print("-"*60)
        
        for key, value in metrics.items():
            print(f"{key:<25}: {value}")
            
        print("\n" + "-"*60)
        print("RECENT TRADES:")
        print("-"*60)
        
        if self.trades:
            recent_trades = pd.DataFrame(self.trades[-10:])  # Last 10 trades
            print(recent_trades.to_string(index=False))
        
        print("\n" + "="*60)

def main():
    # Backtest parameters
    symbol = "SPY"  # S&P 500 ETF
    start_date = "2022-01-01"
    end_date = "2024-01-01"
    initial_capital = 100000
    
    # Create and run backtest
    backtest = ChanTheoryBacktest(symbol, start_date, end_date, initial_capital)
    
    try:
        # Fetch data
        backtest.fetch_data()
        
        # Calculate indicators
        print("Calculating indicators...")
        backtest.calculate_indicators()
        
        # Generate signals
        print("Generating signals...")
        backtest.generate_signals()
        
        # Run backtest
        print("Running backtest...")
        backtest.backtest()
        
        # Generate report
        backtest.generate_report()
        
        # Plot results
        print("\nGenerating charts...")
        backtest.plot_results()
        
    except Exception as e:
        print(f"Error during backtest: {e}")

if __name__ == "__main__":
    main()