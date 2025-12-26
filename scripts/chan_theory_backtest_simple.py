#!/usr/bin/env python3
"""
Simplified Chan Theory Trading Strategy Backtest
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime
import matplotlib.pyplot as plt

class SimpleChanBacktest:
    def __init__(self, symbol='SPY', start_date='2022-01-01', end_date='2024-01-01'):
        self.symbol = symbol
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = 100000
        self.position_size = 0.1  # 10% per trade
        self.stop_loss = 0.02
        self.take_profit = 0.05
        
    def run(self):
        """Run complete backtest"""
        # Fetch data
        print(f"Fetching data for {self.symbol}...")
        data = yf.download(self.symbol, start=self.start_date, end=self.end_date)
        
        # Calculate indicators
        print("Calculating indicators...")
        data['SMA_5'] = data['Close'].rolling(5).mean()
        data['SMA_20'] = data['Close'].rolling(20).mean()
        
        # Calculate MACD
        exp1 = data['Close'].ewm(span=12, adjust=False).mean()
        exp2 = data['Close'].ewm(span=26, adjust=False).mean()
        data['MACD'] = exp1 - exp2
        data['Signal'] = data['MACD'].ewm(span=9, adjust=False).mean()
        data['MACD_Hist'] = data['MACD'] - data['Signal']
        
        # Simple fractal identification
        data['High_Fractal'] = False
        data['Low_Fractal'] = False
        
        high_values = data['High'].values
        low_values = data['Low'].values
        
        for i in range(2, len(data) - 2):
            # High fractal
            if (high_values[i] > high_values[i-1] and 
                high_values[i] > high_values[i-2] and
                high_values[i] > high_values[i+1] and
                high_values[i] > high_values[i+2]):
                data.loc[data.index[i], 'High_Fractal'] = True
                
            # Low fractal
            if (low_values[i] < low_values[i-1] and 
                low_values[i] < low_values[i-2] and
                low_values[i] < low_values[i+1] and
                low_values[i] < low_values[i+2]):
                data.loc[data.index[i], 'Low_Fractal'] = True
        
        # Generate signals
        print("Generating signals...")
        data['Buy'] = False
        data['Sell'] = False
        
        # Buy signals: Low fractal + uptrend (SMA5 > SMA20)
        buy_condition = data['Low_Fractal'] & (data['SMA_5'] > data['SMA_20'])
        data.loc[buy_condition, 'Buy'] = True
        
        # Sell signals: High fractal + downtrend (SMA5 < SMA20)
        sell_condition = data['High_Fractal'] & (data['SMA_5'] < data['SMA_20'])
        data.loc[sell_condition, 'Sell'] = True
        
        # Run backtest
        print("Running backtest...")
        position = 0
        cash = self.initial_capital
        entry_price = 0
        trades = []
        equity = []
        
        close_prices = data['Close'].values
        buy_signals = data['Buy'].values
        sell_signals = data['Sell'].values
        
        for i in range(len(data)):
            current_price = close_prices[i]
            
            # Buy signal
            if buy_signals[i] and position == 0:
                shares = int((cash * self.position_size) / current_price)
                if shares > 0:
                    position = shares
                    entry_price = current_price
                    cash -= shares * current_price
                    trades.append({
                        'Date': data.index[i],
                        'Type': 'BUY',
                        'Price': current_price,
                        'Shares': shares
                    })
            
            # Check exit conditions
            elif position > 0:
                # Stop loss
                if current_price <= entry_price * (1 - self.stop_loss):
                    cash += position * current_price
                    pnl = position * (current_price - entry_price)
                    trades.append({
                        'Date': data.index[i],
                        'Type': 'STOP_LOSS',
                        'Price': current_price,
                        'Shares': position,
                        'PnL': pnl
                    })
                    position = 0
                    
                # Take profit
                elif current_price >= entry_price * (1 + self.take_profit):
                    cash += position * current_price
                    pnl = position * (current_price - entry_price)
                    trades.append({
                        'Date': data.index[i],
                        'Type': 'TAKE_PROFIT',
                        'Price': current_price,
                        'Shares': position,
                        'PnL': pnl
                    })
                    position = 0
                    
                # Sell signal
                elif sell_signals[i]:
                    cash += position * current_price
                    pnl = position * (current_price - entry_price)
                    trades.append({
                        'Date': data.index[i],
                        'Type': 'SELL_SIGNAL',
                        'Price': current_price,
                        'Shares': position,
                        'PnL': pnl
                    })
                    position = 0
            
            # Track equity
            current_equity = cash + position * current_price
            equity.append(current_equity)
        
        # Generate report
        print("\n" + "="*60)
        print("CHAN THEORY BACKTEST RESULTS")
        print("="*60)
        print(f"Symbol: {self.symbol}")
        print(f"Period: {self.start_date} to {self.end_date}")
        print(f"Initial Capital: ${self.initial_capital:,.2f}")
        
        # Calculate metrics
        final_equity = equity[-1] if isinstance(equity[-1], (int, float)) else float(equity[-1])
        total_return = (final_equity - self.initial_capital) / self.initial_capital * 100
        
        trades_df = pd.DataFrame(trades)
        if not trades_df.empty:
            completed_trades = trades_df[trades_df['Type'].isin(['STOP_LOSS', 'TAKE_PROFIT', 'SELL_SIGNAL'])]
            if not completed_trades.empty:
                total_trades = len(completed_trades)
                winning_trades = len(completed_trades[completed_trades['PnL'] > 0])
                win_rate = winning_trades / total_trades * 100
                
                print(f"\nTotal Trades: {total_trades}")
                print(f"Winning Trades: {winning_trades}")
                print(f"Win Rate: {win_rate:.2f}%")
                print(f"Total Return: {total_return:.2f}%")
                print(f"Final Equity: ${final_equity:,.2f}")
        
        # Plot results
        print("\nGenerating chart...")
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
        
        # Price and signals
        ax1.plot(data.index, data['Close'], 'k-', linewidth=1, label='Close')
        ax1.plot(data.index, data['SMA_5'], 'b-', alpha=0.7, label='SMA 5')
        ax1.plot(data.index, data['SMA_20'], 'r-', alpha=0.7, label='SMA 20')
        
        # Mark buy/sell signals
        buy_points = data[data['Buy']]
        sell_points = data[data['Sell']]
        ax1.scatter(buy_points.index, buy_points['Close'], color='green', marker='^', s=100, label='Buy')
        ax1.scatter(sell_points.index, sell_points['Close'], color='red', marker='v', s=100, label='Sell')
        
        ax1.set_title(f'{self.symbol} - Chan Theory Backtest')
        ax1.set_ylabel('Price')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Equity curve
        ax2.plot(data.index, equity, 'g-', linewidth=2, label='Portfolio Value')
        ax2.axhline(y=self.initial_capital, color='r', linestyle='--', alpha=0.5)
        ax2.fill_between(data.index, self.initial_capital, equity, 
                        where=[e > self.initial_capital for e in equity], 
                        color='green', alpha=0.3)
        ax2.fill_between(data.index, self.initial_capital, equity, 
                        where=[e <= self.initial_capital for e in equity], 
                        color='red', alpha=0.3)
        ax2.set_ylabel('Portfolio Value ($)')
        ax2.set_xlabel('Date')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('chan_backtest_results.png', dpi=150)
        print("Chart saved as 'chan_backtest_results.png'")
        
        return data, trades_df

if __name__ == "__main__":
    backtest = SimpleChanBacktest()
    data, trades = backtest.run()