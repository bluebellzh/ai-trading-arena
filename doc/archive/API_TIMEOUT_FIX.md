# API Timeout Fix Summary

## Problem
DeepSeek API was timing out with `httpcore.ReadTimeout` errors, especially when using the `deepseek-reasoner` model which takes longer to generate responses.

## Root Cause
- Original timeout: 30 seconds
- DeepSeek Reasoner model needs more time to process complex trading decisions
- No retry logic for transient failures

## Solution Applied

### 1. Extended Timeouts
**DeepSeek Agent:**
- `deepseek-reasoner`: 120 seconds timeout
- `deepseek-chat`: 60 seconds timeout
- Auto-detects model type from model name

**Qwen Agent:**
- 60 seconds timeout (standard)

### 2. Retry Logic with Exponential Backoff
- **Max retries:** 2 attempts
- **Backoff:** 2 seconds × attempt number
  - Attempt 1 fails → wait 2 seconds
  - Attempt 2 fails → wait 4 seconds
- Catches specific timeout exceptions: `httpx.TimeoutException`, `httpx.ReadTimeout`

### 3. Better Error Handling
- Specific timeout error messages
- Clear logging of retry attempts
- Graceful degradation (returns empty decisions if all retries fail)

## Code Changes

### DeepSeek Agent (`src/alpha_arena/agents/deepseek_agent.py`)
```python
# Dynamic timeout based on model
timeout_seconds = 120.0 if "reasoner" in self.model else 60.0
max_retries = 2

for attempt in range(1, max_retries + 1):
    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.post(...)
        # ... process response

    except (httpx.TimeoutException, httpx.ReadTimeout) as e:
        if attempt < max_retries:
            self.logger.warning(f"Timeout on attempt {attempt}/{max_retries}. Retrying...")
            await asyncio.sleep(2 * attempt)
            continue
        else:
            self.logger.error(f"All {max_retries} attempts timed out")
            return []
```

### Qwen Agent (`src/alpha_arena/agents/qwen_agent.py`)
Similar retry logic with 60-second timeout

## Benefits

1. **Resilient to transient failures:** Retries handle temporary network issues
2. **Model-aware timeouts:** DeepSeek Reasoner gets 2x more time
3. **Better user experience:** Competition continues even if one API call fails
4. **Clear logging:** Easy to debug timeout issues
5. **Exponential backoff:** Reduces API load during issues

## Testing Recommendations

1. Monitor logs for timeout warnings
2. Check success rates across retries
3. Adjust timeouts if needed based on actual API performance
4. Consider adding metrics for API latency

## Future Improvements

- Make timeouts configurable via environment variables
- Add circuit breaker pattern for repeated failures
- Implement caching of last successful decision as fallback
- Add monitoring/alerting for high timeout rates
