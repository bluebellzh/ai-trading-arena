#!/usr/bin/env python3
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
import json
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.database.schema import Database
from src.strategies.paper_trader import PaperTrader
from src.trading_journal import TradeRecorder
from src.data_collection.social_sentiment import SocialSentimentAnalyzer
from src.monitoring.health_endpoints import router as health_router

# ML Integration (Phase 4)
try:
    from src.ml_poc.inference.ml_integration import MLTradingIntegration
    from src.ml_poc.inference.dashboard_integration import add_ml_to_dashboard_routes
    ML_ENABLED = True
    ml_integration = MLTradingIntegration()
except ImportError:
    ML_ENABLED = False
    ml_integration = None


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass


manager = ConnectionManager()
background_tasks = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    task = asyncio.create_task(broadcast_updates())
    background_tasks.add(task)
    yield
    # Shutdown
    for task in background_tasks:
        task.cancel()


app = FastAPI(lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include health monitoring router
app.include_router(health_router)

# Add ML routes if enabled (Phase 4)
if ML_ENABLED and ml_integration:
    ml_extension = add_ml_to_dashboard_routes(app, ml_integration)

# Mount static files
static_path = Path(__file__).parent / "static"
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


async def broadcast_updates():
    """Broadcast updates every 5 seconds"""
    while True:
        try:
            await asyncio.sleep(5)
            
            # Get latest data
            data = get_dashboard_data()
            
            # Broadcast to all connected clients
            await manager.broadcast(json.dumps(data))
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error in broadcast: {e}")


def get_dashboard_data():
    """Gather all dashboard data"""
    db = Database()
    trader = PaperTrader()
    sentiment_analyzer = SocialSentimentAnalyzer()
    
    # Get portfolio summary
    portfolio = trader.get_portfolio_summary()
    
    # Get open positions
    positions = trader.get_open_positions()
    
    # Get recent trades
    recent_trades = db.get_recent_trades(limit=10)
    
    # Get recent signals
    recent_signals = db.get_recent_signals(limit=10)
    
    # Get performance metrics
    performance = db.get_performance_metrics()
    
    # Format positions for display
    formatted_positions = []
    for pos in positions:
        formatted_positions.append({
            'symbol': pos['symbol'],
            'entry_price': pos['entry_price'],
            'current_price': pos.get('current_price', pos['entry_price']),
            'quantity': pos['quantity'],
            'pnl': pos.get('pnl', 0),
            'pnl_percent': pos.get('pnl_percent', 0),
            'stop_loss': pos['stop_loss'],
            'take_profit': pos['take_profit'],
            'entry_time': str(pos['entry_time'])
        })
    
    # Format trades
    formatted_trades = []
    for trade in recent_trades:
        formatted_trades.append({
            'symbol': trade['symbol'],
            'entry_price': trade['entry_price'],
            'exit_price': trade.get('exit_price'),
            'pnl': trade.get('pnl', 0),
            'pnl_percent': trade.get('pnl_percent', 0),
            'entry_time': str(trade['entry_time']),
            'exit_time': str(trade.get('exit_time', ''))
        })
    
    # Format signals
    formatted_signals = []
    for signal in recent_signals:
        formatted_signals.append({
            'symbol': signal['symbol'],
            'score': signal['score'],
            'price': signal['price'],
            'timestamp': str(signal['timestamp'])
        })
    
    # Get social sentiment for open positions
    social_sentiments = {}
    for pos in positions:
        symbol = pos['symbol']
        if symbol not in social_sentiments:
            sentiment = sentiment_analyzer.get_combined_sentiment(symbol)
            social_sentiments[symbol] = {
                'score': sentiment['social_score'],
                'sources': sentiment['sources_used']
            }
    
    # Get ML predictions if enabled
    ml_predictions = {}
    if ML_ENABLED and ml_integration and positions:
        # Get ML predictions for the first open position
        symbol = positions[0]['symbol']
        try:
            ml_signals = ml_integration.get_ml_signals(symbol, timeframe='5m')
            ml_predictions = {
                'enabled': True,
                'symbol': symbol,
                'price_prediction': ml_signals.get('price_prediction'),
                'patterns': ml_signals.get('patterns', {}),
                'sentiment': ml_signals.get('sentiment'),
                'anomalies': ml_signals.get('anomalies', []),
                'recommendation': ml_signals.get('recommendation'),
                'ml_confidence': ml_signals.get('ml_confidence', 0)
            }
        except Exception as e:
            print(f"Error getting ML predictions: {e}")
            ml_predictions = {'enabled': False, 'error': str(e)}
    else:
        ml_predictions = {'enabled': False}
    
    return {
        'timestamp': datetime.now().isoformat(),
        'portfolio': {
            'total_value': portfolio['total_value'],
            'cash_balance': portfolio['cash_balance'],
            'positions_value': portfolio['positions_value'],
            'total_pnl': portfolio.get('total_pnl', 0),
            'total_pnl_percent': portfolio.get('total_return', 0),
            'realized_pnl': portfolio.get('realized_pnl', 0),
            'unrealized_pnl': portfolio.get('unrealized_pnl', 0)
        },
        'positions': formatted_positions,
        'recent_trades': formatted_trades,
        'recent_signals': formatted_signals,
        'performance': {
            'total_trades': performance.get('total_trades', 0),
            'winning_trades': performance.get('winning_trades', 0),
            'losing_trades': performance.get('losing_trades', 0),
            'win_rate': performance.get('win_rate', 0),
            'total_return': performance.get('total_return', 0),
            'sharpe_ratio': performance.get('sharpe_ratio', 0),
            'max_drawdown': performance.get('max_drawdown', 0)
        },
        'social_sentiment': social_sentiments,
        'ml_predictions': ml_predictions
    }


@app.get("/")
async def root():
    return FileResponse(str(static_path / "index.html"))


@app.get("/api/dashboard")
async def get_dashboard():
    """Get current dashboard data"""
    return get_dashboard_data()


@app.get("/api/portfolio")
async def get_portfolio():
    """Get portfolio summary"""
    trader = PaperTrader()
    return trader.get_portfolio_summary()


@app.get("/api/positions")
async def get_positions():
    """Get open positions"""
    trader = PaperTrader()
    return trader.get_open_positions()


@app.get("/api/trades")
async def get_trades(limit: int = 50):
    """Get recent trades"""
    db = DatabaseManager()
    return db.get_recent_trades(limit=limit)


@app.get("/api/signals")
async def get_signals(limit: int = 50):
    """Get recent signals"""
    db = DatabaseManager()
    return db.get_recent_signals(limit=limit)


@app.get("/api/performance")
async def get_performance():
    """Get performance metrics"""
    db = DatabaseManager()
    return db.get_performance_metrics()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Send initial data
        data = get_dashboard_data()
        await manager.send_personal_message(json.dumps(data), websocket)
        
        # Keep connection alive
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)