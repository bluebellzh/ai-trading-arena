-- Alpha Arena Database Schema

-- AI Trading Agents
CREATE TABLE IF NOT EXISTS arena_agents (
    agent_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    model_name TEXT NOT NULL,
    initial_balance REAL NOT NULL DEFAULT 10000.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Portfolio States (snapshots every 5 minutes)
CREATE TABLE IF NOT EXISTS arena_portfolios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    cash_balance REAL NOT NULL,
    total_value REAL NOT NULL,
    unrealized_pnl REAL DEFAULT 0.0,
    realized_pnl REAL DEFAULT 0.0,
    positions_json TEXT,  -- JSON of current positions
    FOREIGN KEY (agent_id) REFERENCES arena_agents(agent_id)
);

-- Trading Decisions (AI's decisions before execution)
CREATE TABLE IF NOT EXISTS arena_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    action TEXT NOT NULL,  -- 'BUY', 'SELL', 'HOLD'
    symbol TEXT NOT NULL,
    amount REAL NOT NULL,
    reasoning TEXT,
    confidence REAL,
    executed BOOLEAN DEFAULT FALSE,
    filtered BOOLEAN DEFAULT FALSE,  -- TRUE if decision was filtered/rejected
    filter_reason TEXT,  -- Reason why decision was filtered
    FOREIGN KEY (agent_id) REFERENCES arena_agents(agent_id)
);

-- Executed Trades
CREATE TABLE IF NOT EXISTS arena_trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    decision_id INTEGER,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    action TEXT NOT NULL,  -- 'LONG', 'SHORT', 'CLOSE', 'STOP_LOSS', 'CIRCUIT_BREAKER', etc.
    symbol TEXT NOT NULL,
    amount REAL NOT NULL,  -- Amount of crypto
    price REAL NOT NULL,
    value REAL NOT NULL,  -- Total value in USD
    reasoning TEXT,
    entry_price REAL,  -- Entry price for the position (NULL for LONG/SHORT opens)
    leverage REAL DEFAULT 1.0,  -- Leverage used
    realized_pnl REAL,  -- Realized P&L for CLOSE trades (NULL for opens)
    fee REAL DEFAULT 0.0,  -- Transaction fee paid (0.1% of value)
    FOREIGN KEY (agent_id) REFERENCES arena_agents(agent_id),
    FOREIGN KEY (decision_id) REFERENCES arena_decisions(id)
);

-- Performance Metrics (calculated every 5 minutes)
CREATE TABLE IF NOT EXISTS arena_performance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_value REAL NOT NULL,
    total_return_pct REAL NOT NULL,
    realized_pnl REAL DEFAULT 0.0,
    unrealized_pnl REAL DEFAULT 0.0,
    num_trades INTEGER DEFAULT 0,
    win_rate REAL DEFAULT 0.0,
    sharpe_ratio REAL DEFAULT 0.0,
    max_drawdown_pct REAL DEFAULT 0.0,
    total_fees_paid REAL DEFAULT 0.0,  -- Total transaction fees paid
    avg_leverage REAL DEFAULT 1.0,  -- Average leverage used
    avg_confidence REAL DEFAULT 0.0,  -- Average decision confidence
    biggest_win REAL DEFAULT 0.0,  -- Largest winning trade
    biggest_loss REAL DEFAULT 0.0,  -- Largest losing trade
    hold_time_long_pct REAL DEFAULT 0.0,  -- Percentage of time holding LONG positions
    hold_time_short_pct REAL DEFAULT 0.0,  -- Percentage of time holding SHORT positions
    hold_time_flat_pct REAL DEFAULT 0.0,  -- Percentage of time with no positions
    FOREIGN KEY (agent_id) REFERENCES arena_agents(agent_id)
);

-- Leaderboard Rankings (snapshot every 5 minutes)
CREATE TABLE IF NOT EXISTS arena_leaderboard (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    rank INTEGER NOT NULL,
    total_value REAL NOT NULL,
    total_return_pct REAL NOT NULL,
    FOREIGN KEY (agent_id) REFERENCES arena_agents(agent_id)
);

-- Market Data Snapshots (for historical reference)
CREATE TABLE IF NOT EXISTS arena_market_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    symbol TEXT NOT NULL,
    price REAL NOT NULL,
    volume_24h REAL,
    price_change_24h REAL,
    indicators_json TEXT  -- JSON of technical indicators
);

-- Portfolio Reviews (AI agent's cycle summaries)
CREATE TABLE IF NOT EXISTS arena_portfolio_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    review_text TEXT NOT NULL,
    cycle_number INTEGER,
    portfolio_value REAL,
    FOREIGN KEY (agent_id) REFERENCES arena_agents(agent_id)
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_portfolios_agent_time ON arena_portfolios(agent_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_trades_agent_time ON arena_trades(agent_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_performance_agent_time ON arena_performance(agent_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_leaderboard_time ON arena_leaderboard(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_market_data_symbol_time ON arena_market_data(symbol, timestamp);
CREATE INDEX IF NOT EXISTS idx_portfolio_reviews_agent_time ON arena_portfolio_reviews(agent_id, timestamp DESC);
