# Kalshi Whale Tracker Configuration

# API Credentials
KALSHI_EMAIL = "your_email@example.com"
KALSHI_PASSWORD = "your_password"

# Whale Detection Thresholds (in USD)
WHALE_THRESHOLDS = {
    "default": 1000,           # Default threshold for most markets
    "high_volume": 5000,        # For high-volume markets
    "low_volume": 500,          # For low-volume markets
    "dynamic_multiplier": 10    # Multiplier for average trade size
}

# Markets to Monitor (leave empty to monitor all top markets)
MONITOR_MARKETS = [
    # Add specific market tickers here, e.g.:
    # "TRUMP-2024",
    # "FED-RATE-DEC",
    # "SUPERBOWL-2025"
]

# Monitoring Settings
SCAN_INTERVAL = 30              # Seconds between full market scans
RATE_LIMIT_DELAY = 1            # Seconds between API calls
ERROR_RETRY_DELAY = 60          # Seconds to wait after error
MAX_MARKETS_TO_MONITOR = 50     # Maximum number of markets to monitor

# Database Settings
DATABASE_PATH = "kalshi_whales.db"
CLEANUP_DAYS = 30               # Days to keep historical data

# Alert Settings
ALERTS_ENABLED = True
MIN_PRICE_IMPACT = 1.0          # Minimum price impact % to trigger alert
MIN_VALUE_USD = 1000            # Minimum trade value to alert

# Notification Channels
NOTIFICATIONS = {
    "console": {
        "enabled": True
    },
    "discord": {
        "enabled": False,
        "webhook_url": "https://discord.com/api/webhooks/YOUR_WEBHOOK_URL"
    },
    "telegram": {
        "enabled": False,
        "bot_token": "YOUR_BOT_TOKEN",
        "chat_id": "YOUR_CHAT_ID"
    },
    "email": {
        "enabled": False,
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "from_email": "your_email@gmail.com",
        "from_password": "your_app_password",
        "to_emails": ["recipient@example.com"]
    }
}

# Advanced Settings
ORDERBOOK_DEPTH_ANALYSIS = True  # Analyze orderbook depth for impact
TRADER_PATTERN_DETECTION = True  # Track patterns by trader ID
VOLUME_SPIKE_DETECTION = True    # Detect unusual volume spikes

# Logging
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FILE = "kalshi_whale_tracker.log"
