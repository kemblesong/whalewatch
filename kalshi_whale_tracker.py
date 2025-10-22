#!/usr/bin/env python3
"""
Kalshi Whale Trade Tracker
Monitors and identifies large trades on Kalshi prediction markets
"""

import requests
import json
import time
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Optional
import logging
from dataclasses import dataclass
from collections import defaultdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class WhaleAlert:
    """Represents a whale trade alert"""
    timestamp: datetime
    market_ticker: str
    market_title: str
    side: str  # 'yes' or 'no'
    volume: int
    price: float
    estimated_value: float
    price_impact: float
    trader_id: Optional[str] = None


class KalshiAPI:
    """Handles all Kalshi API interactions"""
    
    BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
    
    def __init__(self, email: str, password: str):
        self.session = requests.Session()
        self.token = None
        self.authenticate(email, password)
    
    def authenticate(self, email: str, password: str):
        """Authenticate with Kalshi API"""
        response = self.session.post(
            f"{self.BASE_URL}/login",
            json={"email": email, "password": password}
        )
        if response.status_code == 200:
            self.token = response.json().get('token')
            self.session.headers.update({'Authorization': f'Bearer {self.token}'})
            logger.info("Successfully authenticated with Kalshi")
        else:
            raise Exception(f"Authentication failed: {response.status_code}")
    
    def get_markets(self, limit: int = 100) -> list[dict[str, Any]]:
        """Get list of active markets"""
        response = self.session.get(
            f"{self.BASE_URL}/markets",
            params={"limit": limit, "status": "active"}
        )
        if response.status_code == 200:
            return response.json().get('markets', [])
        return []
    
    def get_market_orderbook(self, ticker: str) -> dict[str, Any]:
        """Get current orderbook for a market"""
        response = self.session.get(
            f"{self.BASE_URL}/markets/{ticker}/orderbook"
        )
        if response.status_code == 200:
            return response.json()
        return {}
    
    def get_market_history(self, ticker: str, limit: int = 100) -> list[dict[str, Any]]:
        """Get recent trades for a market"""
        response = self.session.get(
            f"{self.BASE_URL}/markets/{ticker}/trades",
            params={"limit": limit}
        )
        if response.status_code == 200:
            return response.json().get('trades', [])
        return []
    
    def get_market_details(self, ticker: str) -> dict[str, Any]:
        """Get detailed information about a market"""
        response = self.session.get(
            f"{self.BASE_URL}/markets/{ticker}"
        )
        if response.status_code == 200:
            return response.json().get('market', {})
        return {}


