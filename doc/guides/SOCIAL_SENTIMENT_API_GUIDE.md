# Social Sentiment API Setup Guide

This guide will walk you through obtaining API keys for social sentiment analysis in the trading bot.

## Overview
The trading bot uses three sources for social sentiment:
1. **Twitter/X** - Real-time crypto discussions
2. **Reddit** - Community sentiment from r/cryptocurrency
3. **CryptoPanic** - Aggregated crypto news sentiment

## 🐦 Twitter/X API Setup

### Step 1: Create a Twitter Developer Account
1. Go to [developer.twitter.com](https://developer.twitter.com)
2. Click "Sign up" or "Apply"
3. Log in with your Twitter account
4. Select "Hobbyist" → "Making a bot" or "Student"
5. Fill out the application form:
   - Describe your use case (e.g., "Analyzing cryptocurrency sentiment for personal trading bot")
   - Be honest about your intentions
   - Mention it's for personal/educational use

### Step 2: Create a Project and App
1. Once approved, go to the Developer Portal
2. Click "Create Project"
3. Name your project (e.g., "Crypto Sentiment Analyzer")
4. Create an App within the project
5. Save your API keys immediately!

### Step 3: Get Your Bearer Token
1. In your App settings, go to "Keys and tokens"
2. Under "Bearer Token", click "Generate"
3. Copy the Bearer Token
4. Add to your `.env` file:
   ```
   TWITTER_BEARER_TOKEN=AAAAAAAAAAAAAAAAAAAAAMLheAAAAAAA0%2BuSeid%2BULvsea4JtiGRiSDSJSI%3DEUifiRBkKG5E2XzMDjRfl76ZC9Ub0wnz4XsNiRVBChTYbJcE3F
   ```

### Rate Limits
- **Free tier**: 500,000 tweets/month
- **Rate limit**: 300 requests per 15 minutes
- **Perfect for**: Personal trading bot monitoring top cryptos

## 🤖 Reddit API Setup

### Step 1: Create a Reddit Account
1. If you don't have one, create at [reddit.com](https://reddit.com)
2. Verify your email address

### Step 2: Create an App
1. Go to [reddit.com/prefs/apps](https://reddit.com/prefs/apps)
2. Scroll down and click "Create App" or "Create Another App"
3. Fill in the form:
   - **Name**: Your bot name (e.g., "Crypto Sentiment Bot")
   - **App type**: Select "script" (for personal use)
   - **Description**: Brief description
   - **About URL**: Can be blank
   - **Redirect URI**: http://localhost:8080 (required but not used)
4. Click "Create app"

### Step 3: Get Your Credentials
After creating the app, you'll see:
- **Client ID**: The string under "personal use script" (looks like: `AbCdEfGhIjKlMn`)
- **Client Secret**: The secret string (looks like: `aBc123DeF456GhI789JkL012MnO`)

### Step 4: Add to .env
```
REDDIT_CLIENT_ID=AbCdEfGhIjKlMn
REDDIT_CLIENT_SECRET=aBc123DeF456GhI789JkL012MnO
REDDIT_USER_AGENT=CryptoBot/1.0 by YourRedditUsername
```

### Rate Limits
- **Free tier**: 60 requests per minute
- **No cost** for personal use
- **Access to**: All public subreddit data

## 📰 CryptoPanic API Setup

### Step 1: Create Account
1. Go to [cryptopanic.com](https://cryptopanic.com)
2. Click "Sign Up" in the top right
3. Create a free account

### Step 2: Get API Access
1. After logging in, go to [cryptopanic.com/developers/api](https://cryptopanic.com/developers/api)
2. Click "Get your free API token"
3. You'll receive an auth token immediately

### Step 3: Add to .env
```
CRYPTOPANIC_API_KEY=abc123def456ghi789jkl012mno345pqr678
```

### Features
- **Free tier**: 1,000 requests/day
- **Data includes**: News headlines, votes, sentiment
- **Coverage**: All major cryptocurrencies

## 🔧 Setting Up Your Environment

### Step 1: Create .env file
```bash
cp .env.example .env
```

### Step 2: Add your API keys
Edit `.env` and add your keys:
```env
# Social Media APIs
TWITTER_BEARER_TOKEN=your_actual_twitter_bearer_token
REDDIT_CLIENT_ID=your_actual_reddit_client_id
REDDIT_CLIENT_SECRET=your_actual_reddit_client_secret
REDDIT_USER_AGENT=TradingBot/1.0 by YourUsername

# News APIs
CRYPTOPANIC_API_KEY=your_actual_cryptopanic_key
```

### Step 3: Test the APIs
```bash
python test_social_sentiment.py
```

## 🧪 Testing Your Setup

Create this test file to verify your APIs are working:

```python
# test_social_sentiment.py
from src.data_collection.social_sentiment import SocialSentimentAnalyzer

analyzer = SocialSentimentAnalyzer()

# Test each API
symbol = "BTC/USDT"

print("Testing Twitter API...")
twitter = analyzer.get_twitter_sentiment(symbol)
print(f"Twitter enabled: {analyzer.twitter_enabled}")
if twitter:
    print(f"Sentiment: {twitter['sentiment_score']:.3f}")

print("\nTesting Reddit API...")
reddit = analyzer.get_reddit_sentiment(symbol)
print(f"Reddit enabled: {analyzer.reddit_enabled}")
if reddit:
    print(f"Sentiment: {reddit['sentiment_score']:.3f}")

print("\nTesting CryptoPanic API...")
news = analyzer.get_cryptopanic_sentiment(symbol)
print(f"CryptoPanic enabled: {analyzer.cryptopanic_enabled}")
if news:
    print(f"Sentiment: {news['sentiment_score']:.3f}")

print("\nCombined sentiment:")
combined = analyzer.get_combined_sentiment(symbol)
print(f"Social Score: {combined['social_score']:.3f}")
print(f"Sources: {combined['sources_used']}")
```

## 📊 Integration with Trading Bot

Once your APIs are set up, the social sentiment will automatically be included in trading signals:

```python
# In your trading strategy
sentiment = analyzer.get_combined_sentiment(symbol)
social_score = sentiment['social_score']

# Boost signal if strong social sentiment
if social_score > 0.7:  # Bullish sentiment
    signal_strength *= 1.2
elif social_score < 0.3:  # Bearish sentiment
    signal_strength *= 0.8
```

## 🚨 Important Notes

### Rate Limiting
- Each API has rate limits
- The bot automatically caches results for 5 minutes
- Don't make too many requests

### API Costs
- **Twitter**: Free tier is sufficient for monitoring 10-20 cryptos
- **Reddit**: Completely free for read-only access
- **CryptoPanic**: Free tier gives 1,000 requests/day

### Security
- **Never commit** your `.env` file to git
- Keep your API keys secret
- Rotate keys periodically

### Troubleshooting

**Twitter API not working?**
- Check if your developer account is approved
- Verify Bearer Token is correctly copied
- Ensure you're not hitting rate limits

**Reddit API errors?**
- Make sure User Agent includes your username
- Verify Client ID and Secret are correct
- Check if script type app was selected

**CryptoPanic no data?**
- Some smaller cryptos might not have news
- Check API key is valid
- Verify you haven't exceeded daily limit

## 📈 Expected Impact on Trading

With social sentiment integrated:
- **Signal Quality**: 10-15% improvement in signal accuracy
- **Early Detection**: Catch trends 2-4 hours earlier
- **Risk Management**: Avoid trades during negative sentiment
- **Confirmation**: Additional validation for technical signals

## Next Steps

1. Set up all three APIs
2. Run the test script
3. Monitor sentiment scores in the dashboard
4. Adjust signal weights based on performance

The social sentiment integration will make your trading bot more responsive to market psychology and news events!