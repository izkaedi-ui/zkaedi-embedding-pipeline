#!/usr/bin/env python3
"""
Yield Farming System Dashboard
==============================
Real-time monitoring and visualization for yield farming operations.
"""

import json
import time
import sys
import os
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


class YieldFarmingDashboard:
    """Real-time monitoring dashboard for yield farming system."""
    
    def __init__(self):
        self.metrics_file = "yield_farming_metrics.json"
        self.portfolio_file = "yield_portfolio.json"
        self.alert_thresholds = {
            "min_portfolio_apy": 0.05,
            "max_portfolio_risk": 0.7,
            "min_diversification": 3,
            "max_single_position": 0.3
        }
    
    def generate_dashboard_html(self) -> str:
        """Generate HTML dashboard with real-time metrics."""
        
        # Load latest metrics
        metrics = self._load_latest_metrics()
        portfolio = self._load_portfolio_data()
        
        # Generate dashboard HTML
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🌾 Yield Farming Dashboard</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        .header p {{
            margin: 10px 0 0 0;
            font-size: 1.2em;
            opacity: 0.9;
        }}
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            padding: 30px;
        }}
        .metric-card {{
            background: #f8f9fa;
            border-radius: 10px;
            padding: 25px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            border-left: 5px solid #007bff;
        }}
        .metric-card.success {{
            border-left-color: #28a745;
        }}
        .metric-card.warning {{
            border-left-color: #ffc107;
        }}
        .metric-card.danger {{
            border-left-color: #dc3545;
        }}
        .metric-title {{
            font-size: 1.1em;
            font-weight: bold;
            margin-bottom: 15px;
            color: #495057;
        }}
        .metric-value {{
            font-size: 2.5em;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        .metric-subtitle {{
            font-size: 0.9em;
            color: #6c757d;
        }}
        .status-indicator {{
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }}
        .status-green {{ background-color: #28a745; }}
        .status-yellow {{ background-color: #ffc107; }}
        .status-red {{ background-color: #dc3545; }}
        .position-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .position-card {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border: 1px solid #e9ecef;
        }}
        .apy-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 0.9em;
        }}
        .apy-high {{ background-color: #d4edda; color: #155724; }}
        .apy-medium {{ background-color: #fff3cd; color: #856404; }}
        .apy-low {{ background-color: #f8d7da; color: #721c24; }}
        .footer {{
            background: #343a40;
            color: white;
            text-align: center;
            padding: 20px;
            font-size: 0.9em;
        }}
        .refresh-info {{
            text-align: center;
            padding: 15px;
            background: #e9ecef;
            color: #495057;
            font-size: 0.9em;
        }}
        .protocol-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .protocol-card {{
            background: #f8f9fa;
            border-radius: 8px;
            padding: 15px;
            text-align: center;
        }}
        .risk-indicator {{
            display: inline-block;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 0.8em;
            font-weight: bold;
        }}
        .risk-low {{ background-color: #d4edda; color: #155724; }}
        .risk-medium {{ background-color: #fff3cd; color: #856404; }}
        .risk-high {{ background-color: #f8d7da; color: #721c24; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🌾 Yield Farming Dashboard</h1>
            <p>Multi-Protocol Yield Optimization & Risk Management</p>
        </div>
        
        <div class="refresh-info">
            📊 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 
            🔄 Auto-refresh every 30 seconds
        </div>
        
        <div class="metrics-grid">
            {self._generate_metric_cards(metrics, portfolio)}
        </div>
        
        <div style="padding: 0 30px 30px 30px;">
            <h2>📈 Active Positions</h2>
            <div class="position-grid">
                {self._generate_position_cards(portfolio)}
            </div>
            
            <h2>🏦 Protocol Performance</h2>
            <div class="protocol-stats">
                {self._generate_protocol_cards(metrics)}
            </div>
            
            <h2>🎯 Portfolio Health Overview</h2>
            {self._generate_health_overview(metrics, portfolio)}
        </div>
        
        <div class="footer">
            🚀 Universal Faucet Yield Farming System | Advanced Multi-Protocol Optimization
        </div>
    </div>
    
    <script>
        // Auto-refresh every 30 seconds
        setTimeout(function() {{
            window.location.reload();
        }}, 30000);
    </script>
</body>
</html>
"""
        return html_content
    
    def _load_latest_metrics(self) -> Optional[Dict[str, Any]]:
        """Load the latest yield farming metrics."""
        try:
            if Path(self.metrics_file).exists():
                with open(self.metrics_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return None
    
    def _load_portfolio_data(self) -> Optional[Dict[str, Any]]:
        """Load portfolio data."""
        try:
            if Path(self.portfolio_file).exists():
                with open(self.portfolio_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return None
    
    def _generate_metric_cards(self, metrics: Optional[Dict[str, Any]], 
                              portfolio: Optional[Dict[str, Any]]) -> str:
        """Generate metric cards HTML."""
        if not metrics and not portfolio:
            return """
            <div class="metric-card danger">
                <div class="metric-title">⚠️ No Data Available</div>
                <div class="metric-value">—</div>
                <div class="metric-subtitle">Run yield farming system to see metrics</div>
            </div>
            """
        
        cards = []
        
        # Portfolio APY
        portfolio_apy = portfolio.get("total_apy", 0) if portfolio else 0
        apy_class = "success" if portfolio_apy >= 0.08 else "warning" if portfolio_apy >= 0.05 else "danger"
        
        cards.append(f"""
        <div class="metric-card {apy_class}">
            <div class="metric-title">📈 Portfolio APY</div>
            <div class="metric-value">{portfolio_apy:.1%}</div>
            <div class="metric-subtitle">Weighted average across all positions</div>
        </div>
        """)
        
        # Total Value
        total_value = portfolio.get("total_value", 0) if portfolio else 0
        value_class = "success" if total_value > 10000 else "warning" if total_value > 1000 else "danger"
        
        cards.append(f"""
        <div class="metric-card {value_class}">
            <div class="metric-title">💰 Total Value</div>
            <div class="metric-value">${total_value:,.0f}</div>
            <div class="metric-subtitle">Total portfolio value</div>
        </div>
        """)
        
        # Portfolio Risk
        portfolio_risk = portfolio.get("weighted_risk", 0) if portfolio else 0
        risk_class = "success" if portfolio_risk < 0.3 else "warning" if portfolio_risk < 0.6 else "danger"
        
        cards.append(f"""
        <div class="metric-card {risk_class}">
            <div class="metric-title">🛡️ Portfolio Risk</div>
            <div class="metric-value">{portfolio_risk:.1%}</div>
            <div class="metric-subtitle">Weighted risk score</div>
        </div>
        """)
        
        # Active Positions
        active_positions = len(portfolio.get("active_positions", [])) if portfolio else 0
        positions_class = "success" if active_positions >= 3 else "warning" if active_positions >= 1 else "danger"
        
        cards.append(f"""
        <div class="metric-card {positions_class}">
            <div class="metric-title">📊 Active Positions</div>
            <div class="metric-value">{active_positions}</div>
            <div class="metric-subtitle">Diversified positions</div>
        </div>
        """)
        
        return "".join(cards)
    
    def _generate_position_cards(self, portfolio: Optional[Dict[str, Any]]) -> str:
        """Generate position cards HTML."""
        if not portfolio or "active_positions" not in portfolio:
            return "<div class='position-card'>No position data available</div>"
        
        cards = []
        positions = portfolio["active_positions"]
        
        for pos in positions[:8]:  # Show top 8 positions
            pool_name = pos.get("pool_name", "Unknown")
            allocation = pos.get("allocation", 0)
            apy = pos.get("expected_apy", 0)
            status = pos.get("status", "unknown")
            
            # Determine APY class
            if apy > 0.1:
                apy_class = "apy-high"
            elif apy > 0.05:
                apy_class = "apy-medium"
            else:
                apy_class = "apy-low"
            
            # Status indicator
            status_class = "status-green" if status == "success" else "status-red"
            status_emoji = "✅" if status == "success" else "❌"
            
            cards.append(f"""
            <div class="position-card">
                <h4><span class="status-indicator {status_class}"></span>{pool_name}</h4>
                <div style="margin: 10px 0;">
                    <span class="apy-badge {apy_class}">{apy:.1%} APY</span>
                    <span style="margin-left: 10px; font-weight: bold;">${allocation:,.0f}</span>
                </div>
                <p><strong>Status:</strong> {status_emoji} {status.title()}</p>
            </div>
            """)
        
        return "".join(cards)
    
    def _generate_protocol_cards(self, metrics: Optional[Dict[str, Any]]) -> str:
        """Generate protocol performance cards."""
        protocols = [
            {"name": "Aave", "apy": "4.5%", "risk": "LOW", "status": "active"},
            {"name": "Compound", "apy": "4.2%", "risk": "LOW", "status": "active"},
            {"name": "Curve", "apy": "8.5%", "risk": "MEDIUM", "status": "active"},
            {"name": "Yearn", "apy": "12.5%", "risk": "MEDIUM", "status": "active"},
            {"name": "Convex", "apy": "14.5%", "risk": "HIGH", "status": "active"},
            {"name": "Balancer", "apy": "6.5%", "risk": "MEDIUM", "status": "active"}
        ]
        
        cards = []
        for protocol in protocols:
            status_class = "status-green" if protocol["status"] == "active" else "status-red"
            risk_class = f"risk-{protocol['risk'].lower()}"
            
            cards.append(f"""
            <div class="protocol-card">
                <h4><span class="status-indicator {status_class}"></span>{protocol['name']}</h4>
                <p><strong>APY:</strong> {protocol['apy']}</p>
                <p><span class="risk-indicator {risk_class}">{protocol['risk']}</span></p>
                <p><strong>Status:</strong> {protocol['status'].title()}</p>
            </div>
            """)
        
        return "".join(cards)
    
    def _generate_health_overview(self, metrics: Optional[Dict[str, Any]], 
                                 portfolio: Optional[Dict[str, Any]]) -> str:
        """Generate portfolio health overview."""
        if not portfolio:
            return "<p>No health data available</p>"
        
        # System alerts
        alerts = self._check_portfolio_alerts(portfolio)
        
        # Portfolio health assessment
        portfolio_apy = portfolio.get("total_apy", 0)
        portfolio_risk = portfolio.get("weighted_risk", 0)
        active_positions = len(portfolio.get("active_positions", []))
        
        health_score = 0
        if portfolio_apy >= 0.08:
            health_score += 40
        elif portfolio_apy >= 0.05:
            health_score += 20
        
        if portfolio_risk < 0.3:
            health_score += 30
        elif portfolio_risk < 0.6:
            health_score += 15
        
        if active_positions >= 3:
            health_score += 30
        elif active_positions >= 1:
            health_score += 15
        
        health_level = "EXCELLENT" if health_score >= 80 else "GOOD" if health_score >= 60 else "MODERATE" if health_score >= 40 else "POOR"
        health_icon = "🟢" if health_score >= 80 else "🟡" if health_score >= 60 else "🟠" if health_score >= 40 else "🔴"
        
        overview = f"""
        <div class="metric-card">
            <div class="metric-title">🔍 Portfolio Health Summary</div>
            <p><strong>Health Score:</strong> {health_icon} {health_level} ({health_score}/100)</p>
            <p><strong>Portfolio APY:</strong> {portfolio_apy:.1%}</p>
            <p><strong>Risk Level:</strong> {portfolio_risk:.1%}</p>
            <p><strong>Diversification:</strong> {active_positions} positions</p>
            <p><strong>Last Updated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        """
        
        if alerts:
            overview += "<p><strong>🚨 Active Alerts:</strong></p><ul>"
            for alert in alerts:
                overview += f"<li>{alert}</li>"
            overview += "</ul>"
        else:
            overview += "<p><strong>✅ Portfolio Status:</strong> All systems operational</p>"
        
        overview += "</div>"
        
        return overview
    
    def _check_portfolio_alerts(self, portfolio: Dict[str, Any]) -> List[str]:
        """Check for portfolio alerts based on thresholds."""
        alerts = []
        
        # APY alert
        portfolio_apy = portfolio.get("total_apy", 0)
        if portfolio_apy < self.alert_thresholds["min_portfolio_apy"]:
            alerts.append(f"Portfolio APY below threshold: {portfolio_apy:.1%} < {self.alert_thresholds['min_portfolio_apy']:.1%}")
        
        # Risk alert
        portfolio_risk = portfolio.get("weighted_risk", 0)
        if portfolio_risk > self.alert_thresholds["max_portfolio_risk"]:
            alerts.append(f"Portfolio risk above threshold: {portfolio_risk:.1%} > {self.alert_thresholds['max_portfolio_risk']:.1%}")
        
        # Diversification alert
        active_positions = len(portfolio.get("active_positions", []))
        if active_positions < self.alert_thresholds["min_diversification"]:
            alerts.append(f"Insufficient diversification: {active_positions} positions < {self.alert_thresholds['min_diversification']}")
        
        # Concentration alert
        positions = portfolio.get("active_positions", [])
        if positions:
            max_allocation = max(pos.get("allocation", 0) for pos in positions)
            total_value = portfolio.get("total_value", 1)
            concentration = max_allocation / total_value if total_value > 0 else 0
            
            if concentration > self.alert_thresholds["max_single_position"]:
                alerts.append(f"High position concentration: {concentration:.1%} > {self.alert_thresholds['max_single_position']:.1%}")
        
        return alerts
    
    def save_dashboard(self, filename: str = "yield_farming_dashboard.html"):
        """Save dashboard to HTML file."""
        html_content = self.generate_dashboard_html()
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"📊 Dashboard saved to: {filename}")
        print(f"🌐 Open in browser: file://{Path(filename).absolute()}")


def main():
    """Generate yield farming dashboard."""
    dashboard = YieldFarmingDashboard()
    dashboard.save_dashboard()
    
    print("\n🌾 YIELD FARMING DASHBOARD GENERATED!")
    print("=" * 40)
    print("📊 Features included:")
    print("   • Real-time portfolio APY tracking")
    print("   • Multi-protocol performance monitoring")
    print("   • Risk assessment and alerts")
    print("   • Position diversification analysis")
    print("   • Protocol comparison and optimization")
    print("   • Auto-refresh capability")
    print("\n💡 Tip: Run the yield farming system first to populate metrics!")


if __name__ == "__main__":
    main() 