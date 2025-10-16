#!/usr/bin/env python3
"""
Kalshi Whale Tracker - Main Entry Point
"""

from whale_dashboard import WhaleDashboard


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
