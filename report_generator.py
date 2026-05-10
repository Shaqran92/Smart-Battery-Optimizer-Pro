"""
Report Generation and Data Export
Generate PDF/Excel reports and export battery/performance analytics
"""
import logging
import json
import csv
from datetime import datetime, timedelta
from pathlib import Path
import statistics

logger = logging.getLogger(__name__)

class ReportGenerator:
    """Generate reports and export data"""
    
    def __init__(self):
        self.reports_dir = Path.home() / ".battery_optimizer" / "reports"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_battery_health_report(self, metrics, health_advisor=None):
        """Generate comprehensive battery health report
        
        Args:
            metrics: Current battery metrics dict
            health_advisor: BatteryHealthAdvisor instance
        
        Returns:
            dict: Report data
        """
        try:
            report = {
                "report_type": "Battery Health Report",
                "generated_date": datetime.now().isoformat(),
                "metrics": {
                    "current_health": metrics.get("health_percent", 0),
                    "wear_level": metrics.get("wear_level", 0),
                    "design_capacity": metrics.get("design_capacity", 0),
                    "full_charge_capacity": metrics.get("full_charge_capacity", 0),
                    "cycle_count": metrics.get("cycle_count", 0),
                    "temperature": metrics.get("temperature", "N/A")
                }
            }
            
            if health_advisor:
                lifespan = health_advisor.estimate_lifespan_remaining()
                replacement = health_advisor.predict_replacement_date()
                report["lifespan_estimate"] = lifespan
                report["replacement_prediction"] = replacement
                report["charging_recommendations"] = health_advisor.get_charging_recommendations()
            
            return report
        except Exception as e:
            logger.debug(f"Error generating health report: {e}")
            return {}
    
    def generate_performance_report(self, app_power_monitor=None, efficiency_scorer=None):
        """Generate performance and efficiency report
        
        Returns:
            dict: Report data
        """
        try:
            report = {
                "report_type": "Performance Report",
                "generated_date": datetime.now().isoformat()
            }
            
            if app_power_monitor:
                report["top_power_consumers"] = app_power_monitor.get_top_power_consumers(top_n=10)
                report["daily_summary"] = app_power_monitor.get_daily_summary()
            
            if efficiency_scorer:
                report["current_efficiency"] = {
                    "score": efficiency_scorer.current_score,
                    "grade": efficiency_scorer.current_score // 10,
                    "weekly_trend": efficiency_scorer.get_weekly_trend()
                }
            
            return report
        except Exception as e:
            logger.debug(f"Error generating performance report: {e}")
            return {}
    
    def export_to_json(self, data, filename=None):
        """Export data to JSON file
        
        Args:
            data: Data dictionary to export
            filename: Custom filename (auto-generated if not provided)
        
        Returns:
            Path: Path to exported file
        """
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"battery_report_{timestamp}.json"
            
            filepath = self.reports_dir / filename
            
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Report exported to {filepath}")
            return filepath
        except Exception as e:
            logger.debug(f"Error exporting to JSON: {e}")
            return None
    
    def export_to_csv(self, data_list, columns, filename=None):
        """Export list of dictionaries to CSV
        
        Args:
            data_list: List of dictionaries
            columns: List of column names
            filename: Custom filename
        
        Returns:
            Path: Path to exported file
        """
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"battery_data_{timestamp}.csv"
            
            filepath = self.reports_dir / filename
            
            with open(filepath, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=columns)
                writer.writeheader()
                writer.writerows(data_list)
            
            logger.info(f"Data exported to {filepath}")
            return filepath
        except Exception as e:
            logger.debug(f"Error exporting to CSV: {e}")
            return None
    
    def generate_weekly_summary(self, efficiency_scorer=None, battery_predictor=None):
        """Generate weekly summary report
        
        Returns:
            dict: Weekly summary
        """
        try:
            summary = {
                "report_type": "Weekly Summary",
                "week_of": (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d"),
                "generated": datetime.now().isoformat()
            }
            
            if efficiency_scorer:
                summary["efficiency"] = {
                    "average_score": efficiency_scorer.current_score,
                    "weekly_trend": efficiency_scorer.get_weekly_trend(),
                    "achievements_unlocked": len(efficiency_scorer.achievements)
                }
            
            if battery_predictor:
                summary["battery"] = {
                    "avg_discharge_rate": battery_predictor.get_average_discharge_rate(),
                    "hourly_stats": battery_predictor.get_hourly_discharge_stats(),
                    "trend": battery_predictor.get_drain_trend()
                }
            
            return summary
        except Exception as e:
            logger.debug(f"Error generating weekly summary: {e}")
            return {}
    
    def generate_monthly_analytics(self, history_data):
        """Generate monthly analytics report
        
        Args:
            history_data: Historical data dictionary
        
        Returns:
            dict: Monthly analytics
        """
        try:
            analytics = {
                "report_type": "Monthly Analytics",
                "month": datetime.now().strftime("%Y-%m"),
                "generated": datetime.now().isoformat()
            }
            
            # Calculate statistics
            if "efficiency_scores" in history_data:
                scores = history_data["efficiency_scores"]
                analytics["efficiency"] = {
                    "average": round(statistics.mean(scores), 1) if scores else 0,
                    "median": round(statistics.median(scores), 1) if scores else 0,
                    "best_day": max(scores) if scores else 0,
                    "worst_day": min(scores) if scores else 0
                }
            
            if "discharge_rates" in history_data:
                rates = history_data["discharge_rates"]
                analytics["battery"] = {
                    "average_discharge": round(statistics.mean(rates), 2) if rates else 0,
                    "peak_discharge": round(max(rates), 2) if rates else 0,
                    "min_discharge": round(min(rates), 2) if rates else 0
                }
            
            return analytics
        except Exception as e:
            logger.debug(f"Error generating monthly analytics: {e}")
            return {}
    
    def get_export_options(self):
        """Get available export formats and options
        
        Returns:
            list: Available export options
        """
        return [
            {
                "format": "JSON",
                "extension": ".json",
                "description": "Machine-readable JSON format - good for backups",
                "supports": ["battery_health", "performance", "efficiency"]
            },
            {
                "format": "CSV",
                "extension": ".csv",
                "description": "Spreadsheet format - open in Excel/Sheets",
                "supports": ["power_usage", "discharge_history", "efficiency_scores"]
            },
            {
                "format": "Text Report",
                "extension": ".txt",
                "description": "Human-readable text summary - email-friendly",
                "supports": ["battery_health", "weekly_summary", "recommendations"]
            }
        ]
    
    def export_all_data(self):
        """Export complete battery optimizer dataset
        
        Returns:
            dict: Export information
        """
        try:
            export_info = {
                "exported_date": datetime.now().isoformat(),
                "files": []
            }
            
            # This would typically read from all the various data files
            # and export them together
            
            return export_info
        except Exception as e:
            logger.debug(f"Error exporting all data: {e}")
            return {}
    
    def list_exported_reports(self):
        """List all previously exported reports
        
        Returns:
            list: List of report files with metadata
        """
        try:
            reports = []
            for file in sorted(self.reports_dir.glob("*"), reverse=True):
                if file.is_file():
                    reports.append({
                        "name": file.name,
                        "size": file.stat().st_size,
                        "created": datetime.fromtimestamp(file.stat().st_mtime).isoformat(),
                        "path": str(file)
                    })
            return reports
        except Exception as e:
            logger.debug(f"Error listing reports: {e}")
            return []
    
    def create_text_summary(self, report_data):
        """Create human-readable text summary
        
        Returns:
            str: Formatted text report
        """
        try:
            text = "=" * 70 + "\n"
            text += "BATTERY OPTIMIZER REPORT\n"
            text += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            text += "=" * 70 + "\n\n"
            
            # Add battery health section
            if "metrics" in report_data:
                text += "BATTERY HEALTH\n"
                text += "-" * 70 + "\n"
                metrics = report_data["metrics"]
                text += f"Current Health: {metrics.get('current_health', 'N/A')}%\n"
                text += f"Wear Level: {metrics.get('wear_level', 'N/A')}%\n"
                text += f"Cycle Count: {metrics.get('cycle_count', 'N/A')}\n"
                text += f"Temperature: {metrics.get('temperature', 'N/A')}°C\n\n"
            
            # Add recommendations
            if "recommendations" in report_data:
                text += "RECOMMENDATIONS\n"
                text += "-" * 70 + "\n"
                for rec in report_data["recommendations"]:
                    text += f"• {rec}\n"
                text += "\n"
            
            text += "=" * 70 + "\n"
            return text
        except Exception as e:
            logger.debug(f"Error creating text summary: {e}")
            return ""

# Singleton instance
_report_generator = None

def get_report_generator():
    """Get or create singleton generator"""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator
