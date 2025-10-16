# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Kalshi Whale Tracker is a real-time monitoring system for detecting large trades (whale trades) on Kalshi prediction markets. The system tracks trades, calculates price impact, stores data in SQLite, and sends multi-channel notifications.

## Development Commands

### Dependency Management
```bash
# Install dependencies using uv (required)
uv sync

# Run Python scripts with uv
uv run python <script_name>.py
```

### Running the Application
```bash
# Start the main whale tracker
uv run python kalshi_whale_tracker.py

# Generate analytics dashboard
uv run python whale_dashboard.py

# Test notifications
uv run python notifications.py
```

### Testing
```bash
# Run tests with pytest
uv run pytest

# Run tests with coverage
uv run pytest --cov
```

### Code Quality
```bash
# Format code with black
uv run black .

# Lint with pylint
uv run pylint *.py
```

## Architecture

### Core Components

1. **kalshi_whale_tracker.py** - Main monitoring engine
   - `KalshiAPI`: Handles all API authentication and requests to Kalshi
   - `WhaleTracker`: Core logic for detecting whale trades, managing thresholds, and monitoring markets
   - `WhaleAlert`: Data class representing a whale trade event

2. **whale_dashboard.py** - Analytics and visualization
   - `WhaleDashboard`: Generates statistics, charts, and reports from SQLite database
   - Uses Plotly for interactive visualizations
   - Exports data to CSV for external analysis

3. **notifications.py** - Alert system
   - `NotificationManager`: Orchestrates all notification channels
   - Channel implementations: `ConsoleNotifier`, `DiscordNotifier`, `TelegramNotifier`, `EmailNotifier`
   - `WebhookReceiver`: Flask-based webhook server for external integrations

4. **config.py** - Centralized configuration
   - API credentials (never commit real credentials!)
   - Detection thresholds and monitoring settings
   - Notification channel configurations

### Data Flow

1. **Authentication**: `KalshiAPI.authenticate()` gets bearer token for API requests
2. **Market Discovery**: `get_markets()` retrieves active markets to monitor
3. **Trade Monitoring**: For each market, `get_market_history()` fetches recent trades
4. **Whale Detection**: `identify_whale_trades()` compares trade values against dynamic thresholds
5. **Price Impact**: `calculate_price_impact()` measures market movement using orderbook data
6. **Storage**: Whale trades stored in `whale_trades` table, statistics in `market_stats` table
7. **Alerting**: `NotificationManager` sends alerts through all enabled channels

### Database Schema

**whale_trades table**:
- Primary trade data: timestamp, market info, side, volume, price, estimated_value
- Analysis fields: price_impact, trader_id
- Status tracking: alert_sent

**market_stats table**:
- Tracks avg_trade_size and total_volume per market
- Used for dynamic threshold calculation (10x average becomes whale threshold)

### Key Algorithms

**Dynamic Threshold Calculation** (kalshi_whale_tracker.py:149):
- Default threshold: $1000 USD
- Dynamic threshold: max(10x average trade size, default threshold)
- Adapts to each market's typical trading patterns

**Price Impact Calculation** (kalshi_whale_tracker.py:190):
- Fetches current orderbook to get mid-market price
- Compares trade execution price to mid-market
- Returns percentage deviation as impact measure

### Configuration Patterns

All credentials and settings are centralized in `config.py`:
- Never hardcode credentials in main scripts
- Use `NOTIFICATIONS` dict to enable/disable channels
- `WHALE_THRESHOLDS` controls detection sensitivity
- `SCAN_INTERVAL` and `RATE_LIMIT_DELAY` manage API rate limiting

### External API Dependencies

**Kalshi API**: Base URL `https://api.elections.kalshi.com/trade-api/v2`
- Requires email/password authentication
- Returns bearer token for subsequent requests
- Endpoints: `/login`, `/markets`, `/markets/{ticker}/orderbook`, `/markets/{ticker}/trades`
- Rate limiting: 1 second between markets, 30 seconds between cycles

## Development Guidelines

### Kalshi API Integration
- Always authenticate before API calls
- Token is stored in `KalshiAPI.token` and added to session headers
- Handle 401 responses by re-authenticating
- Respect rate limits: 1s delay between markets, 30s between full scans

### Database Operations
- Use context managers or explicit close() for SQLite connections
- `whale_trades` stores all detected whales with full context
- `market_stats` updated after each market scan for dynamic thresholds
- Trade deduplication uses `last_trade_ids` defaultdict keyed by market ticker

### Notification System
- All notifiers implement `send(alert_data: Dict)` method
- NotificationManager iterates enabled channels and catches exceptions per-channel
- Alert data dict must contain: market_title, market_ticker, side, volume, price, estimated_value, price_impact, timestamp
- Test notifications by running notifications.py directly

### Adding New Features
- **New notification channel**: Create class with `send()` method, add to NotificationManager._initialize_channels()
- **New detection algorithm**: Extend `identify_whale_trades()` or create parallel detection method
- **New analytics**: Add methods to `WhaleDashboard` class, use pandas for data manipulation
- **New API endpoints**: Add methods to `KalshiAPI` class following existing pattern

### Credential Security
- Never commit real credentials to git
- config.py should use environment variables in production
- Consider using python-dotenv and .env file for local development
- Add .env to .gitignore

## Important Notes

- **uv dependency manager**: This project requires uv, not pip. Use `uv run` to execute scripts.
- **Kalshi API changes**: If API endpoints change, update BASE_URL and endpoint methods in KalshiAPI class
- **SQLite limitations**: For high-frequency monitoring, consider migrating to PostgreSQL
- **Rate limiting**: Aggressive monitoring may violate Kalshi ToS; respect SCAN_INTERVAL settings
- **Price precision**: Kalshi prices are typically 0-1 (probability), multiply by 100 for percentage
