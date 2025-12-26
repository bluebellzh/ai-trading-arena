let ws = null;
let portfolioChart = null;
let portfolioData = {
    labels: [],
    datasets: [{
        label: 'Portfolio Value',
        data: [],
        borderColor: '#58a6ff',
        backgroundColor: 'rgba(88, 166, 255, 0.1)',
        borderWidth: 2,
        tension: 0.1
    }]
};

// Initialize WebSocket connection
function connectWebSocket() {
    const wsUrl = `ws://${window.location.host}/ws`;
    ws = new WebSocket(wsUrl);
    
    ws.onopen = () => {
        console.log('WebSocket connected');
        updateConnectionStatus(true);
    };
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        updateDashboard(data);
    };
    
    ws.onclose = () => {
        console.log('WebSocket disconnected');
        updateConnectionStatus(false);
        // Reconnect after 5 seconds
        setTimeout(connectWebSocket, 5000);
    };
    
    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateConnectionStatus(false);
    };
}

// Update connection status indicator
function updateConnectionStatus(connected) {
    const dot = document.getElementById('connectionStatus');
    const text = document.getElementById('connectionText');
    
    if (connected) {
        dot.classList.remove('disconnected');
        text.textContent = 'Connected';
    } else {
        dot.classList.add('disconnected');
        text.textContent = 'Disconnected';
    }
}

// Format currency
function formatCurrency(value) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(value);
}

// Format percentage
function formatPercent(value) {
    const formatted = value.toFixed(2) + '%';
    return value >= 0 ? '+' + formatted : formatted;
}

