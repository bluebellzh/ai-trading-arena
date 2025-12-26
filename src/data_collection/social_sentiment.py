import os
import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict
import requests

# For Twitter (using requests for simplicity, can upgrade to tweepy if needed)
# For Reddit
import praw
# For sentiment analysis
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import TextBlob

from dotenv import load_dotenv

load_dotenv()


class SocialSentimentAnalyzer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self.cache = {}  # Simple in-memory cache
        self.cache_duration = 300  # 5 minutes
        
        # Initialize APIs if credentials available
        self.twitter_enabled = bool(os.getenv('TWITTER_BEARER_TOKEN'))
        self.reddit_enabled = self._init_reddit()
        self.cryptopanic_enabled = bool(os.getenv('CRYPTOPANIC_API_KEY'))
        
    def _init_reddit(self) -> bool:
        """Initialize Reddit API if credentials available"""
        try:
            if all([os.getenv('REDDIT_CLIENT_ID'), 
                   os.getenv('REDDIT_CLIENT_SECRET'),
                   os.getenv('REDDIT_USER_AGENT')]):
                self.reddit = praw.Reddit(
                    client_id=os.getenv('REDDIT_CLIENT_ID'),
                    client_secret=os.getenv('REDDIT_CLIENT_SECRET'),
                    user_agent=os.getenv('REDDIT_USER_AGENT')
                )
                return True
        except Exception as e:
            self.logger.warning(f"Reddit API initialization failed: {e}")
        return False
    
    def _get_cache_key(self, source: str, symbol: str) -> str:
        """Generate cache key"""
        return f"{source}:{symbol}"
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cached data is still valid"""
        if key not in self.cache:
            return False
        cached_time = self.cache[key].get('timestamp', 0)
        return (time.time() - cached_time) < self.cache_duration
    
    def get_twitter_sentiment(self, symbol: str) -> Optional[Dict]:
        """Get Twitter sentiment for a cryptocurrency"""
        cache_key = self._get_cache_key('twitter', symbol)
        
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]['data']
        
        if not self.twitter_enabled:
            return None
        
        try:
            # Remove /USDT suffix for social media queries
            coin_symbol = symbol.split('/')[0]
            
            # Twitter API v2 endpoint
            url = "https://api.twitter.com/2/tweets/search/recent"
            headers = {
                "Authorization": f"Bearer {os.getenv('TWITTER_BEARER_TOKEN')}"
            }
            params = {
                "query": f"#{coin_symbol} OR {coin_symbol} cryptocurrency -is:retweet lang:en",
                "max_results": 10,  # Reduced to work with free tier limits
                "tweet.fields": "created_at,public_metrics"
            }
            
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 429:
                # Rate limited - return neutral sentiment instead of None
                self.logger.warning(f"Twitter API rate limited")
                return {
                    'platform': 'twitter',
                    'symbol': symbol,
                    'sentiment_score': 0.0,  # Neutral
                    'tweet_count': 0,
                    'total_engagement': 0,
                    'timestamp': datetime.now().isoformat(),
                    'note': 'Rate limited - using neutral sentiment'
                }
            
            if response.status_code != 200:
                self.logger.warning(f"Twitter API error: {response.status_code}")
                return None
            
            data = response.json()
            tweets = data.get('data', [])
            
            if not tweets:
                return None
            
            # Analyze sentiment
            sentiments = []
            total_engagement = 0
            
            for tweet in tweets:
                text = tweet.get('text', '')
                metrics = tweet.get('public_metrics', {})
                engagement = (metrics.get('retweet_count', 0) + 
                            metrics.get('like_count', 0) + 
                            metrics.get('reply_count', 0))
                
                # VADER sentiment
                scores = self.sentiment_analyzer.polarity_scores(text)
                sentiments.append({
                    'compound': scores['compound'],
                    'engagement': engagement
                })
                total_engagement += engagement
            
            # Calculate weighted sentiment
            if total_engagement > 0:
                weighted_sentiment = sum(
                    s['compound'] * s['engagement'] for s in sentiments
                ) / total_engagement
            else:
                weighted_sentiment = sum(s['compound'] for s in sentiments) / len(sentiments)
            
            result = {
                'platform': 'twitter',
                'symbol': symbol,
                'sentiment_score': weighted_sentiment,
                'tweet_count': len(tweets),
                'total_engagement': total_engagement,
                'timestamp': datetime.now().isoformat()
            }
            
            # Cache result
            self.cache[cache_key] = {
                'data': result,
                'timestamp': time.time()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error getting Twitter sentiment for {symbol}: {e}")
            return None
    
    def get_reddit_sentiment(self, symbol: str) -> Optional[Dict]:
        """Get Reddit sentiment from r/cryptocurrency"""
        cache_key = self._get_cache_key('reddit', symbol)
        
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]['data']
        
        if not self.reddit_enabled:
            return None
        
        try:
            coin_symbol = symbol.split('/')[0]
            subreddit = self.reddit.subreddit('cryptocurrency')
            
            # Search for mentions
            posts = []
            sentiments = []
            total_score = 0
            
            # Search in hot posts
            for submission in subreddit.hot(limit=50):
                if coin_symbol.upper() in submission.title.upper() or \
                   coin_symbol.upper() in submission.selftext.upper():
                    posts.append(submission)
            
            # Search in new posts
            for submission in subreddit.new(limit=50):
                if coin_symbol.upper() in submission.title.upper() or \
                   coin_symbol.upper() in submission.selftext.upper():
                    if submission not in posts:
                        posts.append(submission)
            
            for post in posts:
                # Combine title and text
                text = f"{post.title} {post.selftext}"
                
                # VADER sentiment
                scores = self.sentiment_analyzer.polarity_scores(text)
                
                # Weight by post score
                weight = max(1, post.score)
                sentiments.append({
                    'compound': scores['compound'],
                    'weight': weight
                })
                total_score += weight
            
            if not sentiments:
                return None
            
            # Calculate weighted sentiment
            weighted_sentiment = sum(
                s['compound'] * s['weight'] for s in sentiments
            ) / total_score
            
            result = {
                'platform': 'reddit',
                'symbol': symbol,
                'sentiment_score': weighted_sentiment,
                'post_count': len(posts),
                'total_score': total_score,
                'timestamp': datetime.now().isoformat()
            }
            
            # Cache result
            self.cache[cache_key] = {
                'data': result,
                'timestamp': time.time()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error getting Reddit sentiment for {symbol}: {e}")
            return None
    
    def get_cryptopanic_sentiment(self, symbol: str) -> Optional[Dict]:
        """Get news sentiment from CryptoPanic"""
        cache_key = self._get_cache_key('cryptopanic', symbol)
        
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]['data']
        
        if not self.cryptopanic_enabled:
            return None
        
        try:
            coin_symbol = symbol.split('/')[0]
            
            # CryptoPanic API
            url = "https://cryptopanic.com/api/v1/posts/"
            params = {
                'auth_token': os.getenv('CRYPTOPANIC_API_KEY'),
                'currencies': coin_symbol,
                'filter': 'hot',
                'public': 'true'
            }
            
            response = requests.get(url, params=params)
            
            if response.status_code != 200:
                self.logger.warning(f"CryptoPanic API error: {response.status_code}")
                return None
            
            data = response.json()
            news_items = data.get('results', [])
            
            if not news_items:
                return None
            
            # Analyze sentiment
            sentiments = []
            total_votes = 0
            
            for item in news_items:
                title = item.get('title', '')
                votes = item.get('votes', {})
                
                # TextBlob sentiment
                blob = TextBlob(title)
                sentiment = blob.sentiment.polarity
                
                # Weight by votes
                weight = votes.get('positive', 0) + votes.get('negative', 0) + 1
                sentiments.append({
                    'sentiment': sentiment,
                    'weight': weight,
                    'votes': votes
                })
                total_votes += weight
            
            # Calculate weighted sentiment
            weighted_sentiment = sum(
                s['sentiment'] * s['weight'] for s in sentiments
            ) / total_votes
            
            # Calculate bullish/bearish ratio from votes
            total_positive = sum(s['votes'].get('positive', 0) for s in sentiments)
            total_negative = sum(s['votes'].get('negative', 0) for s in sentiments)
            
            if total_positive + total_negative > 0:
                bullish_ratio = total_positive / (total_positive + total_negative)
            else:
                bullish_ratio = 0.5
            
            result = {
                'platform': 'cryptopanic',
                'symbol': symbol,
                'sentiment_score': weighted_sentiment,
                'bullish_ratio': bullish_ratio,
                'news_count': len(news_items),
                'timestamp': datetime.now().isoformat()
            }
            
            # Cache result
            self.cache[cache_key] = {
                'data': result,
                'timestamp': time.time()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error getting CryptoPanic sentiment for {symbol}: {e}")
            return None
    
    def get_combined_sentiment(self, symbol: str) -> Dict:
        """Get combined sentiment score from all sources"""
        twitter = self.get_twitter_sentiment(symbol)
        reddit = self.get_reddit_sentiment(symbol)
        news = self.get_cryptopanic_sentiment(symbol)
        
        # Collect available scores
        scores = []
        sources = []
        
        if twitter:
            scores.append(twitter['sentiment_score'])
            sources.append('twitter')
        
        if reddit:
            scores.append(reddit['sentiment_score'])
            sources.append('reddit')
        
        if news:
            scores.append(news['sentiment_score'])
            sources.append('cryptopanic')
        
        # Calculate combined score
        if scores:
            combined_score = sum(scores) / len(scores)
            
            # Normalize to 0-1 range
            normalized_score = (combined_score + 1) / 2
        else:
            normalized_score = 0.5  # Neutral if no data
        
        return {
            'symbol': symbol,
            'social_score': normalized_score,
            'sources_used': sources,
            'twitter': twitter,
            'reddit': reddit,
            'cryptopanic': news,
            'timestamp': datetime.now().isoformat()
        }