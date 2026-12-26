# Infrastructure Layer - ML Health Predictor
# Improved with realistic algorithms and real-time data integration

import logging
from typing import Optional, List, Dict

from src.domain.entities import BatteryState, HealthMetrics
from src.domain.interfaces import MLPredictor

logger = logging.getLogger(__name__)


class SimpleMLPredictor(MLPredictor):
    """
    Enhanced ML-based predictor using statistical and physics-based models.
    Uses realistic Li-ion battery degradation formulas.
    """

    # Li-ion battery constants (based on research data)
    MAX_CYCLES = 500  # Standard laptop battery rated cycles
    CAPACITY_AT_EOL = 80  # % capacity at end of life (industry standard)

    # Temperature impact coefficients (Arrhenius equation simplified)
    TEMP_BASELINE = 25  # °C - ideal temperature
    TEMP_DEGRADATION_FACTOR = 0.02  # Per degree above 25°C

    # Voltage stress factors
    HIGH_VOLTAGE_THRESHOLD = 4.2  # V - stress point
    LOW_VOLTAGE_THRESHOLD = 3.0  # V - minimum safe

    def __init__(self):
        self._anomaly_thresholds = {
            "rapid_discharge": 25,  # W discharge rate
            "high_temp": 45,  # °C
            "low_temp": 5,  # °C
            "critical_low": 5,  # % battery
            "overcharge_time": 3600,  # seconds at 100%
        }
        self._historical_data = []  # Store for trend analysis

    def predict_health_degradation(
        self, current_health: float, cycle_count: int, usage_pattern: dict
    ) -> dict:
        """
        Predict future health degradation using multi-factor analysis.

        Algorithm:
        1. Calculate base degradation from cycle count
        2. Apply temperature stress factor
        3. Apply charge pattern stress factor
        4. Project timeline to health thresholds
        """
        try:
            # 1. Base degradation rate per cycle (non-linear model)
            # Li-ion batteries degrade faster as they age
            if cycle_count < 200:
                base_rate = 0.02  # 0.02% per cycle for new battery
            elif cycle_count < 400:
                base_rate = 0.04  # 0.04% per cycle for mid-life
            else:
                base_rate = 0.06  # 0.06% per cycle for aged battery

            # 2. Temperature stress factor (Arrhenius model)
            avg_temp = usage_pattern.get("avg_temperature", 30)
            if avg_temp > self.TEMP_BASELINE:
                temp_factor = (
                    1 + (avg_temp - self.TEMP_BASELINE) * self.TEMP_DEGRADATION_FACTOR
                )
            else:
                temp_factor = (
                    1.0  # Cold doesn't accelerate degradation (but affects capacity)
                )

            # 3. Charge pattern stress factors
            avg_charge_level = usage_pattern.get("avg_charge_level", 60)
            cycles_per_day = usage_pattern.get(
                "charge_cycles_per_day", usage_pattern.get("cycles_per_month", 30) / 30
            )

            # High SoC stress (keeping battery at 100%)
            if avg_charge_level > 85:
                charge_stress = 1.3
            elif avg_charge_level > 70:
                charge_stress = 1.0
            else:
                charge_stress = 0.9  # Lower average SoC is better

            # 4. Calculate effective degradation rate
            effective_rate = base_rate * temp_factor * charge_stress

            # 5. Project timeline to thresholds
            cycles_per_month = cycles_per_day * 30

            # Time to 80% health (industry "end of life")
            health_drop_to_80 = max(0, current_health - 80)
            cycles_to_80 = health_drop_to_80 / max(effective_rate, 0.01)
            months_to_80 = cycles_to_80 / max(cycles_per_month, 0.1)

            # Time to 60% health (unusable)
            health_drop_to_60 = max(0, current_health - 60)
            cycles_to_60 = health_drop_to_60 / max(effective_rate, 0.01)
            months_to_60 = cycles_to_60 / max(cycles_per_month, 0.1)

            # 6. Estimate total lifespan in years
            estimated_lifespan_years = months_to_60 / 12

            # 7. Calculate remaining useful cycles
            remaining_cycles = max(0, int((current_health - 60) / effective_rate))

            # 8. Calculate confidence based on data points
            data_quality = min(1.0, cycle_count / 100)  # More cycles = more data
            temp_reliability = 0.9 if avg_temp else 0.6  # Temperature data available?
            confidence = round(0.5 + (data_quality * 0.3) + (temp_reliability * 0.2), 2)

            # 9. Annual degradation projection
            annual_cycles = cycles_per_day * 365
            yearly_degradation = effective_rate * annual_cycles

            return {
                "months_to_80": round(max(0, months_to_80), 1),
                "months_to_50": round(
                    max(0, current_health - 50)
                    / effective_rate
                    / max(cycles_per_month, 0.1),
                    1,
                ),
                "months_to_60": round(max(0, months_to_60), 1),
                "estimated_lifespan_years": round(estimated_lifespan_years, 1),
                "estimated_remaining_cycles": remaining_cycles,
                "yearly_degradation_rate": round(yearly_degradation, 1),
                "effective_degradation_per_cycle": round(effective_rate, 3),
                "confidence": confidence,
                "health_status": self._get_health_status(current_health),
                "risk_factors": self._identify_risk_factors(
                    usage_pattern, current_health
                ),
            }

        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return {
                "months_to_80": 0,
                "months_to_60": 0,
                "confidence": 0.0,
                "error": str(e),
            }

    def _get_health_status(self, health: float) -> str:
        """Get human-readable health status"""
        if health >= 90:
            return "Excellent"
        elif health >= 80:
            return "Good"
        elif health >= 70:
            return "Fair"
        elif health >= 60:
            return "Poor"
        else:
            return "Critical - Replace Battery"

    def _identify_risk_factors(self, usage: dict, health: float) -> List[str]:
        """Identify risk factors with specific actionable recommendations"""
        risks = []

        avg_temp = usage.get("avg_temperature", 30)
        if avg_temp > 45:
            risks.append(
                "⚠️ Critical: Laptop running very hot! Clean vents, use cooling pad, avoid soft surfaces"
            )
        elif avg_temp > 40:
            risks.append(
                "🌡️ High temperature detected - Consider reducing CPU-intensive tasks"
            )

        avg_charge = usage.get("avg_charge_level", 60)
        if avg_charge > 90:
            risks.append(
                "💡 Tip: Avoid keeping battery at 100%. Unplug at 80% to extend lifespan by 30%"
            )
        elif avg_charge > 85:
            risks.append(
                "📊 Charging to 100% frequently. Consider using 80% charge limit"
            )

        cycles_per_day = usage.get("charge_cycles_per_day", 1)
        if cycles_per_day > 3:
            risks.append(
                "🔌 High charge frequency - Use battery saver mode to reduce cycles"
            )
        elif cycles_per_day > 2:
            risks.append(
                "📉 Multiple charge cycles daily - Consider keeping plugged in during intensive work"
            )

        if health < 70:
            risks.append(
                "🔋 Battery degraded significantly - Consider replacement within 6 months"
            )
        elif health < 75:
            risks.append("⚡ Battery showing wear - Avoid deep discharges below 20%")
        elif health < 80:
            risks.append(
                "📱 Battery at 80% health threshold - Optimize charging habits now"
            )

        # Add positive reinforcement
        if not risks:
            if health >= 90:
                risks.append(
                    "✅ Excellent! Battery in great condition with healthy usage patterns"
                )
            elif avg_charge <= 80 and cycles_per_day <= 1:
                risks.append(
                    "👍 Good charging habits! Keeping battery between 20-80% extends life"
                )

        return risks if risks else ["✅ No major risk factors - Keep up good habits!"]

    def detect_anomaly(self, state: BatteryState) -> Optional[str]:
        """
        Detect battery anomalies using multi-signal analysis.
        Returns anomaly description or None if normal.
        """
        try:
            anomalies = []

            # 1. High temperature detection (thermal runaway risk)
            if hasattr(state, "temperature") and state.temperature:
                if state.temperature > 50:
                    return (
                        "CRITICAL: Battery temperature >50°C - Risk of thermal runaway!"
                    )
                elif state.temperature > self._anomaly_thresholds["high_temp"]:
                    anomalies.append(
                        f"HIGH_TEMPERATURE: High temperature ({state.temperature}°C)"
                    )
                elif state.temperature < self._anomaly_thresholds["low_temp"]:
                    anomalies.append(
                        f"Low temperature ({state.temperature}°C) - Reduced capacity"
                    )

            # 2. Rapid discharge detection (power-hungry apps or hardware issue)
            if hasattr(state, "discharge_rate") and state.discharge_rate:
                if state.discharge_rate > self._anomaly_thresholds["rapid_discharge"]:
                    anomalies.append(f"Rapid discharge ({state.discharge_rate}W)")

            # 3. Critical battery level
            if state.percent <= self._anomaly_thresholds["critical_low"]:
                anomalies.append("Critical battery level - Plug in immediately")

            # 4. Charging anomaly - stuck at percentage
            if state.is_charging and hasattr(state, "charge_rate"):
                if state.charge_rate and state.charge_rate < 1 and state.percent < 95:
                    anomalies.append("Charging stalled - Check charger connection")

            # 5. Not charging when plugged in
            if state.power_plugged and not state.is_charging and state.percent < 100:
                # Could be normal if battery is managing heat
                pass

            if anomalies:
                return " | ".join(anomalies)

            return None

        except Exception as e:
            logger.error(f"Anomaly detection error: {e}")
            return None

    def predict_time_remaining(
        self, current_state: BatteryState, recent_states: List[BatteryState]
    ) -> Optional[int]:
        """
        Predict remaining battery time using exponential moving average.
        More accurate than simple system estimate.
        """
        try:
            if not recent_states or len(recent_states) < 3:
                return current_state.seconds_left

            # Filter only discharging states
            discharging_states = [
                s for s in recent_states if not s.is_charging and not s.power_plugged
            ]

            if len(discharging_states) < 2:
                return current_state.seconds_left

            # Calculate discharge rates with exponential weighting
            discharge_rates = []
            alpha = 0.3  # EMA weight (higher = more weight to recent)

            for i in range(1, len(discharging_states)):
                prev = discharging_states[i - 1]
                curr = discharging_states[i]

                time_diff = (curr.timestamp - prev.timestamp).total_seconds()
                if time_diff > 0 and time_diff < 3600:  # Valid reading within 1 hour
                    percent_diff = prev.percent - curr.percent
                    if percent_diff > 0:
                        rate_per_hour = (percent_diff / time_diff) * 3600
                        discharge_rates.append(rate_per_hour)

            if not discharge_rates:
                return current_state.seconds_left

            # Exponential moving average
            ema_rate = discharge_rates[0]
            for rate in discharge_rates[1:]:
                ema_rate = alpha * rate + (1 - alpha) * ema_rate

            if ema_rate <= 0.1:
                return None  # Essentially not discharging

            # Calculate remaining time
            remaining_hours = current_state.percent / ema_rate
            remaining_seconds = int(remaining_hours * 3600)

            # Cap at reasonable maximum (24 hours)
            return min(remaining_seconds, 86400)

        except Exception as e:
            logger.error(f"Time prediction error: {e}")
            return current_state.seconds_left


