#!/usr/bin/env python3
"""
Cascade System Monitoring Dashboard
===================================
Real-time monitoring and visualization for cascade validation metrics.
"""

import json
import time
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime, timedelta


class CascadeDashboard:
    """Real-time monitoring dashboard for cascade system."""
    
    def __init__(self):
        self.metrics_file = "validation_metrics.json"
        self.benchmark_file = "cascade_benchmarks.json"
        self.alert_thresholds = {
            "critical_pass_rate": 0.8,
            "overall_score": 70.0,
            "success_rate": 0.75,
            "max_duration": 15.0
        }
    
    def generate_dashboard_html(self) -> str:
        """Generate HTML dashboard with real-time metrics."""
        
        # Load latest metrics
        metrics = self._load_latest_metrics()
        benchmarks = self._load_benchmark_history()
        
        # Generate dashboard HTML
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🎯 Cascade System Dashboard</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
        }}
        .container {{
            max-width: 1200px;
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
        .scenario-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .scenario-card {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border: 1px solid #e9ecef;
        }}
        .grade-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 0.9em;
        }}
        .grade-a {{ background-color: #d4edda; color: #155724; }}
        .grade-b {{ background-color: #d1ecf1; color: #0c5460; }}
        .grade-c {{ background-color: #fff3cd; color: #856404; }}
        .grade-d {{ background-color: #f8d7da; color: #721c24; }}
        .grade-f {{ background-color: #f8d7da; color: #721c24; }}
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
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 Cascade System Dashboard</h1>
            <p>Real-time Performance Monitoring & Validation Metrics</p>
        </div>
        
        <div class="refresh-info">
            📊 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 
            🔄 Auto-refresh every 30 seconds
        </div>
        
        <div class="metrics-grid">
            {self._generate_metric_cards(metrics)}
        </div>
        
        <div style="padding: 0 30px 30px 30px;">
            <h2>📈 Scenario Performance</h2>
            <div class="scenario-grid">
                {self._generate_scenario_cards(metrics)}
            </div>
            
            <h2>🎯 System Health Overview</h2>
            {self._generate_health_overview(metrics, benchmarks)}
        </div>
        
        <div class="footer">
            🚀 Universal Faucet Cascade System | Production Ready Validation Framework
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
        """Load the latest validation metrics."""
        try:
            if Path(self.metrics_file).exists():
                with open(self.metrics_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return None
    
    def _load_benchmark_history(self) -> List[Dict[str, Any]]:
        """Load benchmark history."""
        try:
            if Path(self.benchmark_file).exists():
                with open(self.benchmark_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return []
    
    def _generate_metric_cards(self, metrics: Optional[Dict[str, Any]]) -> str:
        """Generate metric cards HTML."""
        if not metrics:
            return """
            <div class="metric-card danger">
                <div class="metric-title">⚠️ No Data Available</div>
                <div class="metric-value">—</div>
                <div class="metric-subtitle">Run test suite to see metrics</div>
            </div>
            """
        
        cards = []
        
        # Overall Grade Card
        overall_grade = metrics.get("quality_metrics", {}).get("overall_grade", "F")
        grade_class = f"grade-{overall_grade.lower()}"
        card_class = "success" if overall_grade in ["A", "B"] else "warning" if overall_grade == "C" else "danger"
        
        cards.append(f"""
        <div class="metric-card {card_class}">
            <div class="metric-title">🏆 Overall Grade</div>
            <div class="metric-value"><span class="grade-badge {grade_class}">{overall_grade}</span></div>
            <div class="metric-subtitle">System performance grade</div>
        </div>
        """)
        
        # Critical Pass Rate
        critical_rate = metrics.get("pass_rates", {}).get("critical", 0)
        critical_class = "success" if critical_rate >= 0.9 else "warning" if critical_rate >= 0.7 else "danger"
        
        cards.append(f"""
        <div class="metric-card {critical_class}">
            <div class="metric-title">🔴 Critical Pass Rate</div>
            <div class="metric-value">{critical_rate:.1%}</div>
            <div class="metric-subtitle">{metrics.get('validation_counts', {}).get('critical_passed', 0)}/{metrics.get('validation_counts', {}).get('critical_total', 0)} critical validations</div>
        </div>
        """)
        
        # Overall Pass Rate
        overall_rate = metrics.get("pass_rates", {}).get("overall", 0)
        overall_class = "success" if overall_rate >= 0.8 else "warning" if overall_rate >= 0.6 else "danger"
        
        cards.append(f"""
        <div class="metric-card {overall_class}">
            <div class="metric-title">📊 Overall Pass Rate</div>
            <div class="metric-value">{overall_rate:.1%}</div>
            <div class="metric-subtitle">{metrics.get('total_validations', 0)} total validations</div>
        </div>
        """)
        
        # Production Readiness
        prod_ready = metrics.get("quality_metrics", {}).get("production_readiness", False)
        confidence = metrics.get("quality_metrics", {}).get("deployment_confidence", "LOW")
        prod_class = "success" if prod_ready else "warning" if confidence == "MEDIUM" else "danger"
        
        cards.append(f"""
        <div class="metric-card {prod_class}">
            <div class="metric-title">🚀 Production Ready</div>
            <div class="metric-value">{"✅" if prod_ready else "⚠️"}</div>
            <div class="metric-subtitle">Confidence: {confidence}</div>
        </div>
        """)
        
        return "".join(cards)
    
    def _generate_scenario_cards(self, metrics: Optional[Dict[str, Any]]) -> str:
        """Generate scenario performance cards."""
        if not metrics or "scenario_performance" not in metrics:
            return "<div class='scenario-card'>No scenario data available</div>"
        
        cards = []
        scenario_scores = metrics["scenario_performance"]
        
        for scenario, score in scenario_scores.items():
            # Determine grade
            if score >= 90:
                grade = "A"
            elif score >= 80:
                grade = "B"
            elif score >= 70:
                grade = "C"
            elif score >= 60:
                grade = "D"
            else:
                grade = "F"
            
            grade_class = f"grade-{grade.lower()}"
            scenario_name = scenario.replace('_', ' ').title()
            
            # Status indicator
            status_class = "status-green" if grade in ["A", "B"] else "status-yellow" if grade == "C" else "status-red"
            
            cards.append(f"""
            <div class="scenario-card">
                <h4><span class="status-indicator {status_class}"></span>{scenario_name}</h4>
                <div style="margin: 10px 0;">
                    <span class="grade-badge {grade_class}">Grade {grade}</span>
                    <span style="margin-left: 10px; font-weight: bold;">{score:.1f}/100</span>
                </div>
            </div>
            """)
        
        return "".join(cards)
    
    def _generate_health_overview(self, metrics: Optional[Dict[str, Any]], 
                                 benchmarks: List[Dict[str, Any]]) -> str:
        """Generate system health overview."""
        if not metrics:
            return "<p>No health data available</p>"
        
        # System alerts
        alerts = self._check_system_alerts(metrics)
        
        # Performance trend
        trend = "STABLE"
        if len(benchmarks) >= 2:
            recent_score = benchmarks[-1].get("performance_statistics", {}).get("avg_score", 0)
            previous_score = benchmarks[-2].get("performance_statistics", {}).get("avg_score", 0)
            
            if recent_score > previous_score + 5:
                trend = "IMPROVING"
            elif recent_score < previous_score - 5:
                trend = "DECLINING"
        
        trend_icon = "📈" if trend == "IMPROVING" else "📉" if trend == "DECLINING" else "📊"
        
        overview = f"""
        <div class="metric-card">
            <div class="metric-title">🔍 System Health Summary</div>
            <p><strong>Performance Trend:</strong> {trend_icon} {trend}</p>
            <p><strong>Total Validations:</strong> {metrics.get('total_validations', 0)}</p>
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
    
    def _check_system_alerts(self, metrics: Dict[str, Any]) -> List[str]:
        """Check for system alerts based on thresholds."""
        alerts = []
        
        # Critical pass rate alert
        critical_rate = metrics.get("pass_rates", {}).get("critical", 0)
        if critical_rate < self.alert_thresholds["critical_pass_rate"]:
            alerts.append(f"Critical pass rate below threshold: {critical_rate:.1%} < {self.alert_thresholds['critical_pass_rate']:.1%}")
        
        # Overall performance alert
        overall_grade = metrics.get("quality_metrics", {}).get("overall_grade", "F")
        if overall_grade in ["D", "F"]:
            alerts.append(f"System performance grade is {overall_grade} - immediate attention required")
        
        # Production readiness alert
        if not metrics.get("quality_metrics", {}).get("production_readiness", False):
            alerts.append("System not marked as production ready")
        
        return alerts
    
    def save_dashboard(self, filename: str = "cascade_dashboard.html"):
        """Save dashboard to HTML file."""
        html_content = self.generate_dashboard_html()
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"📊 Dashboard saved to: {filename}")
        print(f"🌐 Open in browser: file://{Path(filename).absolute()}")


def main():
    """Generate cascade dashboard."""
    dashboard = CascadeDashboard()
    dashboard.save_dashboard()
    
    print("\n🎯 CASCADE DASHBOARD GENERATED!")
    print("=" * 40)
    print("📊 Features included:")
    print("   • Real-time metrics display")
    print("   • Scenario performance breakdown")
    print("   • System health monitoring")
    print("   • Production readiness indicators")
    print("   • Auto-refresh capability")
    print("\n💡 Tip: Run the test suite first to populate metrics!")


if __name__ == "__main__":
    main()