class WhaleTracker:
    """Main whale tracking logic"""
    
    def __init__(self, api: KalshiAPI, db_path: str = "kalshi_whales.db"):
        self.api = api
        self.db_path = db_path
        self.init_database()
        self.whale_thresholds = {
            'default': 1000,  # $1000 USD default threshold
            'high_volume': 5000,  # For high-volume markets
            'low_volume': 500  # For low-volume markets
        }
        self.market_cache = {}
        self.last_trade_ids = defaultdict(set)
    
    def init_database(self):
        """Initialize SQLite database for storing whale trades"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS whale_trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                market_ticker TEXT,
                market_title TEXT,
                side TEXT,
                volume INTEGER,
                price REAL,
                estimated_value REAL,
                price_impact REAL,
                trader_id TEXT,
                alert_sent BOOLEAN DEFAULT 0
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS market_stats (
                market_ticker TEXT PRIMARY KEY,
                avg_trade_size REAL,
                total_volume INTEGER,
                last_updated DATETIME
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def calculate_whale_threshold(self, market_ticker: str) -> float:
        """Calculate dynamic whale threshold based on market activity"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT avg_trade_size, total_volume 
            FROM market_stats 
            WHERE market_ticker = ?
        ''', (market_ticker,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result and result[0]:
            avg_size = result[0]
            # Whale threshold is 10x average trade size or default, whichever is higher
            return max(avg_size * 10, self.whale_thresholds['default'])
        
        return self.whale_thresholds['default']
    
    def update_market_stats(self, market_ticker: str, trades: list[dict[str, Any]]):
        """Update market statistics for dynamic threshold calculation"""
        if not trades:
            return
        
        total_volume = sum(t.get('volume', 0) for t in trades)
        avg_size = total_volume / len(trades) if trades else 0
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO market_stats 
            (market_ticker, avg_trade_size, total_volume, last_updated)
            VALUES (?, ?, ?, ?)
        ''', (market_ticker, avg_size, total_volume, datetime.now()))
        
        conn.commit()
        conn.close()
    
    def calculate_price_impact(self, market_ticker: str, trade: dict[str, Any]) -> float:
        """Calculate the price impact of a trade"""
        orderbook = self.api.get_market_orderbook(market_ticker)
        
        if not orderbook:
            return 0.0
        
        side = trade.get('side', 'yes')
        price = trade.get('price', 0)
        
        if side == 'yes':
            best_bid = orderbook.get('yes', {}).get('best_bid', 0)
            best_ask = orderbook.get('yes', {}).get('best_ask', 0)
        else:
            best_bid = orderbook.get('no', {}).get('best_bid', 0)
            best_ask = orderbook.get('no', {}).get('best_ask', 0)
        
        mid_price = (best_bid + best_ask) / 2 if (best_bid and best_ask) else price
        
        # Calculate percentage price impact
        impact = abs(price - mid_price) / mid_price * 100 if mid_price else 0
        
        return impact
    
    def identify_whale_trades(self, market_ticker: str, trades: list[dict[str, Any]]) -> list[WhaleAlert]:
        """Identify whale trades from a list of trades"""
        whale_alerts = []
        threshold = self.calculate_whale_threshold(market_ticker)
        
        # Get market details for title
        market_details = self.api.get_market_details(market_ticker)
        market_title = market_details.get('title', market_ticker)
        
        for trade in trades:
            trade_id = trade.get('trade_id')
            
            # Skip if we've already processed this trade
            if trade_id in self.last_trade_ids[market_ticker]:
                continue
            
            volume = trade.get('volume', 0)
            price = trade.get('price', 0)
            estimated_value = volume * price
            
            if estimated_value >= threshold:
                price_impact = self.calculate_price_impact(market_ticker, trade)
                
                alert = WhaleAlert(
                    timestamp=datetime.fromisoformat(trade.get('created_time', str(datetime.now()))),
                    market_ticker=market_ticker,
                    market_title=market_title,
                    side=trade.get('side', 'unknown'),
                    volume=volume,
                    price=price,
                    estimated_value=estimated_value,
                    price_impact=price_impact,
                    trader_id=trade.get('trader_id')
                )
                
                whale_alerts.append(alert)
                self.last_trade_ids[market_ticker].add(trade_id)
        
        return whale_alerts
    
    def save_whale_trades(self, alerts: list[WhaleAlert]):
        """Save whale trades to database"""
        if not alerts:
            return
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for alert in alerts:
            cursor.execute('''
                INSERT INTO whale_trades 
                (timestamp, market_ticker, market_title, side, volume, 
                 price, estimated_value, price_impact, trader_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                alert.timestamp, alert.market_ticker, alert.market_title,
                alert.side, alert.volume, alert.price, alert.estimated_value,
                alert.price_impact, alert.trader_id
            ))
        
        conn.commit()
        conn.close()
    
    def monitor_markets(self, market_tickers: Optional[list[str]] = None):
        """Main monitoring loop"""
        logger.info("Starting whale monitoring...")
        
        while True:
            try:
                # Get markets to monitor
                if market_tickers:
                    markets = [{'ticker': t} for t in market_tickers]
                else:
                    markets = self.api.get_markets(limit=50)  # Monitor top 50 markets
                
                for market in markets:
                    ticker = market['ticker']
                    
                    # Get recent trades
                    trades = self.api.get_market_history(ticker, limit=100)
                    
                    # Update market statistics
                    self.update_market_stats(ticker, trades)
                    
                    # Identify whale trades
                    whale_alerts = self.identify_whale_trades(ticker, trades)
                    
                    # Save and alert
                    if whale_alerts:
                        self.save_whale_trades(whale_alerts)
                        for alert in whale_alerts:
                            self.send_alert(alert)
                    
                    time.sleep(1)  # Rate limiting between markets
                
                logger.info(f"Completed scan of {len(markets)} markets")
                time.sleep(30)  # Wait 30 seconds before next scan
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(60)  # Wait 1 minute on error
    
    def send_alert(self, alert: WhaleAlert):
        """Send whale alert (implement your preferred notification method)"""
        message = f"""
🐋 WHALE ALERT 🐋
Market: {alert.market_title}
Side: {alert.side.upper()}
Volume: {alert.volume:,} contracts
Price: ${alert.price:.2f}
Total Value: ${alert.estimated_value:,.2f}
Price Impact: {alert.price_impact:.2f}%
Time: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
"""
        logger.info(message)
        
        # TODO: Implement additional alerting methods:
        # - Discord webhook
        # - Telegram bot
        # - Email
        # - Push notifications
    
    def get_recent_whales(self, hours: int = 24) -> list[dict[str, Any]]:
        """Get recent whale trades from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        cursor.execute('''
            SELECT * FROM whale_trades 
            WHERE timestamp > ? 
            ORDER BY estimated_value DESC
        ''', (cutoff,))
        
        columns = [description[0] for description in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            results.append(dict(zip(columns, row)))
        
        conn.close()
        return results


def main():
    """Main entry point"""
    # Configuration
    EMAIL = "your_email@example.com"  # Replace with your Kalshi email
    PASSWORD = "your_password"  # Replace with your Kalshi password
    
    # Optional: Specify specific markets to monitor
    # MARKETS = ['TRUMP-2024', 'FED-RATE-DEC']  # Example tickers
    MARKETS = None  # Monitor all top markets
    
    try:
        # Initialize API and tracker
        api = KalshiAPI(EMAIL, PASSWORD)
        tracker = WhaleTracker(api)
        
        # Start monitoring
        tracker.monitor_markets(MARKETS)
        
    except KeyboardInterrupt:
        logger.info("Monitoring stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")


if __name__ == "__main__":
    main()
