"""
Battery Health Prediction and Replacement Advisor
Estimates battery lifespan and provides replacement recommendations
"""
import logging
from datetime import datetime, timedelta
import json
from pathlib import Path
from battery_health import BatteryHealth

logger = logging.getLogger(__name__)

class BatteryHealthAdvisor:
    """Predict battery lifespan and provide maintenance advice"""
    
    def __init__(self):
        self.health_file = Path.home() / ".battery_optimizer" / "battery_health_advisory.json"
        self.health_file.parent.mkdir(parents=True, exist_ok=True)
        self.battery_health = BatteryHealth()
        self._load_data()
    
    def _load_data(self):
        """Load historical health data"""
        try:
            if self.health_file.exists():
                with open(self.health_file, 'r') as f:
                    self.data = json.load(f)
            else:
                self.data = {"measurements": [], "first_recorded": datetime.now().isoformat()}
        except Exception as e:
            logger.debug(f"Failed to load health data: {e}")
            self.data = {"measurements": [], "first_recorded": datetime.now().isoformat()}
    
    def _save_data(self):
        """Save health data"""
        try:
            with open(self.health_file, 'w') as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            logger.debug(f"Failed to save health data: {e}")
    
    def record_health(self):
        """Record current battery health measurement"""
        try:
            metrics = self.battery_health.get_health_metrics()
            if metrics:
                measurement = {
                    "timestamp": datetime.now().isoformat(),
                    "health_percent": metrics.get("health_percent", 100),
                    "wear_level": metrics.get("wear_level", 0),
                    "cycle_count": metrics.get("cycle_count", 0)
                }
                self.data["measurements"].append(measurement)
                
                # Keep only last 365 measurements (roughly one per day)
                if len(self.data["measurements"]) > 365:
                    self.data["measurements"] = self.data["measurements"][-365:]
                
                self._save_data()
        except Exception as e:
            logger.debug(f"Error recording health: {e}")
    
    def estimate_lifespan_remaining(self):
        """Estimate remaining battery lifespan
        
        Returns:
            dict: {"years": 2, "months": 3, "confidence": 0.8, "recommendation": "Good"}
        """
        try:
            metrics = self.battery_health.get_health_metrics()
            if not metrics:
                return {"years": 0, "months": 0, "confidence": 0, "recommendation": "Unknown"}
            
            health_percent = metrics.get("health_percent", 100)
            wear_level = metrics.get("wear_level", 0)
            cycle_count = metrics.get("cycle_count", 0)
            
            # Estimate based on health and wear
            # Modern batteries: 80% health = still good, 60% = consider replacement, 40% = urgent
            if health_percent >= 80:
                estimated_years = 3
                recommendation = "Excellent - No action needed"
            elif health_percent >= 70:
                estimated_years = 2
                recommendation = "Good - Monitor regularly"
            elif health_percent >= 60:
                estimated_years = 1
                recommendation = "Fair - Plan replacement within 1 year"
            elif health_percent >= 50:
                estimated_years = 0
                estimated_months = 6
                recommendation = "Poor - Replace soon"
            else:
                estimated_years = 0
                estimated_months = 3
                recommendation = "Critical - Replace immediately"
            
            # Calculate confidence based on data points
            measurements = len(self.data.get("measurements", []))
            confidence = min(1.0, measurements / 30.0)  # Higher with more data
            
            months = estimated_years * 12
            if 'estimated_months' in locals():
                months += estimated_months
            
            years = months // 12
            remaining_months = months % 12
            
            return {
                "years": int(years),
                "months": int(remaining_months),
                "confidence": round(confidence, 2),
                "recommendation": recommendation,
                "current_health": health_percent,
                "wear_level": wear_level,
                "cycle_count": cycle_count
            }
        except Exception as e:
            logger.debug(f"Error estimating lifespan: {e}")
            return {"years": 0, "months": 0, "confidence": 0, "recommendation": "Error"}
    
    def get_aging_trend(self):
        """Get battery aging trend
        
        Returns:
            str: "rapid" | "normal" | "slow" | "unknown"
        """
        try:
            measurements = self.data.get("measurements", [])
            if len(measurements) < 2:
                return "unknown"
            
            # Compare health decline over measurements
            health_values = [m["health_percent"] for m in measurements]
            
            if len(health_values) < 2:
                return "unknown"
            
            first_health = health_values[0]
            last_health = health_values[-1]
            
            # Calculate health loss per measurement
            health_loss_per_point = (first_health - last_health) / len(health_values)
            
            if health_loss_per_point > 0.5:
                return "rapid"
            elif health_loss_per_point > 0.1:
                return "normal"
            else:
                return "slow"
        except Exception as e:
            logger.debug(f"Error getting aging trend: {e}")
            return "unknown"
    
    def get_charging_recommendations(self):
        """Get personalized charging recommendations to extend lifespan
        
        Returns:
            list: ["Charge to 80%", "Avoid fast charging", ...]
        """
        try:
            advice = []
            lifespan = self.estimate_lifespan_remaining()
            
            if lifespan["years"] == 0 and lifespan["months"] < 6:
                advice.append("Battery needs replacement soon")
            
            # General recommendations based on health
            if lifespan["confidence"] > 0.7:  # Good data
                if lifespan["current_health"] < 50:
                    advice.append("Avoid fast charging - use standard charger")
                    advice.append("Keep battery between 20-80% when possible")
                    advice.append("Avoid high temperatures during charging")
                elif lifespan["current_health"] < 70:
                    advice.append("Charge to 80% when possible (stop before 100%)")
                    advice.append("Avoid deep discharges (below 20%)")
                else:
                    advice.append("Normal charging practices are fine")
                    advice.append("Consider charging to 80% for maximum lifespan")
            
            aging = self.get_aging_trend()
            if aging == "rapid":
                advice.append("Battery aging rapidly - check for excessive heat")
            
            if not advice:
                advice.append("Monitor battery health regularly")
            
            return advice
        except Exception as e:
            logger.debug(f"Error getting recommendations: {e}")
            return ["Monitor battery health regularly"]
    
    def predict_replacement_date(self):
        """Predict when battery should be replaced
        
        Returns:
            dict: {"date": "2027-03-15", "days_remaining": 420, "status": "Good"}
        """
        try:
            lifespan = self.estimate_lifespan_remaining()
            years = lifespan["years"]
            months = lifespan["months"]
            
            # Calculate replacement date
            replacement_date = datetime.now() + timedelta(days=years*365 + months*30)
            days_remaining = (replacement_date - datetime.now()).days
            
            if lifespan["current_health"] < 50:
                status = "Critical - Replace Soon"
            elif lifespan["current_health"] < 70:
                status = "Poor - Plan Replacement"
            elif lifespan["current_health"] < 80:
                status = "Fair - Monitor"
            else:
                status = "Good - No Action"
            
            return {
                "date": replacement_date.strftime("%Y-%m-%d"),
                "days_remaining": days_remaining,
                "status": status,
                "health_percent": lifespan["current_health"],
                "confidence": lifespan["confidence"]
            }
        except Exception as e:
            logger.debug(f"Error predicting replacement date: {e}")
            return {}

# Singleton instance
_battery_advisor = None

def get_battery_health_advisor():
    """Get or create singleton advisor"""
    global _battery_advisor
    if _battery_advisor is None:
        _battery_advisor = BatteryHealthAdvisor()
    return _battery_advisor
