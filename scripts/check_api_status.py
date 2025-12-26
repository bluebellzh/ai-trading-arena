#!/usr/bin/env python3
"""Quick API status check"""
import os
from dotenv import load_dotenv

load_dotenv()

print("\n🔐 API Configuration Status")
print("=" * 40)

# Check each API
apis = [
    ("Twitter/X", "TWITTER_BEARER_TOKEN"),
    ("Reddit", "REDDIT_CLIENT_ID"),
    ("Reddit Secret", "REDDIT_CLIENT_SECRET"),
    ("Reddit UA", "REDDIT_USER_AGENT"),
    ("CryptoPanic", "CRYPTOPANIC_API_KEY"),
]

configured = 0
total = 0

for name, env_var in apis:
    value = os.getenv(env_var)
    if env_var != "REDDIT_USER_AGENT":  # Don't count user agent in total
        total += 1
    
    if value and value != f"your_{env_var.lower()}_here":
        print(f"✅ {name:<15} Configured")
        if env_var != "REDDIT_USER_AGENT":
            configured += 1
    else:
        print(f"❌ {name:<15} Not configured")

print("=" * 40)
print(f"Status: {configured}/{total} APIs configured")

if configured == 0:
    print("\n📖 To set up APIs, see:")
    print("   SOCIAL_SENTIMENT_API_GUIDE.md")
elif configured < total:
    print("\n💡 Some APIs missing. Social sentiment")
    print("   will use available sources only.")
else:
    print("\n✨ All APIs configured! Social sentiment")
    print("   will use all available sources.")

print("\n🧪 To test APIs: python test_social_sentiment.py")