// Format timestamp
function formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Calculate trade duration
function calculateDuration(entryTime, exitTime) {
    const entry = new Date(entryTime);
    const exit = new Date(exitTime);
    const diff = exit - entry;
    
    const hours = Math.floor(diff / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
    
    if (hours > 24) {
        const days = Math.floor(hours / 24);
        return `${days}d ${hours % 24}h`;
    }
    return `${hours}h ${minutes}m`;
}

// Update dashboard with new data
function updateDashboard(data) {
    // Update timestamp
    document.getElementById('lastUpdate').textContent = `Last update: ${formatTime(data.timestamp)}`;
    
    // Update portfolio metrics
    const portfolio = data.portfolio;
    document.getElementById('totalValue').textContent = formatCurrency(portfolio.total_value);
    document.getElementById('cashBalance').textContent = formatCurrency(portfolio.cash_balance);
    document.getElementById('positionsValue').textContent = formatCurrency(portfolio.positions_value);
    
    const totalPnlElement = document.getElementById('totalPnl');
    totalPnlElement.textContent = formatCurrency(portfolio.total_pnl);
    totalPnlElement.className = portfolio.total_pnl >= 0 ? 'metric-value positive' : 'metric-value negative';
    
    // Update performance metrics
    const performance = data.performance;
    document.getElementById('totalTrades').textContent = performance.total_trades;
    document.getElementById('winRate').textContent = performance.win_rate.toFixed(1) + '%';
    
    const totalReturnElement = document.getElementById('totalReturn');
    totalReturnElement.textContent = formatPercent(performance.total_return);
    totalReturnElement.className = performance.total_return >= 0 ? 'metric-value positive' : 'metric-value negative';
    
    document.getElementById('sharpeRatio').textContent = performance.sharpe_ratio.toFixed(2);
    document.getElementById('winningTrades').textContent = performance.winning_trades;
    document.getElementById('losingTrades').textContent = performance.losing_trades;
    document.getElementById('maxDrawdown').textContent = performance.max_drawdown.toFixed(1) + '%';
    
    // Update open positions count
    document.getElementById('openPositions').textContent = data.positions.length;
    
    // Update positions table
    updatePositionsTable(data.positions, data.social_sentiment || {});
    
    // Update signals table
    updateSignalsTable(data.recent_signals);
    
    // Update trades table
    updateTradesTable(data.recent_trades);
    
    // Update chart
    updatePortfolioChart(portfolio.total_value);
    
    // Update ML predictions if available
    if (data.ml_predictions && data.ml_predictions.enabled) {
        updateMLPredictions(data.ml_predictions);
    }
}

// Update positions table
function updatePositionsTable(positions, socialSentiment) {
    const tbody = document.getElementById('positionsBody');
    
    if (positions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" style="text-align: center; color: #8b949e;">No open positions</td></tr>';
        return;
    }
    
    tbody.innerHTML = positions.map(pos => {
        const pnlClass = pos.pnl >= 0 ? 'positive' : 'negative';
        
        // Get social sentiment for this position
        const sentiment = socialSentiment[pos.symbol] || {};
        const sentimentScore = sentiment.score || 0.5;
        const sentimentEmoji = sentimentScore > 0.6 ? '🟢' : 
                              sentimentScore > 0.4 ? '⚪' : '🔴';
        const sentimentText = sentiment.sources && sentiment.sources.length > 0 
            ? `${sentimentEmoji} ${(sentimentScore * 100).toFixed(0)}%`
            : '⚫ N/A';
        
        // Format trailing stop
        let trailingStopText = '-';
        if (pos.trailing_stop) {
            trailingStopText = formatCurrency(pos.trailing_stop);
            if (pos.is_breakeven) {
                trailingStopText += ' 🛡️';  // Shield emoji for breakeven
            }
            if (pos.trail_percent) {
                trailingStopText = `<span title="Trail: ${pos.trail_percent.toFixed(1)}%, Highest: ${formatCurrency(pos.highest_price)}">${trailingStopText}</span>`;
            }
        }
        
        return `
            <tr>
                <td>${pos.symbol}</td>
                <td>${formatCurrency(pos.entry_price)}</td>
                <td>${formatCurrency(pos.current_price)}</td>
                <td>${pos.quantity.toFixed(8)}</td>
                <td class="${pnlClass}">${formatCurrency(pos.pnl)}</td>
                <td class="${pnlClass}">${formatPercent(pos.pnl_percent)}</td>
                <td>${formatCurrency(pos.stop_loss)}</td>
                <td>${trailingStopText}</td>
                <td>${formatCurrency(pos.take_profit)}</td>
                <td title="${sentiment.sources ? 'Sources: ' + sentiment.sources.join(', ') : 'No data'}">${sentimentText}</td>
            </tr>
        `;
    }).join('');
}

// Update signals table
function updateSignalsTable(signals) {
    const tbody = document.getElementById('signalsBody');
    
    if (signals.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align: center; color: #8b949e;">No recent signals</td></tr>';
        return;
    }
    
    tbody.innerHTML = signals.slice(0, 10).map(signal => {
        const scoreClass = signal.score >= 0.7 ? 'signal-high' : 
                          signal.score >= 0.5 ? 'signal-medium' : 'signal-low';
        return `
            <tr>
                <td class="timestamp">${formatTime(signal.timestamp)}</td>
                <td>${signal.symbol}</td>
                <td>${formatCurrency(signal.price)}</td>
                <td><span class="signal-badge ${scoreClass}">${(signal.score * 100).toFixed(0)}%</span></td>
            </tr>
        `;
    }).join('');
}

// Update trades table
function updateTradesTable(trades) {
    const tbody = document.getElementById('tradesBody');
    
    const closedTrades = trades.filter(t => t.exit_price);
    
    if (closedTrades.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; color: #8b949e;">No recent trades</td></tr>';
        return;
    }
    
    tbody.innerHTML = closedTrades.slice(0, 10).map(trade => {
        const pnlClass = trade.pnl >= 0 ? 'positive' : 'negative';
        const duration = calculateDuration(trade.entry_time, trade.exit_time);
        return `
            <tr>
                <td>${trade.symbol}</td>
                <td>${formatCurrency(trade.entry_price)}</td>
                <td>${formatCurrency(trade.exit_price)}</td>
                <td class="${pnlClass}">${formatCurrency(trade.pnl)}</td>
                <td class="${pnlClass}">${formatPercent(trade.pnl_percent)}</td>
                <td>${duration}</td>
            </tr>
        `;
    }).join('');
}

// Update portfolio chart
function updatePortfolioChart(value) {
    const now = new Date();
    const timeLabel = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    
    // Add new data point
    portfolioData.labels.push(timeLabel);
    portfolioData.datasets[0].data.push(value);
    
    // Keep only last 50 data points
    if (portfolioData.labels.length > 50) {
        portfolioData.labels.shift();
        portfolioData.datasets[0].data.shift();
    }
    
    if (portfolioChart) {
        portfolioChart.update();
    }
}

// Initialize chart
function initChart() {
    const ctx = document.getElementById('portfolioChart').getContext('2d');
    
    portfolioChart = new Chart(ctx, {
        type: 'line',
        data: portfolioData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        label: function(context) {
                            return 'Value: ' + formatCurrency(context.parsed.y);
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        color: '#30363d'
                    },
                    ticks: {
                        color: '#8b949e',
                        maxRotation: 0,
                        autoSkip: true,
                        maxTicksLimit: 10
                    }
                },
                y: {
                    grid: {
                        color: '#30363d'
                    },
                    ticks: {
                        color: '#8b949e',
                        callback: function(value) {
                            return formatCurrency(value);
                        }
                    }
                }
            },
            interaction: {
                mode: 'nearest',
                axis: 'x',
                intersect: false
            }
        }
    });
}

