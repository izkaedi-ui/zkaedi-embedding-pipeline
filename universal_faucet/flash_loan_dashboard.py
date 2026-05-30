#!/usr/bin/env python3
"""
Flash Loan System Dashboard
===========================
Real-time monitoring and visualization for flash loan operations.
"""

import json
import time
import sys
import os
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


class FlashLoanDashboard:
    """Real-time monitoring dashboard for flash loan system."""
    
    def __init__(self):
        self.metrics_file = "flash_loan_metrics.json"
        self.validation_file = "flash_loan_validation_report.json"
        self.alert_thresholds = {
            "min_success_rate": 0.7,
            "min_profit_margin": 0.05,
            "max_risk_score": 0.8,
            "max_gas_usage": 400000
        }
    
    def generate_dashboard_html(self) -> str:
        """Generate HTML dashboard with real-time metrics."""
        
        # Load latest metrics
        metrics = self._load_latest_metrics()
        validation = self._load_validation_report()
        
        # Generate dashboard HTML
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>⚡ Flash Loan System Dashboard</title>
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
        .opportunity-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .opportunity-card {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border: 1px solid #e9ecef;
        }}
        .profit-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 0.9em;
        }}
        .profit-high {{ background-color: #d4edda; color: #155724; }}
        .profit-medium {{ background-color: #fff3cd; color: #856404; }}
        .profit-low {{ background-color: #f8d7da; color: #721c24; }}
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
        .chart-container {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin: 20px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .provider-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .provider-card {{
            background: #f8f9fa;
            border-radius: 8px;
            padding: 15px;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>⚡ Flash Loan System Dashboard</h1>
            <p>Real-time Arbitrage Monitoring & Risk Management</p>
        </div>
        
        <div class="refresh-info">
            📊 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 
            🔄 Auto-refresh every 30 seconds
        </div>
        
        <div class="metrics-grid">
            {self._generate_metric_cards(metrics, validation)}
        </div>
        
        <div style="padding: 0 30px 30px 30px;">
            <h2>📈 Live Opportunities</h2>
            <div class="opportunity-grid">
                {self._generate_opportunity_cards(metrics)}
            </div>
            
            <h2>🏦 Provider Performance</h2>
            <div class="provider-stats">
                {self._generate_provider_cards(metrics)}
            </div>
            
            <h2>🎯 System Health Overview</h2>
            {self._generate_health_overview(metrics, validation)}
        </div>
        
        <div class="footer">
            🚀 Universal Faucet Flash Loan System | Advanced Arbitrage Engine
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
        """Load the latest flash loan metrics."""
        try:
            if Path(self.metrics_file).exists():
                with open(self.metrics_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return None
    
    def _load_validation_report(self) -> Optional[Dict[str, Any]]:
        """Load validation report."""
        try:
            if Path(self.validation_file).exists():
                with open(self.validation_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return None
    
    def _generate_metric_cards(self, metrics: Optional[Dict[str, Any]], 
                              validation: Optional[Dict[str, Any]]) -> str:
        """Generate metric cards HTML."""
        if not metrics:
            return """
            <div class="metric-card danger">
                <div class="metric-title">⚠️ No Data Available</div>
                <div class="metric-value">—</div>
                <div class="metric-subtitle">Run flash loan system to see metrics</div>
            </div>
            """
        
        cards = []
        
        # Overall Performance Grade
        system_grade = validation.get("system_grade", "F") if validation else "F"
        grade_class = f"grade-{system_grade.lower()}"
        card_class = ("success" if system_grade in ["A", "B"] 
                     else "warning" if system_grade == "C" else "danger")
        
        cards.append(f"""
        <div class="metric-card {card_class}">
            <div class="metric-title">🏆 System Grade</div>
            <div class="metric-value"><span class="profit-badge {grade_class}">{system_grade}</span></div>
            <div class="metric-subtitle">Overall performance assessment</div>
        </div>
        """)
        
        # Success Rate
        success_rate = metrics.get("success_rate", 0)
        success_class = ("success" if success_rate >= 0.8 
                        else "warning" if success_rate >= 0.6 else "danger")
        
        cards.append(f"""
        <div class="metric-card {success_class}">
            <div class="metric-title">📊 Success Rate</div>
            <div class="metric-value">{success_rate:.1%}</div>
            <div class="metric-subtitle">{metrics.get('successful_trades', 0)}/{metrics.get('total_trades', 0)} successful trades</div>
        </div>
        """)
        
        # Total Profit
        total_profit = metrics.get("total_profit", 0)
        profit_class = ("success" if total_profit > 1000 
                       else "warning" if total_profit > 100 else "danger")
        
        cards.append(f"""
        <div class="metric-card {profit_class}">
            <div class="metric-title">💰 Total Profit</div>
            <div class="metric-value">${total_profit:,.2f}</div>
            <div class="metric-subtitle">Cumulative profit from all trades</div>
        </div>
        """)
        
        # Average Profit per Trade
        avg_profit = metrics.get("average_profit", 0)
        avg_class = ("success" if avg_profit > 100 
                    else "warning" if avg_profit > 20 else "danger")
        
        cards.append(f"""
        <div class="metric-card {avg_class}">
            <div class="metric-title">📈 Avg Profit/Trade</div>
            <div class="metric-value">${avg_profit:.2f}</div>
            <div class="metric-subtitle">Average profit per successful trade</div>
        </div>
        """)
        
        return "".join(cards)
    
    def _generate_opportunity_cards(self, metrics: Optional[Dict[str, Any]]) -> str:
        """Generate opportunity cards HTML."""
        if not metrics or "recent_opportunities" not in metrics:
            return "<div class='opportunity-card'>No opportunity data available</div>"
        
        cards = []
        opportunities = metrics["recent_opportunities"]
        
        for opp in opportunities[:6]:  # Show top 6 opportunities
            strategy = opp.get("strategy", "Unknown")
            profit = opp.get("expected_profit", 0)
            confidence = opp.get("confidence", 0)
            risk = opp.get("risk_score", 0)
            
            # Determine profit class
            if profit > 500:
                profit_class = "profit-high"
            elif profit > 100:
                profit_class = "profit-medium"
            else:
                profit_class = "profit-low"
            
            # Status indicator
            status_class = "status-green" if confidence > 0.8 else "status-yellow" if confidence > 0.6 else "status-red"
            
            cards.append(f"""
            <div class="opportunity-card">
                <h4><span class="status-indicator {status_class}"></span>{strategy.replace('_', ' ').title()}</h4>
                <div style="margin: 10px 0;">
                    <span class="profit-badge {profit_class}">${profit:.2f}</span>
                    <span style="margin-left: 10px; font-weight: bold;">Confidence: {confidence:.1%}</span>
                </div>
                <p><strong>Risk Score:</strong> {risk:.1%}</p>
            </div>
            """)
        
        return "".join(cards)
    
    def _generate_provider_cards(self, metrics: Optional[Dict[str, Any]]) -> str:
        """Generate provider performance cards."""
        providers = [
            {"name": "Aave", "fee": "0.09%", "max_amount": "$1M", "status": "active"},
            {"name": "Compound", "fee": "0.08%", "max_amount": "$500K", "status": "active"},
            {"name": "dYdX", "fee": "0.02%", "max_amount": "$2M", "status": "active"},
            {"name": "Balancer", "fee": "0.01%", "max_amount": "$10M", "status": "active"},
            {"name": "Uniswap V3", "fee": "0.30%", "max_amount": "$5M", "status": "active"}
        ]
        
        cards = []
        for provider in providers:
            status_class = "status-green" if provider["status"] == "active" else "status-red"
            
            cards.append(f"""
            <div class="provider-card">
                <h4><span class="status-indicator {status_class}"></span>{provider['name']}</h4>
                <p><strong>Fee:</strong> {provider['fee']}</p>
                <p><strong>Max Amount:</strong> {provider['max_amount']}</p>
                <p><strong>Status:</strong> {provider['status'].title()}</p>
            </div>
            """)
        
        return "".join(cards)
    
    def _generate_health_overview(self, metrics: Optional[Dict[str, Any]], 
                                 validation: Optional[Dict[str, Any]]) -> str:
        """Generate system health overview."""
        if not metrics:
            return "<p>No health data available</p>"
        
        # System alerts
        alerts = self._check_system_alerts(metrics, validation)
        
        # Performance trend
        trend = "STABLE"
        if validation and validation.get("overall_score", 0) > 85:
            trend = "IMPROVING"
        elif validation and validation.get("overall_score", 0) < 70:
            trend = "DECLINING"
        
        trend_icon = "📈" if trend == "IMPROVING" else "📉" if trend == "DECLINING" else "📊"
        
        overview = f"""
        <div class="metric-card">
            <div class="metric-title">🔍 System Health Summary</div>
            <p><strong>Performance Trend:</strong> {trend_icon} {trend}</p>
            <p><strong>Total Trades:</strong> {metrics.get('total_trades', 0)}</p>
            <p><strong>Best Trade:</strong> ${metrics.get('best_trade', 0):.2f}</p>
            <p><strong>Last Updated:</strong> {datetime.fromtimestamp(metrics.get('timestamp', time.time())).strftime('%Y-%m-%d %H:%M:%S')}</p>
        """
        
        if alerts:
            overview += "<p><strong>🚨 Active Alerts:</strong></p><ul>"
            for alert in alerts:
                overview += f"<li>{alert}</li>"
            overview += "</ul>"
        else:
            overview += "<p><strong>✅ System Status:</strong> All systems operational</p>"
        
        overview += "</div>"
        
        return overview
    
    def _check_system_alerts(self, metrics: Dict[str, Any], 
                            validation: Optional[Dict[str, Any]]) -> List[str]:
        """Check for system alerts based on thresholds."""
        alerts = []
        
        # Success rate alert
        success_rate = metrics.get("success_rate", 0)
        if success_rate < self.alert_thresholds["min_success_rate"]:
            alerts.append(f"Success rate below threshold: {success_rate:.1%} < {self.alert_thresholds['min_success_rate']:.1%}")
        
        # Profit margin alert
        avg_profit = metrics.get("average_profit", 0)
        if avg_profit < 20:  # $20 minimum average profit
            alerts.append(f"Average profit too low: ${avg_profit:.2f}")
        
        # Validation alerts
        if validation:
            critical_failures = validation.get("critical_failures", 0)
            if critical_failures > 0:
                alerts.append(f"Critical validation failures: {critical_failures}")
            
            system_grade = validation.get("system_grade", "F")
            if system_grade in ["D", "F"]:
                alerts.append(f"System performance grade is {system_grade} - immediate attention required")
        
        return alerts
    
    def save_dashboard(self, filename: str = "flash_loan_dashboard.html"):
        """Save dashboard to HTML file."""
        html_content = self.generate_dashboard_html()
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"📊 Dashboard saved to: {filename}")
        print(f"🌐 Open in browser: file://{Path(filename).absolute()}")


def main():
    """Generate flash loan dashboard."""
    dashboard = FlashLoanDashboard()
    dashboard.save_dashboard()
    
    print("\n⚡ FLASH LOAN DASHBOARD GENERATED!")
    print("=" * 40)
    print("📊 Features included:")
    print("   • Real-time profit tracking")
    print("   • Success rate monitoring")
    print("   • Opportunity visualization")
    print("   • Provider performance stats")
    print("   • System health alerts")
    print("   • Auto-refresh capability")
    print("\n💡 Tip: Run the flash loan system first to populate metrics!")


if __name__ == "__main__":
    main() 