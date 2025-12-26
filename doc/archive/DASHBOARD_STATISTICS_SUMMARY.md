# Dashboard Statistics Enhancement
**Date:** 2025-10-31
**Status:** ✅ COMPLETED

---

## What Was Added

Enhanced the Alpha Arena dashboard with comprehensive statistics tracking including:
- **Win rates** - Percentage of profitable trades
- **Filtered trades** - Count and details of rejected trading decisions
- **Filter effectiveness** - Metrics showing how filters improve decision quality
- **Trading behavior** - Fees, leverage, profit factors

---

## Changes Made

### 1. Database Schema Updates

**Added columns to `arena_decisions` table:**
```sql
ALTER TABLE arena_decisions ADD COLUMN filtered BOOLEAN DEFAULT FALSE
ALTER TABLE arena_decisions ADD COLUMN filter_reason TEXT
```

These columns track decisions that were proposed by the AI but rejected by the quality filters.

---

### 2. Database Module (`arena_db.py`)

**New Methods Added:**

1. `save_filtered_decision()` - Saves rejected decisions with filter reason
   ```python
   def save_filtered_decision(self, agent_id: str, action: str, symbol: str,
                               amount: float, reasoning: str, confidence: float,
                               filter_reason: str)
   ```

2. `get_filtered_decisions()` - Retrieves list of filtered decisions
   ```python
   def get_filtered_decisions(self, agent_id: str, limit: int = 100) -> List[Dict]
   ```

3. `get_filter_statistics()` - Calculates filter effectiveness metrics
   ```python
   def get_filter_statistics(self, agent_id: str, hours: int = 24) -> Dict
   ```

   Returns:
   - `total_decisions` - All decisions proposed by AI
   - `filtered_count` - Number rejected by filters
   - `executed_count` - Number that passed filters
   - `filter_rate` - Percentage filtered (%)
   - `avg_confidence_filtered` - Average confidence of rejected trades
   - `avg_confidence_executed` - Average confidence of executed trades

---

### 3. AI Agents (`deepseek_agent.py`, `qwen_agent.py`, `grok_agent.py`)

**Modified all three agents to:**

1. Clear filtered decisions list at start of each cycle:
   ```python
   self.filtered_decisions = []
   ```

2. Track each filtered decision before rejecting it:
   ```python
   if confidence < 0.80:
       filter_reason = f"confidence too low ({confidence:.2f} < 0.80)"
       self.logger.info(f"⏭️  FILTERED: {action.value} {symbol} - {filter_reason}")
       self.filtered_decisions.append({
           'action': action.value,
           'symbol': symbol,
           'amount': amount,
           'reasoning': reasoning,
           'confidence': confidence,
           'filter_reason': filter_reason
       })
       continue
   ```

3. Same tracking added for all 3 filters:
   - Filter #1: Confidence threshold (<0.80)
   - Filter #2: Expected profit (<$50 after fees)
   - Filter #3: Market regime (ranging markets, weak trends)

---

### 4. Base AI Agent Class (`ai_agent.py`)

**Added instance variable:**
```python
self.filtered_decisions = []  # Track filtered decisions for this cycle
```

---

### 5. Orchestrator (`orchestrator.py`)

**Modified to save filtered decisions to database:**
```python
# Save filtered decisions for tracking
if hasattr(agent, 'filtered_decisions') and agent.filtered_decisions:
    for filtered in agent.filtered_decisions:
        self.db.save_filtered_decision(
            agent_id=agent.agent_id,
            action=filtered['action'],
            symbol=filtered['symbol'],
            amount=filtered['amount'],
            reasoning=filtered['reasoning'],
            confidence=filtered['confidence'],
            filter_reason=filtered['filter_reason']
        )
```

---

### 6. Dashboard API (`arena_app.py`)

**New Function: `_calculate_agent_statistics()`**

Calculates comprehensive trading statistics:
```python
def _calculate_agent_statistics(agent_id: str, trades: List) -> dict:
    """
    Calculate enhanced statistics for agent dashboard.

    Returns:
        - win_rate: Percentage of profitable closed trades
        - total_trades: Total number of trades
        - total_closed_trades: Number of completed trades
        - winning_trades: Count of profitable trades
        - losing_trades: Count of losing trades
        - total_fees: Sum of all fees paid
        - avg_win: Average profit on winning trades
        - avg_loss: Average loss on losing trades
        - profit_factor: Total wins / Total losses
        - avg_leverage: Average leverage used
        - biggest_win: Largest winning trade
        - biggest_loss: Largest losing trade
        - trades_per_day: Trading frequency

        # Filter Statistics (from last 24 hours):
        - total_decisions: All decisions AI proposed
        - filtered_count: Number rejected by filters
        - executed_count: Number that passed filters
        - filter_rate: Percentage filtered
        - avg_confidence_filtered: Avg confidence of filtered trades
        - avg_confidence_executed: Avg confidence of executed trades
    """
```

**Enhanced Endpoint: `/api/agents/{agent_id}`**

Now returns `statistics` object with all metrics above.

**New Endpoint: `/api/agents/{agent_id}/filtered`**

Returns list of filtered (rejected) decisions:
```json
{
  "filtered_decisions": [
    {
      "action": "SHORT",
      "symbol": "SOL/USDT",
      "amount": 50.0,
      "confidence": 0.75,
      "filter_reason": "confidence too low (0.75 < 0.80)",
      "timestamp": "2025-10-31T14:35:26"
    }
  ]
}
```

---

## API Usage Examples

### Get Agent Statistics
```bash
curl http://localhost:8001/api/agents/deepseek_v3
```

Response includes:
```json
{
  "agent_id": "deepseek_v3",
  "performance": {...},
  "trades": [...],
  "statistics": {
    "win_rate": 38.5,
    "total_trades": 120,
    "total_closed_trades": 52,
    "winning_trades": 20,
    "losing_trades": 32,
    "total_fees": 234.50,
    "avg_win": 85.20,
    "avg_loss": 42.10,
    "profit_factor": 1.45,
    "avg_leverage": 2.3,
    "biggest_win": 280.50,
    "biggest_loss": -150.20,
    "trades_per_day": 22.5,

    // Filter statistics (last 24 hours)
    "total_decisions": 45,
    "filtered_count": 18,
    "executed_count": 27,
    "filter_rate": 40.0,
    "avg_confidence_filtered": 0.72,
    "avg_confidence_executed": 0.85
  }
}
```

### Get Filtered Decisions
```bash
curl http://localhost:8001/api/agents/deepseek_v3/filtered?limit=20
```

Response:
```json
{
  "filtered_decisions": [
    {
      "action": "SHORT",
      "symbol": "SOL/USDT",
      "amount": 50.0,
      "confidence": 0.75,
      "filter_reason": "confidence too low (0.75 < 0.80)",
      "timestamp": "2025-10-31T14:35:26"
    },
    {
      "action": "LONG",
      "symbol": "BTC/USDT",
      "amount": 100.0,
      "confidence": 0.82,
      "filter_reason": "expected profit too low ($35.20 < $50 after fees of $2.50)",
      "timestamp": "2025-10-31T14:30:15"
    }
  ]
}
```

---

## Key Statistics Explained

### Win Rate
```
Win Rate = (Winning Trades / Total Closed Trades) × 100%
```
- **Winning Trade:** realized_pnl > 0
- **Losing Trade:** realized_pnl < 0
- Only counts CLOSE/STOP_LOSS trades (not LONG/SHORT opens)

### Filter Rate
```
Filter Rate = (Filtered Decisions / Total Decisions) × 100%
```
- **Total Decisions:** Everything AI proposed (including what got filtered)
- **Filtered:** Rejected by quality filters
- **Executed:** Passed filters and executed

**Target Filter Rate:**
- **First 20 cycles:** 40-50% (AI learning)
- **Cycles 20-50:** 25-35% (adapting)
- **Cycles 50+:** 10-20% (optimal)
- **Goal:** <15% long-term (AI learned to self-filter)

### Profit Factor
```
Profit Factor = Total Wins / Total Losses
```
- **> 1.0:** Profitable (winning more than losing)
- **< 1.0:** Losing money
- **Target:** > 1.5

### Trades Per Day
```
Trades Per Day = Total Trades / Days Active
```
- **Before Fixes:** 548 trades/day (extreme overtrading)
- **Target:** 10-20 trades/day
- **Professional:** 5-10 trades/day

---

## Why These Statistics Matter

### 1. Win Rate
- Shows if AI is picking the right direction
- Low win rate (<35%) = poor signal quality
- Target: >40%

### 2. Filter Statistics
- `filter_rate` shows how much the AI is learning
- High filter rate (>40%) = AI proposing too many weak signals
- Declining filter rate over time = AI learning to self-filter
- `avg_confidence_filtered` vs `avg_confidence_executed` shows if filters are working correctly

### 3. Profit Factor
- More important than win rate
- You can win 30% of trades and still be profitable if avg_win >> avg_loss
- Combines with win rate to show overall strategy effectiveness

