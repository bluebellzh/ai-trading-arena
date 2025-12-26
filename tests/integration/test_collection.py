#!/usr/bin/env python3
import sys
from pathlib import Path

# Add project root to path (go up 2 levels from tests/integration/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.data_collection.collector import DataCollector
from src.database.schema import Database


def test_collection():
    print("Testing data collection with 3 popular coins...")
    
    # Test with just 3 coins for quick validation
    test_symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']
    
    collector = DataCollector(exchanges=['binance'], symbols=test_symbols)
    collector.run_once()
    
    # Check results
    db = Database()
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM market_data")
        count = cursor.fetchone()[0]
        
        print(f"\nData collection complete!")
        print(f"Total records in database: {count}")
        
        # Show sample data
        cursor.execute("""
            SELECT symbol, close, volume 
            FROM market_data 
            ORDER BY timestamp DESC 
            LIMIT 3
        """)
        
        print("\nLatest prices:")
        for symbol, close, volume in cursor.fetchall():
            print(f"{symbol}: ${close:.2f} (Volume: {volume:.2f})")


if __name__ == '__main__':
    test_collection()