// Load initial data
async function loadInitialData() {
    try {
        const response = await fetch('/api/dashboard');
        const data = await response.json();
        updateDashboard(data);
    } catch (error) {
        console.error('Error loading initial data:', error);
    }
}

// ML Prediction Functions
let pricePredictionChart = null;

function updateMLPredictions(mlData) {
    // Show ML section
    document.getElementById('mlSection').style.display = 'block';
    
    // Update price prediction
    if (mlData.price_prediction) {
        updatePricePrediction(mlData.price_prediction);
    }
    
    // Update patterns
    if (mlData.patterns) {
        updatePatternList(mlData.patterns);
    }
    
    // Update sentiment
    if (mlData.sentiment) {
        updateMLSentiment(mlData.sentiment);
    }
    
    // Update recommendation
    if (mlData.recommendation) {
        updateMLRecommendation(mlData.recommendation);
    }
    
    // Update anomalies
    if (mlData.anomalies && mlData.anomalies.length > 0) {
        updateAnomalyAlerts(mlData.anomalies);
    }
    
    // Update overall ML confidence
    const confidence = (mlData.ml_confidence * 100).toFixed(0);
    document.getElementById('mlConfidence').textContent = `Confidence: ${confidence}%`;
}

function updatePricePrediction(prediction) {
    // Update direction text
    const directionEl = document.getElementById('mlDirection');
    directionEl.textContent = prediction.predicted_direction.toUpperCase();
    
    // Set color based on direction
    if (prediction.predicted_direction === 'up') {
        directionEl.style.color = '#3fb950';
    } else if (prediction.predicted_direction === 'down') {
        directionEl.style.color = '#da3633';
    } else {
        directionEl.style.color = '#8b949e';
    }
    
    // Update chart
    const ctx = document.getElementById('pricePredictionChart').getContext('2d');
    
    if (pricePredictionChart) {
        pricePredictionChart.destroy();
    }
    
    pricePredictionChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Up', 'Down', 'Sideways'],
            datasets: [{
                data: [
                    (prediction.up_probability * 100).toFixed(1),
                    (prediction.down_probability * 100).toFixed(1),
                    (prediction.sideways_probability * 100).toFixed(1)
                ],
                backgroundColor: [
                    '#3fb950',
                    '#da3633',
                    '#8b949e'
                ],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#c9d1d9',
                        padding: 10
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.label + ': ' + context.parsed + '%';
                        }
                    }
                }
            }
        }
    });
}

