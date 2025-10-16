#!/usr/bin/env python3
"""
Kalshi Whale Tracker Dashboard
Analyze and visualize whale trading patterns
"""

import sqlite3
import pandas as pd
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import plotly.graph_objects as go
from plotly.subplots import make_subplots


class WhaleDashboard:
    """Dashboard for analyzing whale trades"""
    
    def __init__(self, db_path: str = "kalshi_whales.db"):
        self.db_path = db_path
    
    def get_whale_statistics(self, hours: int = 24) -> Dict:
        """Get overall whale trading statistics"""
        conn = sqlite3.connect(self.db_path)
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        query = """
        SELECT 
            COUNT(*) as total_trades,
            SUM(estimated_value) as total_volume,
            AVG(estimated_value) as avg_trade_size,
            MAX(estimated_value) as largest_trade,
            AVG(price_impact) as avg_price_impact,
            COUNT(DISTINCT market_ticker) as unique_markets,
            COUNT(DISTINCT trader_id) as unique_traders
        FROM whale_trades
        WHERE timestamp > ?
        """
        
        df = pd.read_sql_query(query, conn, params=(cutoff,))
        conn.close()
        
        return df.iloc[0].to_dict()
    
    def get_top_markets(self, hours: int = 24, limit: int = 10) -> pd.DataFrame:
        """Get markets with most whale activity"""
        conn = sqlite3.connect(self.db_path)
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        query = """
        SELECT 
            market_ticker,
            market_title,
            COUNT(*) as whale_trades,
            SUM(estimated_value) as total_volume,
            AVG(price_impact) as avg_impact
        FROM whale_trades
        WHERE timestamp > ?
        GROUP BY market_ticker
        ORDER BY total_volume DESC
        LIMIT ?
        """
        
        df = pd.read_sql_query(query, conn, params=(cutoff, limit))
        conn.close()
        
        return df
    
    def get_top_traders(self, hours: int = 24, limit: int = 10) -> pd.DataFrame:
        """Get most active whale traders"""
        conn = sqlite3.connect(self.db_path)
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        query = """
        SELECT 
            trader_id,
            COUNT(*) as num_trades,
            SUM(estimated_value) as total_volume,
            COUNT(DISTINCT market_ticker) as markets_traded,
            AVG(price_impact) as avg_impact
        FROM whale_trades
        WHERE timestamp > ? AND trader_id IS NOT NULL
        GROUP BY trader_id
        ORDER BY total_volume DESC
        LIMIT ?
        """
        
        df = pd.read_sql_query(query, conn, params=(cutoff, limit))
        conn.close()
        
        # Anonymize trader IDs for privacy
        df['trader_id'] = ['Whale_' + str(i+1) for i in range(len(df))]
        
        return df
    
    def get_market_flow(self, market_ticker: str, hours: int = 48) -> pd.DataFrame:
        """Get whale flow for a specific market"""
        conn = sqlite3.connect(self.db_path)
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        query = """
        SELECT 
            timestamp,
            side,
            volume,
            price,
            estimated_value,
            price_impact
        FROM whale_trades
        WHERE market_ticker = ? AND timestamp > ?
        ORDER BY timestamp
        """
        
        df = pd.read_sql_query(query, conn, params=(market_ticker, cutoff))
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        conn.close()
        
        return df
    
    def get_hourly_activity(self, hours: int = 168) -> pd.DataFrame:
        """Get hourly whale activity"""
        conn = sqlite3.connect(self.db_path)
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        query = """
        SELECT 
            strftime('%Y-%m-%d %H:00:00', timestamp) as hour,
            COUNT(*) as num_trades,
            SUM(estimated_value) as total_volume,
            AVG(price_impact) as avg_impact
        FROM whale_trades
        WHERE timestamp > ?
        GROUP BY hour
        ORDER BY hour
        """
        
        df = pd.read_sql_query(query, conn, params=(cutoff,))
        df['hour'] = pd.to_datetime(df['hour'])
        conn.close()
        
        return df
    
    def create_activity_chart(self, hours: int = 168) -> go.Figure:
        """Create chart of whale activity over time"""
        df = self.get_hourly_activity(hours)
        
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Whale Trade Volume', 'Number of Whale Trades'),
            vertical_spacing=0.1
        )
        
        # Volume chart
        fig.add_trace(
            go.Bar(
                x=df['hour'],
                y=df['total_volume'],
                name='Volume (USD)',
                marker_color='lightblue'
            ),
            row=1, col=1
        )
        
        # Trade count chart
        fig.add_trace(
            go.Bar(
                x=df['hour'],
                y=df['num_trades'],
                name='Trade Count',
                marker_color='lightgreen'
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            title_text="Whale Trading Activity",
            showlegend=False,
            height=600
        )
        
        fig.update_xaxes(title_text="Time", row=2, col=1)
        fig.update_yaxes(title_text="Volume (USD)", row=1, col=1)
        fig.update_yaxes(title_text="Number of Trades", row=2, col=1)
        
        return fig
    
    def create_market_flow_chart(self, market_ticker: str, hours: int = 48) -> go.Figure:
        """Create chart showing whale flow for a specific market"""
        df = self.get_market_flow(market_ticker, hours)
        
        if df.empty:
            return go.Figure()
        
        # Separate buys and sells
        df_yes = df[df['side'] == 'yes']
        df_no = df[df['side'] == 'no']
        
        fig = go.Figure()
        
        # Add YES trades
        fig.add_trace(go.Scatter(
            x=df_yes['timestamp'],
            y=df_yes['price'],
            mode='markers',
            marker=dict(
                size=df_yes['estimated_value'] / 100,  # Scale marker size by value
                color='green',
                opacity=0.6
            ),
            name='YES Whales',
            text=[f"${v:,.0f}" for v in df_yes['estimated_value']],
            hovertemplate='%{text}<br>Price: %{y:.2f}<extra></extra>'
        ))
        
        # Add NO trades
        fig.add_trace(go.Scatter(
            x=df_no['timestamp'],
            y=df_no['price'],
            mode='markers',
            marker=dict(
                size=df_no['estimated_value'] / 100,
                color='red',
                opacity=0.6
            ),
            name='NO Whales',
            text=[f"${v:,.0f}" for v in df_no['estimated_value']],
            hovertemplate='%{text}<br>Price: %{y:.2f}<extra></extra>'
        ))
        
        fig.update_layout(
            title=f"Whale Flow - {market_ticker}",
            xaxis_title="Time",
            yaxis_title="Price",
            yaxis=dict(range=[0, 1]),
            height=500
        )
        
        return fig
    
    def generate_report(self, hours: int = 24) -> str:
        """Generate a text report of whale activity"""
        stats = self.get_whale_statistics(hours)
        top_markets = self.get_top_markets(hours, 5)
        top_traders = self.get_top_traders(hours, 5)
        
        report = f"""
KALSHI WHALE TRACKER REPORT
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Period: Last {hours} hours

=== OVERALL STATISTICS ===
Total Whale Trades: {stats['total_trades']:.0f}
Total Volume: ${stats['total_volume']:,.2f}
Average Trade Size: ${stats['avg_trade_size']:,.2f}
Largest Trade: ${stats['largest_trade']:,.2f}
Average Price Impact: {stats['avg_price_impact']:.2f}%
Unique Markets: {stats['unique_markets']:.0f}
Unique Whale Traders: {stats['unique_traders']:.0f}

=== TOP MARKETS BY WHALE VOLUME ===
"""
        
        for _, row in top_markets.iterrows():
            report += f"""
{row['market_title']} ({row['market_ticker']})
  - Whale Trades: {row['whale_trades']:.0f}
  - Total Volume: ${row['total_volume']:,.2f}
  - Avg Impact: {row['avg_impact']:.2f}%
"""
        
        report += "\n=== TOP WHALE TRADERS ==="
        
        for _, row in top_traders.iterrows():
            report += f"""
            
{row['trader_id']}
  - Trades: {row['num_trades']:.0f}
  - Total Volume: ${row['total_volume']:,.2f}
  - Markets Traded: {row['markets_traded']:.0f}
  - Avg Impact: {row['avg_impact']:.2f}%
"""
        
        return report
    
    def export_data(self, output_file: str = "whale_data.csv", hours: int = 168):
        """Export whale trade data to CSV"""
        conn = sqlite3.connect(self.db_path)
        
        cutoff = datetime.now() - timedelta(hours=hours)
        
        query = """
        SELECT * FROM whale_trades
        WHERE timestamp > ?
        ORDER BY timestamp DESC
        """
        
        df = pd.read_sql_query(query, conn, params=(cutoff,))
        conn.close()
        
        df.to_csv(output_file, index=False)
        return f"Data exported to {output_file}"


def main():
    """Run dashboard and generate reports"""
    dashboard = WhaleDashboard()
    
    # Generate text report
    report = dashboard.generate_report(hours=24)
    print(report)
    
    # Get top markets
    print("\n=== DETAILED TOP MARKETS (Last 7 Days) ===")
    top_markets = dashboard.get_top_markets(hours=168, limit=10)
    print(top_markets.to_string())
    
    # Create and save activity chart
    fig = dashboard.create_activity_chart(hours=168)
    fig.write_html("whale_activity.html")
    print("\nActivity chart saved to whale_activity.html")
    
    # Export data
    result = dashboard.export_data(hours=168)
    print(result)


if __name__ == "__main__":
    main()