### 4. Total Fees
- Shows cost of overtrading
- **Example:** At 548 trades/day, paid $841 in 25 hours (8.4% of capital!)
- **Target:** <$50/day with reduced trading frequency

### 5. Trades Per Day
- Monitors overtrading
- Direct correlation with fees
- Should decrease as AI learns to wait for better setups

---

## Frontend Integration

The frontend can now display:

1. **Performance Card:**
   - Win Rate: 38.5%
   - Profit Factor: 1.45
   - Trades/Day: 22.5
   - Total Fees: $234.50

2. **Filter Effectiveness:**
   - Filter Rate: 40.0% (18 of 45 decisions filtered)
   - Avg Confidence (Executed): 0.85
   - Avg Confidence (Filtered): 0.72
   - Trend: ↓ (improving - AI learning)

3. **Filtered Decisions Table:**
   | Time | Symbol | Action | Confidence | Filter Reason |
   |------|--------|--------|------------|---------------|
   | 14:35 | SOL/USDT | SHORT | 0.75 | Confidence too low |
   | 14:30 | BTC/USDT | LONG | 0.82 | Expected profit <$50 |

4. **Win/Loss Stats:**
   - Winning Trades: 20 ($1,704 total)
   - Losing Trades: 32 ($1,347 total)
   - Avg Win: $85.20
   - Avg Loss: $42.10
   - Biggest Win: $280.50
   - Biggest Loss: -$150.20

---

## Files Modified

1. `src/alpha_arena/database/arena_db.py` - Added 3 new methods
2. `src/alpha_arena/core/ai_agent.py` - Added `filtered_decisions` field
3. `src/alpha_arena/agents/deepseek_agent.py` - Added filter tracking
4. `src/alpha_arena/agents/qwen_agent.py` - Added filter tracking
5. `src/alpha_arena/agents/grok_agent.py` - Added filter tracking
6. `src/alpha_arena/core/orchestrator.py` - Save filtered decisions
7. `src/alpha_arena/dashboard/arena_app.py` - Added statistics calculation and new endpoint
8. `data/alpha_arena.db` - Schema updated (2 new columns)

---

## Testing

### Check if it's working:

```bash
# 1. Query current statistics
sqlite3 data/alpha_arena.db "
SELECT
    COUNT(*) as total_decisions,
    SUM(CASE WHEN filtered = TRUE THEN 1 ELSE 0 END) as filtered,
    SUM(CASE WHEN executed = TRUE THEN 1 ELSE 0 END) as executed
FROM arena_decisions
WHERE timestamp > datetime('now', '-1 hour')
"
```

```bash
# 2. View recent filtered decisions
sqlite3 data/alpha_arena.db "
SELECT symbol, action, confidence, filter_reason, timestamp
FROM arena_decisions
WHERE filtered = TRUE
ORDER BY timestamp DESC
LIMIT 10
"
```

```bash
# 3. Test API endpoint
curl http://localhost:8001/api/agents/deepseek_v3 | jq '.statistics'
```

```bash
# 4. Test filtered decisions endpoint
curl http://localhost:8001/api/agents/deepseek_v3/filtered | jq '.filtered_decisions'
```

---

## Expected Impact

### Immediate (Next few cycles)
- ✅ Dashboard shows accurate win rates
- ✅ Filter rate visible and trackable
- ✅ Can see exactly which trades are being filtered and why

### Short Term (24-48 hours)
- 📊 Filter rate trend visible (should decline as AI learns)
- 📉 Correlation between filter rate and win rate
- 💡 Insights into which symbols/setups get filtered most

### Long Term (7+ days)
- 🎯 AI learns strong signal patterns
- ⬇️ Filter rate drops to <15%
- ⬆️ Win rate improves to >40%
- 💰 Profit factor increases to >1.5
- 📈 Overall P&L becomes consistently positive

---

## Next Steps (Optional Enhancements)

1. **Filter Reason Breakdown**
   - Count how many filtered due to: confidence, profit, ranging market
   - Show which filter is most active

2. **Symbol-Specific Stats**
   - Win rate per symbol (BTC, ETH, SOL, etc.)
   - Filter rate per symbol
   - Identify which symbols AI is best/worst at

3. **Timeframe Analysis**
   - Win rate by hour of day
   - Filter rate trend over 7 days
   - Monthly performance comparison

4. **AI Learning Metrics**
   - Track filter rate over time (should decrease)
   - Measure: "cycles until filter rate <15%"
   - Badge: "Self-Filtering Mastery Achieved" when rate <10% for 100 cycles

---

**Status:** ✅ All statistics tracking is now live and operational
**Next Check:** Monitor filter rate over next 24 hours to verify AI learning
