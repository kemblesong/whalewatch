#!/usr/bin/env python3
"""
Kalshi Whale Alert Notification System
Supports Discord, Telegram, Email, and more
"""

import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any, Optional
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class NotificationManager:
    """Manages all notification channels for whale alerts"""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.channels = []
        self._initialize_channels()
    
    def _initialize_channels(self):
        """Initialize enabled notification channels"""
        notifications = self.config.get('NOTIFICATIONS', {})
        
        if notifications.get('console', {}).get('enabled'):
            self.channels.append(ConsoleNotifier())
        
        if notifications.get('discord', {}).get('enabled'):
            webhook_url = notifications['discord'].get('webhook_url')
            if webhook_url:
                self.channels.append(DiscordNotifier(webhook_url))
        
        if notifications.get('telegram', {}).get('enabled'):
            bot_token = notifications['telegram'].get('bot_token')
            chat_id = notifications['telegram'].get('chat_id')
            if bot_token and chat_id:
                self.channels.append(TelegramNotifier(bot_token, chat_id))
        
        if notifications.get('email', {}).get('enabled'):
            email_config = notifications['email']
            self.channels.append(EmailNotifier(email_config))
    
    def send_alert(self, alert_data: dict[str, Any]):
        """Send alert through all enabled channels"""
        for channel in self.channels:
            try:
                channel.send(alert_data)
            except Exception as e:
                logger.error(f"Failed to send alert via {channel.__class__.__name__}: {e}")


class ConsoleNotifier:
    """Print alerts to console"""

    def send(self, alert_data: dict[str, Any]):
        """Send console notification"""
        message = self._format_message(alert_data)
        print("\n" + "="*50)
        print(message)
        print("="*50 + "\n")

    def _format_message(self, alert_data: dict[str, Any]) -> str:
        """Format alert message"""
        return f"""🐋 WHALE ALERT 🐋
Market: {alert_data.get('market_title', 'Unknown')}
Ticker: {alert_data.get('market_ticker', 'Unknown')}
Side: {alert_data.get('side', 'Unknown').upper()}
Volume: {alert_data.get('volume', 0):,} contracts
Price: ${alert_data.get('price', 0):.2f}
Total Value: ${alert_data.get('estimated_value', 0):,.2f}
Price Impact: {alert_data.get('price_impact', 0):.2f}%
Time: {alert_data.get('timestamp', datetime.now()).strftime('%Y-%m-%d %H:%M:%S')}
"""


class DiscordNotifier:
    """Send alerts to Discord via webhook"""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def send(self, alert_data: dict[str, Any]):
        """Send Discord notification"""
        embed = self._create_embed(alert_data)
        
        payload = {
            "embeds": [embed],
            "username": "Kalshi Whale Tracker",
            "avatar_url": "https://cdn-icons-png.flaticon.com/512/1046/1046898.png"
        }
        
        response = requests.post(self.webhook_url, json=payload)
        response.raise_for_status()
    
    def _create_embed(self, alert_data: dict[str, Any]) -> dict[str, Any]:
        """Create Discord embed"""
        side = alert_data.get('side', 'unknown').upper()
        color = 0x00ff00 if side == 'YES' else 0xff0000  # Green for YES, Red for NO
        
        return {
            "title": "🐋 Whale Alert",
            "description": f"**{alert_data.get('market_title', 'Unknown Market')}**",
            "color": color,
            "fields": [
                {
                    "name": "Side",
                    "value": side,
                    "inline": True
                },
                {
                    "name": "Volume",
                    "value": f"{alert_data.get('volume', 0):,}",
                    "inline": True
                },
                {
                    "name": "Price",
                    "value": f"${alert_data.get('price', 0):.2f}",
                    "inline": True
                },
                {
                    "name": "Total Value",
                    "value": f"${alert_data.get('estimated_value', 0):,.2f}",
                    "inline": True
                },
                {
                    "name": "Price Impact",
                    "value": f"{alert_data.get('price_impact', 0):.2f}%",
                    "inline": True
                },
                {
                    "name": "Market Ticker",
                    "value": alert_data.get('market_ticker', 'Unknown'),
                    "inline": True
                }
            ],
            "timestamp": alert_data.get('timestamp', datetime.now()).isoformat(),
            "footer": {
                "text": "Kalshi Whale Tracker"
            }
        }