class EnergyScoreCalculator:
    """
    Calculates comprehensive energy efficiency score.
    Uses weighted multi-factor analysis with actionable recommendations.
    """

    def __init__(self):
        self.weights = {
            "health": 0.25,  # Battery health importance
            "temperature": 0.20,  # Thermal management
            "charging_habits": 0.25,  # User charging behavior
            "discharge_pattern": 0.15,  # Usage intensity
            "idle_efficiency": 0.15,  # Background optimization
        }

        self.grade_thresholds = {
            95: "A+",
            90: "A",
            85: "A-",
            80: "B+",
            75: "B",
            70: "B-",
            65: "C+",
            60: "C",
            55: "C-",
            50: "D",
            0: "F",
        }

    def calculate_score(self, health_metrics: HealthMetrics, usage_stats: Dict) -> Dict:
        """
        Calculate comprehensive energy efficiency score with detailed breakdown.
        """
        scores: dict[str, Optional[int]] = {}
        recommendations = []

        # 1. Health Score (25%) - Based on current battery condition
        health_pct = health_metrics.health_percent
        if health_pct >= 90:
            health_score = 100.0
        elif health_pct >= 80:
            health_score = 85 + (health_pct - 80)
        elif health_pct >= 70:
            health_score = 70 + (health_pct - 70) * 1.5
        else:
            health_score = max(0, health_pct)

        scores["health"] = round(health_score)
        if health_pct < 80:
            recommendations.append(
                "🔋 Battery health below 80%. Consider calibration or replacement."
            )

        # 2. Temperature Score (20%) - Optimal is 20-30°C
        temp = health_metrics.temperature or usage_stats.get("avg_temperature", 28)
        if 20 <= temp <= 30:
            temp_score = 100.0
        elif 15 <= temp < 20 or 30 < temp <= 35:
            temp_score = 85
        elif 10 <= temp < 15 or 35 < temp <= 40:
            temp_score = 70
        elif temp > 40:
            temp_score = max(0, 60 - (temp - 40) * 5)
        else:
            temp_score = 60

        scores["temperature"] = round(temp_score)
        if temp > 38:
            recommendations.append(
                "🌡️ High temperature detected. Improve ventilation and reduce load."
            )

        # 3. Charging Habits Score (25%)
        avg_charge = usage_stats.get("avg_charge_level", 60)
        deep_discharges = usage_stats.get("deep_discharges", 0)
        overcharges = usage_stats.get("overcharges", 0)

        # Optimal: 20-80% range
        if 40 <= avg_charge <= 70:
            charge_score = 100
        elif 30 <= avg_charge <= 80:
            charge_score = 90
        else:
            charge_score = 75

        # Penalize bad habits
        charge_score -= min(20, deep_discharges * 3)  # -3 per deep discharge
        charge_score -= min(15, overcharges * 2)  # -2 per overcharge

        scores["charging_habits"] = round(max(0, charge_score))
        if avg_charge > 85:
            recommendations.append(
                "⚡ Avoid keeping battery above 80%. Unplug at 80% for longevity."
            )
        if deep_discharges > 5:
            recommendations.append(
                "⬇️ Avoid deep discharges below 20%. Charge before hitting 20%."
            )

        # 4. Discharge Pattern Score (15%)
        avg_discharge = usage_stats.get("avg_discharge_rate", 10)  # Watts
        if avg_discharge < 8:
            discharge_score = 100
        elif avg_discharge < 15:
            discharge_score = 90
        elif avg_discharge < 25:
            discharge_score = 75
        else:
            discharge_score = max(50, 70 - (avg_discharge - 25))

        scores["discharge_pattern"] = round(discharge_score)
        if avg_discharge > 20:
            recommendations.append(
                "📊 High power usage. Close unused apps and reduce brightness."
            )

        # 5. Idle Efficiency Score (15%)
        idle_drain = usage_stats.get("idle_drain_rate", 0.5)  # %/hour
        if idle_drain < 0.5:
            idle_score = 100
        elif idle_drain < 1:
            idle_score = 90
        elif idle_drain < 2:
            idle_score = 75
        else:
            idle_score = max(40, 70 - (idle_drain - 2) * 10)

        scores["idle_efficiency"] = round(idle_score)
        if idle_drain > 1.5:
            recommendations.append(
                "💤 High idle drain. Check background processes and disable unnecessary services."
            )

        # Only include categories supported by observations in the weighted mean.
        if health_metrics.temperature is None and "avg_temperature" not in usage_stats:
            scores["temperature"] = None
        if "avg_charge_level" not in usage_stats:
            scores["charging_habits"] = None
        if "avg_discharge_rate" not in usage_stats:
            scores["discharge_pattern"] = None
        if "idle_drain_rate" not in usage_stats:
            scores["idle_efficiency"] = None
        available = {key: value for key, value in scores.items() if value is not None}
        total_score = sum(
            value * self.weights[key] for key, value in available.items()
        ) / sum(self.weights[key] for key in available)

        # Determine letter grade
        grade = "F"
        for threshold, letter in sorted(self.grade_thresholds.items(), reverse=True):
            if total_score >= threshold:
                grade = letter
                break

        # Add positive feedback if score is good
        if total_score >= 85 and not recommendations:
            recommendations.append(
                "✅ Excellent battery management! Keep up the good habits."
            )

        return {
            "score": round(total_score),
            "grade": grade,
            "breakdown": scores,
            "recommendations": recommendations[:5],  # Max 5 recommendations
            "summary": self._generate_summary(total_score, grade),
        }

    def _generate_summary(self, score: int, grade: str) -> str:
        """Generate a human-readable summary"""
        if score >= 90:
            return (
                "Your battery usage is optimal. Great job maintaining battery health!"
            )
        elif score >= 75:
            return "Good battery management with room for minor improvements."
        elif score >= 60:
            return "Average battery habits. Following recommendations can extend battery life."
        else:
            return "Battery usage patterns need attention. Consider adjusting habits to extend longevity."
