#!/bin/bash

echo "🚀 Starting QQE Momentum Automated Trading System"
echo "================================================"
echo ""
echo "Initial Portfolio: $10,000"
echo "Strategy: QQE(14,5) with Dynamic Exits"
echo "Risk Parameters: 1.2% SL, 2.5% TP"
echo ""
echo "Current Positions:"
python monitor_trades.py | grep -A 10 "OPEN POSITIONS"
echo ""
echo "Starting automated trading in 5 seconds..."
echo "Press Ctrl+C to stop"
echo ""
sleep 5

# Start the automated trading system
python auto_trade_qqe.py