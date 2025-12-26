"""Alpha Arena Dashboard - FastAPI Application"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from typing import List
import json
import asyncio
from pathlib import Path
import logging

from src.alpha_arena.database.arena_db import ArenaDatabase


app = FastAPI(title="Alpha Arena Dashboard")

# Database
db = ArenaDatabase()

# WebSocket connections
active_connections: List[WebSocket] = []

# Logger
logger = logging.getLogger("AlphaArena.Dashboard")


def _calculate_agent_statistics(agent_id: str, trades: List) -> dict:
    """
    Calculate enhanced statistics for agent dashboard.

    Args:
        agent_id: Agent identifier
        trades: List of trade records (from db.get_agent_trades)

    Returns:
        Dictionary containing comprehensive statistics
    """
    # Get filter statistics from database (last 24 hours)
    filter_stats = db.get_filter_statistics(agent_id, hours=24)

    if not trades:
        return {
            'win_rate': 0.0,
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_fees': 0.0,
            'avg_win': 0.0,
            'avg_loss': 0.0,
            'profit_factor': 0.0,
            'avg_leverage': 0.0,
            'biggest_win': 0.0,
            'biggest_loss': 0.0,
            'trades_per_day': 0.0,
            **filter_stats  # Include filter statistics
        }

    # Separate close/stop trades (which have realized_pnl)
    closed_trades = [t for t in trades if t.get('realized_pnl') is not None]

    # Calculate win/loss statistics
    winning_trades = [t for t in closed_trades if t['realized_pnl'] > 0]
    losing_trades = [t for t in closed_trades if t['realized_pnl'] < 0]

    total_wins = sum(t['realized_pnl'] for t in winning_trades)
    total_losses = abs(sum(t['realized_pnl'] for t in losing_trades))

    # Calculate fees
    total_fees = sum(t.get('fee', 0.0) for t in trades)

    # Calculate averages
    avg_win = total_wins / len(winning_trades) if winning_trades else 0.0
    avg_loss = total_losses / len(losing_trades) if losing_trades else 0.0

    # Calculate win rate
    win_rate = (len(winning_trades) / len(closed_trades) * 100) if closed_trades else 0.0

    # Profit factor (total wins / total losses)
    profit_factor = total_wins / total_losses if total_losses > 0 else 0.0

    # Calculate leverage stats
    leveraged_trades = [t for t in trades if t.get('leverage') is not None and t['leverage'] > 0]
    avg_leverage = sum(t['leverage'] for t in leveraged_trades) / len(leveraged_trades) if leveraged_trades else 1.0

    # Biggest win/loss
    biggest_win = max((t['realized_pnl'] for t in closed_trades if t['realized_pnl'] > 0), default=0.0)
    biggest_loss = min((t['realized_pnl'] for t in closed_trades if t['realized_pnl'] < 0), default=0.0)

    # Calculate trades per day
    if len(trades) >= 2:
        # Parse timestamps to calculate time span
        try:
            from datetime import datetime
            first_trade_time = datetime.fromisoformat(trades[-1]['timestamp'].replace('Z', '+00:00'))
            last_trade_time = datetime.fromisoformat(trades[0]['timestamp'].replace('Z', '+00:00'))
            time_diff_days = (last_trade_time - first_trade_time).total_seconds() / 86400
            trades_per_day = len(trades) / time_diff_days if time_diff_days > 0 else len(trades)
        except:
            trades_per_day = 0.0
    else:
        trades_per_day = 0.0

    return {
        'win_rate': round(win_rate, 2),
        'total_trades': len(trades),
        'total_closed_trades': len(closed_trades),
        'winning_trades': len(winning_trades),
        'losing_trades': len(losing_trades),
        'total_fees': round(total_fees, 2),
        'avg_win': round(avg_win, 2),
        'avg_loss': round(avg_loss, 2),
        'profit_factor': round(profit_factor, 2),
        'avg_leverage': round(avg_leverage, 2),
        'biggest_win': round(biggest_win, 2),
        'biggest_loss': round(biggest_loss, 2),
        'trades_per_day': round(trades_per_day, 1),
        **filter_stats  # Include filter statistics
    }


# Serve static files
static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


@app.get("/")
async def get_dashboard():
    """Serve the main dashboard HTML"""
    html_path = static_path / "index.html"
    return FileResponse(html_path)


@app.get("/agent")
async def get_agent_page():
    """Serve the agent detail page"""
    html_path = static_path / "agent.html"
    return FileResponse(html_path)


@app.get("/api/status")
async def get_status():
    """Get competition status"""
    # This will be updated by orchestrator
    return {
        "status": "running",
        "message": "Alpha Arena is live"
    }


@app.get("/api/leaderboard")
async def get_leaderboard():
    """Get current leaderboard"""
    try:
        rankings = db.get_current_leaderboard()
        return {"leaderboard": rankings}
    except Exception as e:
        logger.error(f"Error getting leaderboard: {e}")
        return {"leaderboard": []}


@app.get("/api/agents")
async def get_agents():
    """Get all active agents"""
    try:
        agents = db.get_active_agents()
        return {"agents": agents}
    except Exception as e:
        logger.error(f"Error getting agents: {e}")
        return {"agents": []}


@app.get("/api/agents/{agent_id}")
async def get_agent_details(agent_id: str):
    """Get detailed info for specific agent"""
    try:
        # Get latest performance
        performance = db.get_latest_performance(agent_id)

        # Get recent trades
        trades = db.get_agent_trades(agent_id, limit=100)

        # Calculate enhanced statistics
        stats = _calculate_agent_statistics(agent_id, trades)

        return {
            "agent_id": agent_id,
            "performance": performance,
            "trades": trades,
            "statistics": stats
        }
    except Exception as e:
        logger.error(f"Error getting agent details: {e}")
        return {"error": str(e)}


@app.get("/api/agents/{agent_id}/reviews")
async def get_agent_reviews(agent_id: str, limit: int = 20):
    """Get portfolio reviews/cycle summaries for agent"""
    try:
        reviews = db.get_portfolio_reviews(agent_id, limit=limit)
        return {"reviews": reviews}
    except Exception as e:
        logger.error(f"Error getting agent reviews: {e}")
        return {"reviews": []}


@app.get("/api/agents/{agent_id}/filtered")
async def get_agent_filtered_decisions(agent_id: str, limit: int = 50):
    """Get filtered (rejected) decisions for agent"""
    try:
        filtered = db.get_filtered_decisions(agent_id, limit=limit)
        return {"filtered_decisions": filtered}
    except Exception as e:
        logger.error(f"Error getting filtered decisions: {e}")
        return {"filtered_decisions": []}


@app.get("/api/agents/{agent_id}/portfolio")
async def get_agent_portfolio(agent_id: str):
    """Get detailed portfolio for specific agent"""
    try:
        # Get agent info
        agents = db.get_active_agents()
        agent_info = next((a for a in agents if a['agent_id'] == agent_id), None)

        if not agent_info:
            return {"error": "Agent not found"}

        # Get latest portfolio snapshot
        portfolio_data = db.load_latest_portfolio(agent_id)

        if portfolio_data:
            # Format positions for frontend
            positions_list = []
            for symbol, pos_data in portfolio_data.get('positions', {}).items():
                # Calculate stop-loss price
                leverage = pos_data.get('leverage', 1.0)
                stop_loss_pct = pos_data.get('stop_loss_pct', 10.0)
                entry_price = pos_data.get('entry_price', 0)
                direction = pos_data.get('direction', 'LONG')

                adjusted_stop = stop_loss_pct / leverage
                if direction == 'LONG':
                    stop_loss_price = entry_price * (1 - adjusted_stop / 100)
                else:  # SHORT
                    stop_loss_price = entry_price * (1 + adjusted_stop / 100)

                positions_list.append({
                    'symbol': symbol,
                    'direction': direction,
                    'amount': pos_data.get('amount', 0),
                    'entry_price': entry_price,
                    'entry_time': pos_data.get('entry_time', ''),
                    'current_price': pos_data.get('current_price', 0),
                    'unrealized_pnl': pos_data.get('unrealized_pnl', 0),
                    'unrealized_pnl_pct': pos_data.get('unrealized_pnl_pct', 0),
                    'leverage': leverage,
                    'stop_loss_pct': stop_loss_pct,
                    'stop_loss_price': stop_loss_price,
                    'cycles_in_loss': pos_data.get('cycles_in_loss', 0)
                })

            total_value = portfolio_data.get('total_value', 10000)
            return_pct = ((total_value - 10000) / 10000) * 100

            return {
                'agent_id': agent_id,
                'name': agent_info['name'],
                'model': agent_info.get('model_name', 'Unknown'),
                'cash_balance': portfolio_data.get('cash_balance', 10000),
                'total_value': total_value,
                'return_pct': return_pct,
                'unrealized_pnl': portfolio_data.get('unrealized_pnl', 0),
                'realized_pnl': portfolio_data.get('realized_pnl', 0),
                'positions': positions_list
            }
        else:
            # No saved portfolio, return default
            return {
                'agent_id': agent_id,
                'name': agent_info['name'],
                'model': agent_info.get('model_name', 'Unknown'),
                'cash_balance': 10000,
                'total_value': 10000,
                'return_pct': 0,
                'unrealized_pnl': 0,
                'realized_pnl': 0,
                'positions': []
            }

    except Exception as e:
        logger.error(f"Error getting agent portfolio: {e}")
        return {"error": str(e)}


@app.get("/api/trades/recent")
async def get_recent_trades(limit: int = 50):
    """Get recent trades across all agents"""
    try:
        trades = db.get_all_recent_trades(limit=limit)
        return {"trades": trades}
    except Exception as e:
        logger.error(f"Error getting recent trades: {e}")
        return {"trades": []}


@app.get("/api/market/prices")
async def get_market_prices():
    """Get current market prices"""
    try:
        with db.get_connection() as conn:
            # Get latest prices for all symbols
            cursor = conn.execute("""
                SELECT symbol, price, price_change_24h
                FROM arena_market_data
                WHERE timestamp = (SELECT MAX(timestamp) FROM arena_market_data)
            """)
            prices = {}
            for row in cursor.fetchall():
                prices[row['symbol']] = {
                    'price': row['price'],
                    'change_24h': row['price_change_24h'] or 0
                }
            return {"prices": prices}
    except Exception as e:
        logger.error(f"Error getting market prices: {e}")
        return {"prices": {}}


@app.get("/api/portfolios")
async def get_portfolios():
    """Get current portfolios for all agents"""
    try:
        agents = db.get_active_agents()
        portfolios = []

        for agent in agents:
            # Get latest portfolio snapshot
            portfolio_data = db.load_latest_portfolio(agent['agent_id'])

            # Get latest performance data
            perf_data = db.get_latest_performance(agent['agent_id'])

            if portfolio_data:
                # Format positions for frontend
                positions_list = []
                for symbol, pos_data in portfolio_data.get('positions', {}).items():
                    # Calculate stop-loss price
                    leverage = pos_data.get('leverage', 1.0)
                    stop_loss_pct = pos_data.get('stop_loss_pct', 10.0)
                    entry_price = pos_data.get('entry_price', 0)
                    direction = pos_data.get('direction', 'LONG')

                    adjusted_stop = stop_loss_pct / leverage
                    if direction == 'LONG':
                        stop_loss_price = entry_price * (1 - adjusted_stop / 100)
                    else:  # SHORT
                        stop_loss_price = entry_price * (1 + adjusted_stop / 100)

                    positions_list.append({
                        'symbol': symbol,
                        'direction': direction,
                        'amount': pos_data.get('amount', 0),
                        'entry_price': entry_price,
                        'entry_time': pos_data.get('entry_time', ''),
                        'current_price': pos_data.get('current_price', 0),
                        'unrealized_pnl': pos_data.get('unrealized_pnl', 0),
                        'leverage': leverage,
                        'stop_loss_pct': stop_loss_pct,
                        'stop_loss_price': stop_loss_price,
                        'cycles_in_loss': pos_data.get('cycles_in_loss', 0)
                    })

                portfolios.append({
                    'agent_id': agent['agent_id'],
                    'name': agent['name'],
                    'cash_balance': portfolio_data.get('cash_balance', 10000),
                    'total_value': portfolio_data.get('total_value', 10000),
                    'unrealized_pnl': portfolio_data.get('unrealized_pnl', 0),
                    'realized_pnl': portfolio_data.get('realized_pnl', 0),
                    'positions': positions_list,
                    'performance': perf_data or {}
                })
            else:
                # No saved portfolio, return default
                portfolios.append({
                    'agent_id': agent['agent_id'],
                    'name': agent['name'],
                    'cash_balance': 10000,
                    'total_value': 10000,
                    'unrealized_pnl': 0,
                    'realized_pnl': 0,
                    'positions': [],
                    'performance': perf_data or {}
                })

        return {"portfolios": portfolios}
    except Exception as e:
        logger.error(f"Error getting portfolios: {e}")
        return {"portfolios": []}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    active_connections.append(websocket)

    logger.info(f"WebSocket client connected. Total connections: {len(active_connections)}")

    try:
        # Send initial data
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to Alpha Arena"
        })

        # Keep connection alive and listen for messages
        while True:
            try:
                data = await websocket.receive_text()
                # Handle any client messages if needed
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                break

    finally:
        active_connections.remove(websocket)
        logger.info(f"WebSocket client disconnected. Total connections: {len(active_connections)}")


async def broadcast_update(data: dict):
    """Broadcast update to all connected WebSocket clients"""
    if not active_connections:
        return

    disconnected = []

    for connection in active_connections:
        try:
            await connection.send_json(data)
        except Exception as e:
            logger.error(f"Error broadcasting to client: {e}")
            disconnected.append(connection)

    # Remove disconnected clients
    for connection in disconnected:
        if connection in active_connections:
            active_connections.remove(connection)


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "connections": len(active_connections)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