class TelegramNotifier:
    """Send alerts to Telegram"""

    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{bot_token}"

    def send(self, alert_data: dict[str, Any]):
        """Send Telegram notification"""
        message = self._format_message(alert_data)
        
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "Markdown"
        }
        
        response = requests.post(f"{self.api_url}/sendMessage", json=payload)
        response.raise_for_status()
    
    def _format_message(self, alert_data: dict[str, Any]) -> str:
        """Format Telegram message with Markdown"""
        side = alert_data.get('side', 'unknown').upper()
        side_emoji = "🟢" if side == 'YES' else "🔴"
        
        return f"""🐋 *WHALE ALERT* 🐋

*Market:* {alert_data.get('market_title', 'Unknown')}
*Ticker:* `{alert_data.get('market_ticker', 'Unknown')}`

{side_emoji} *Side:* {side}
📊 *Volume:* {alert_data.get('volume', 0):,} contracts
💰 *Price:* ${alert_data.get('price', 0):.2f}
💵 *Total Value:* ${alert_data.get('estimated_value', 0):,.2f}
📈 *Price Impact:* {alert_data.get('price_impact', 0):.2f}%

⏰ {alert_data.get('timestamp', datetime.now()).strftime('%Y-%m-%d %H:%M:%S')}
"""


class EmailNotifier:
    """Send alerts via email"""

    def __init__(self, config: dict[str, Any]):
        self.smtp_server = config.get('smtp_server')
        self.smtp_port = config.get('smtp_port', 587)
        self.from_email = config.get('from_email')
        self.from_password = config.get('from_password')
        self.to_emails = config.get('to_emails', [])

    def send(self, alert_data: dict[str, Any]):
        """Send email notification"""
        if not self.to_emails:
            return
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"🐋 Whale Alert: {alert_data.get('market_ticker', 'Unknown')}"
        msg['From'] = self.from_email
        msg['To'] = ', '.join(self.to_emails)
        
        # Create HTML content
        html_content = self._create_html_content(alert_data)
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        # Send email
        with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
            server.starttls()
            server.login(self.from_email, self.from_password)
            server.send_message(msg)

    def _create_html_content(self, alert_data: dict[str, Any]) -> str:
        """Create HTML email content"""
        side = alert_data.get('side', 'unknown').upper()
        side_color = '#00ff00' if side == 'YES' else '#ff0000'
        
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif;">
            <div style="background-color: #f0f0f0; padding: 20px; border-radius: 10px;">
                <h2 style="color: #333;">🐋 Whale Alert</h2>
                <h3 style="color: #666;">{alert_data.get('market_title', 'Unknown Market')}</h3>
                
                <table style="width: 100%; border-collapse: collapse;">
                    <tr>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            <strong>Side:</strong>
                        </td>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd; color: {side_color};">
                            <strong>{side}</strong>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            <strong>Volume:</strong>
                        </td>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            {alert_data.get('volume', 0):,} contracts
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            <strong>Price:</strong>
                        </td>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            ${alert_data.get('price', 0):.2f}
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            <strong>Total Value:</strong>
                        </td>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            <strong>${alert_data.get('estimated_value', 0):,.2f}</strong>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            <strong>Price Impact:</strong>
                        </td>
                        <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                            {alert_data.get('price_impact', 0):.2f}%
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 10px;">
                            <strong>Time:</strong>
                        </td>
                        <td style="padding: 10px;">
                            {alert_data.get('timestamp', datetime.now()).strftime('%Y-%m-%d %H:%M:%S')}
                        </td>
                    </tr>
                </table>
                
                <p style="color: #999; font-size: 12px; margin-top: 20px;">
                    Market Ticker: {alert_data.get('market_ticker', 'Unknown')}
                </p>
            </div>
        </body>
        </html>
        """


# Webhook receiver for integration with other services
class WebhookReceiver:
    """Receive whale alerts via webhook for external integrations"""
    
    def __init__(self, port: int = 8080):
        self.port = port
    
    def start_server(self):
        """Start webhook receiver server"""
        from flask import Flask, request, jsonify
        
        app = Flask(__name__)
        
        @app.route('/webhook', methods=['POST'])
        def receive_webhook():
            data = request.json
            # Process webhook data
            logger.info(f"Received webhook: {data}")
            return jsonify({"status": "success"}), 200
        
        @app.route('/health', methods=['GET'])
        def health_check():
            return jsonify({"status": "healthy"}), 200
        
        app.run(host='0.0.0.0', port=self.port)


if __name__ == "__main__":
    # Test notifications
    test_alert = {
        'market_title': 'Will Trump win the 2024 election?',
        'market_ticker': 'TRUMP-2024',
        'side': 'yes',
        'volume': 10000,
        'price': 0.55,
        'estimated_value': 5500,
        'price_impact': 2.3,
        'timestamp': datetime.now()
    }
    
    # Test console notifier
    console = ConsoleNotifier()
    console.send(test_alert)
    
    # Test Discord (replace with your webhook URL)
    # discord = DiscordNotifier("https://discord.com/api/webhooks/YOUR_WEBHOOK")
    # discord.send(test_alert)
    
    print("Notification test complete!")
