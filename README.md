# Kalshi Whale Tracker 🐋

A sophisticated whale trade tracking system for Kalshi prediction markets that identifies and monitors large trades in real-time.

## Features

- **Real-time Monitoring**: Continuously scans Kalshi markets for whale trades
- **Dynamic Thresholds**: Automatically adjusts whale detection thresholds based on market activity
- **Price Impact Analysis**: Calculates the market impact of large trades
- **Multi-Channel Alerts**: Supports Discord, Telegram, Email, and console notifications
- **Data Analytics Dashboard**: Visualize whale trading patterns and trends
- **Historical Analysis**: Store and analyze historical whale trade data
- **Trader Pattern Detection**: Track patterns by anonymous trader IDs

## Components

1. **`kalshi_whale_tracker.py`** - Main tracking engine
2. **`whale_dashboard.py`** - Analytics and visualization dashboard
3. **`notifications.py`** - Multi-channel alert system
4. **`config.py`** - Configuration settings

## Setup

### 1. Install Requirements

This project uses [uv](https://github.com/astral-sh/uv) for fast, reliable dependency management.

```bash
# Install uv if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync
```

Alternatively, if you already have uv installed:
```bash
uv sync
```

### 2. Configure Credentials

Edit `config.py` with your Kalshi credentials:

```python
KALSHI_EMAIL = "your_email@example.com"
KALSHI_PASSWORD = "your_password"
```

### 3. Set Whale Thresholds

Customize detection thresholds in `config.py`:

```python
WHALE_THRESHOLDS = {
    "default": 1000,        # $1000 USD
    "high_volume": 5000,    # For high-volume markets
    "low_volume": 500       # For low-volume markets
}
```

### 4. Configure Notifications (Optional)

#### Discord
1. Create a Discord webhook in your server
2. Add the webhook URL to `config.py`:
```python
"discord": {
    "enabled": True,
    "webhook_url": "https://discord.com/api/webhooks/YOUR_WEBHOOK_URL"
}
```

#### Telegram
1. Create a bot using @BotFather
2. Get your chat ID
3. Add to `config.py`:
```python
"telegram": {
    "enabled": True,
    "bot_token": "YOUR_BOT_TOKEN",
    "chat_id": "YOUR_CHAT_ID"
}
```

#### Email
Configure SMTP settings in `config.py`:
```python
"email": {
    "enabled": True,
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "from_email": "your_email@gmail.com",
    "from_password": "your_app_password",
    "to_emails": ["recipient@example.com"]
}
```

## Usage

### Start the Whale Tracker

```bash
uv run python kalshi_whale_tracker.py
```

The tracker will:
- Authenticate with Kalshi API
- Begin monitoring specified markets (or top 50 if none specified)
- Alert you when whale trades are detected
- Store trade data in SQLite database

### Monitor Specific Markets

Edit `config.py` to track specific markets:

```python
MONITOR_MARKETS = [
    "TRUMP-2024",
    "FED-RATE-DEC",
    "SUPERBOWL-2025"
]
```

### Generate Analytics Reports

```bash
uv run python whale_dashboard.py
```

This will:
- Generate a text report of whale activity
- Create interactive charts (saved as HTML)
- Export data to CSV
- Show top markets and traders

### View Real-time Dashboard

The dashboard provides:
- Overall whale statistics
- Top markets by whale volume
- Top whale traders (anonymized)
- Hourly activity patterns
- Market-specific whale flow

## Understanding Whale Detection

### What Constitutes a Whale Trade?

A trade is classified as a "whale" trade when:
1. **Trade value exceeds threshold** (default: $1000+)
2. **Or trade size is 10x average** for that market
3. **And price impact is significant** (optional filter)

### Dynamic Threshold Calculation

The system automatically adjusts thresholds based on:
- Historical average trade size in each market
- Market volume and liquidity
- Recent trading patterns

### Price Impact Analysis

The tracker calculates how much each whale trade moves the market:
- Compares execution price to mid-market price
- Measures orderbook depth impact
- Tracks cumulative impact over time

## Database Schema

### whale_trades table
- `timestamp` - When the trade occurred
- `market_ticker` - Market identifier
- `market_title` - Human-readable market name
- `side` - YES or NO
- `volume` - Number of contracts
- `price` - Execution price
- `estimated_value` - Total USD value
- `price_impact` - Percentage price movement
- `trader_id` - Anonymous trader identifier

### market_stats table
- `market_ticker` - Market identifier
- `avg_trade_size` - Rolling average trade size
- `total_volume` - Cumulative volume
- `last_updated` - Last update time

## API Rate Limits

The tracker respects Kalshi's rate limits:
- 1 second delay between market scans
- 30 second pause between full cycles
- Automatic retry with backoff on errors

## Advanced Features

### Volume Spike Detection
Identifies unusual spikes in trading volume that may indicate:
- Breaking news or events
- Coordinated trading
- Market manipulation attempts

### Trader Pattern Analysis
Tracks patterns for anonymous whale traders:
- Preferred markets
- Trading times
- Average trade sizes
- Win/loss patterns

### Orderbook Analysis
Deep analysis of market liquidity:
- Bid/ask spread trends
- Depth at various price levels
- Liquidity provision patterns

## Troubleshooting

### Authentication Issues
- Verify your Kalshi credentials
- Check if 2FA is required
- Ensure API access is enabled on your account

### No Whales Detected
- Lower the threshold in `config.py`
- Check if markets are active
- Verify market tickers are correct

### Database Errors
- Ensure write permissions for SQLite file
- Check disk space
- Run with `--reset-db` to recreate database

## Security Notes

- **Never commit credentials** to version control
- Use environment variables for sensitive data
- Consider using `.env` file with python-dotenv
- Implement API key rotation regularly
- Use secure password storage (keyring library)

## Why uv?

This project uses [uv](https://github.com/astral-sh/uv) for dependency management because it:
- **10-100x faster** than pip for installing packages
- **Deterministic builds** with automatic lockfile generation (uv.lock)
- **Better dependency resolution** with clear error messages
- **Built-in virtual environment** management
- **Compatible with pip** - can still read requirements.txt if needed

## Performance Optimization

For high-frequency monitoring:
1. Use multiple API connections
2. Implement caching for market metadata
3. Consider using asyncio for concurrent requests
4. Optimize database queries with indexes

## Contributing

Feel free to enhance the tracker with:
- Additional notification channels
- More sophisticated whale detection algorithms
- Machine learning for pattern recognition
- Web interface for real-time monitoring
- Integration with other prediction markets

## Disclaimer

This tool is for market analysis and research purposes only. Always:
- Comply with Kalshi's Terms of Service
- Respect API rate limits
- Use responsible trading practices
- Not use for market manipulation

## License

MIT License - See LICENSE file for details

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review Kalshi API documentation
3. Examine error logs in `kalshi_whale_tracker.log`

---

**Note**: This tracker identifies large trades but cannot determine the intent or identity of traders. Use this information as one of many inputs in your market analysis.
