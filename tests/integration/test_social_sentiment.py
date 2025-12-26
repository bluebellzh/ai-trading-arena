#!/usr/bin/env python3
"""
Test script for social sentiment APIs
Run this after setting up your API keys in .env
"""
import sys
from pathlib import Path
# Add project root to path (go up 2 levels from tests/integration/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data_collection.social_sentiment import SocialSentimentAnalyzer
from datetime import datetime
import json


def test_social_apis():
    print("="*60)
    print("SOCIAL SENTIMENT API TEST")
    print("="*60)
    print(f"Time: {datetime.now()}")
    print()
    
    # Initialize analyzer
    analyzer = SocialSentimentAnalyzer()
    
    # Test symbols
    test_symbols = ["BTC/USDT", "ETH/USDT"]
    
    for symbol in test_symbols:
        print(f"\n{'='*60}")
        print(f"Testing {symbol}")
        print(f"{'='*60}")
        
        # Test Twitter
        print("\n📱 Twitter API:")
        if analyzer.twitter_enabled:
            twitter = analyzer.get_twitter_sentiment(symbol)
            if twitter:
                print(f"✅ Status: Connected")
                print(f"   Sentiment Score: {twitter['sentiment_score']:.3f}")
                print(f"   Tweet Count: {twitter['tweet_count']}")
                print(f"   Total Engagement: {twitter['total_engagement']:,}")
            else:
                print("❌ Status: No data returned")
        else:
            print("❌ Status: Not configured (missing TWITTER_BEARER_TOKEN)")
        
        # Test Reddit
        print("\n🤖 Reddit API:")
        if analyzer.reddit_enabled:
            reddit = analyzer.get_reddit_sentiment(symbol)
            if reddit:
                print(f"✅ Status: Connected")
                print(f"   Sentiment Score: {reddit['sentiment_score']:.3f}")
                print(f"   Post Count: {reddit['post_count']}")
                print(f"   Total Score: {reddit['total_score']:,}")
            else:
                print("❌ Status: No data returned")
        else:
            print("❌ Status: Not configured (missing Reddit credentials)")
        
        # Test CryptoPanic
        print("\n📰 CryptoPanic API:")
        if analyzer.cryptopanic_enabled:
            news = analyzer.get_cryptopanic_sentiment(symbol)
            if news:
                print(f"✅ Status: Connected")
                print(f"   Sentiment Score: {news['sentiment_score']:.3f}")
                print(f"   Bullish Ratio: {news['bullish_ratio']:.2%}")
                print(f"   News Count: {news['news_count']}")
            else:
                print("❌ Status: No data returned")
        else:
            print("❌ Status: Not configured (missing CRYPTOPANIC_API_KEY)")
        
        # Combined sentiment
        print("\n🔄 Combined Sentiment:")
        combined = analyzer.get_combined_sentiment(symbol)
        print(f"   Social Score: {combined['social_score']:.3f} ", end="")
        
        # Interpret score
        if combined['social_score'] > 0.7:
            print("(🟢 Bullish)")
        elif combined['social_score'] > 0.6:
            print("(🟡 Slightly Bullish)")
        elif combined['social_score'] > 0.4:
            print("(⚪ Neutral)")
        elif combined['social_score'] > 0.3:
            print("(🟡 Slightly Bearish)")
        else:
            print("(🔴 Bearish)")
        
        print(f"   Sources Used: {', '.join(combined['sources_used']) if combined['sources_used'] else 'None'}")
    
    # Summary
    print(f"\n{'='*60}")
    print("CONFIGURATION SUMMARY")
    print(f"{'='*60}")
    
    config_status = []
    if analyzer.twitter_enabled:
        config_status.append("✅ Twitter")
    else:
        config_status.append("❌ Twitter")
    
    if analyzer.reddit_enabled:
        config_status.append("✅ Reddit")
    else:
        config_status.append("❌ Reddit")
    
    if analyzer.cryptopanic_enabled:
        config_status.append("✅ CryptoPanic")
    else:
        config_status.append("❌ CryptoPanic")
    
    print("API Status: " + " | ".join(config_status))
    
    # Instructions if not all configured
    missing = []
    if not analyzer.twitter_enabled:
        missing.append("TWITTER_BEARER_TOKEN")
    if not analyzer.reddit_enabled:
        missing.append("REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT")
    if not analyzer.cryptopanic_enabled:
        missing.append("CRYPTOPANIC_API_KEY")
    
    if missing:
        print("\n⚠️  Missing API Keys:")
        for m in missing:
            print(f"   - {m}")
        print("\n📖 See SOCIAL_SENTIMENT_API_GUIDE.md for setup instructions")
    else:
        print("\n✅ All APIs configured successfully!")
    
    # Test caching
    print(f"\n{'='*60}")
    print("CACHE TEST")
    print(f"{'='*60}")
    print("Testing cache (making same request again)...")
    
    import time
    start = time.time()
    analyzer.get_combined_sentiment("BTC/USDT")
    first_call = time.time() - start
    
    start = time.time()
    analyzer.get_combined_sentiment("BTC/USDT")
    second_call = time.time() - start
    
    print(f"First call: {first_call:.3f}s")
    print(f"Second call (cached): {second_call:.3f}s")
    print(f"Speed improvement: {first_call/second_call:.1f}x faster")


if __name__ == "__main__":
    test_social_apis()