function updatePatternList(patterns) {
    const patternListEl = document.getElementById('patternList');
    
    const detectedPatterns = Object.entries(patterns)
        .filter(([_, data]) => data.detected)
        .sort((a, b) => b[1].confidence - a[1].confidence);
    
    if (detectedPatterns.length === 0) {
        patternListEl.innerHTML = '<p style="color: #8b949e;">No patterns detected</p>';
        return;
    }
    
    patternListEl.innerHTML = detectedPatterns.map(([name, data]) => {
        const directionColor = data.direction === 'bullish' ? '#3fb950' : 
                              data.direction === 'bearish' ? '#da3633' : '#8b949e';
        
        return `
            <div class="pattern-item">
                <span>${name.replace(/_/g, ' ').toUpperCase()}</span>
                <div>
                    <span style="color: ${directionColor}; margin-right: 10px;">
                        ${data.direction.toUpperCase()}
                    </span>
                    <span class="pattern-confidence">
                        ${(data.confidence * 100).toFixed(0)}%
                    </span>
                </div>
            </div>
        `;
    }).join('');
}

function updateMLSentiment(sentiment) {
    const scoreEl = document.getElementById('mlSentimentScore');
    const labelEl = document.getElementById('mlSentimentLabel');
    const samplesEl = document.getElementById('mlSentimentSamples');
    
    const score = sentiment.overall || 0;
    scoreEl.textContent = score > 0 ? `+${score.toFixed(2)}` : score.toFixed(2);
    
    if (score > 0.2) {
        scoreEl.style.color = '#3fb950';
        labelEl.textContent = 'POSITIVE';
        labelEl.style.color = '#3fb950';
    } else if (score < -0.2) {
        scoreEl.style.color = '#da3633';
        labelEl.textContent = 'NEGATIVE';
        labelEl.style.color = '#da3633';
    } else {
        scoreEl.style.color = '#8b949e';
        labelEl.textContent = 'NEUTRAL';
        labelEl.style.color = '#8b949e';
    }
    
    samplesEl.textContent = `${sentiment.sample_size || 0} samples`;
}

function updateMLRecommendation(recommendation) {
    const actionEl = document.getElementById('mlAction');
    const strengthEl = document.getElementById('mlStrength');
    const reasonsEl = document.getElementById('mlReasons');
    
    actionEl.textContent = recommendation.action;
    
    if (recommendation.action === 'BUY') {
        actionEl.style.color = '#3fb950';
    } else if (recommendation.action === 'SELL') {
        actionEl.style.color = '#da3633';
    } else {
        actionEl.style.color = '#8b949e';
    }
    
    strengthEl.textContent = `Strength: ${(recommendation.strength * 100).toFixed(0)}%`;
    
    if (recommendation.reasons && recommendation.reasons.length > 0) {
        reasonsEl.innerHTML = recommendation.reasons
            .slice(0, 3)
            .map(reason => `• ${reason}`)
            .join('<br>');
    }
}

function updateAnomalyAlerts(anomalies) {
    const alertsEl = document.getElementById('anomalyAlerts');
    
    if (anomalies.length === 0) {
        alertsEl.innerHTML = '';
        return;
    }
    
    alertsEl.innerHTML = `
        <div class="anomaly-alert">
            <strong>⚠️ Anomalies Detected:</strong><br>
            ${anomalies.slice(0, 3).map(a => 
                `• ${a.type} (Score: ${a.score.toFixed(2)})`
            ).join('<br>')}
        </div>
    `;
}

// Initialize everything when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    initChart();
    loadInitialData();
    connectWebSocket();
});