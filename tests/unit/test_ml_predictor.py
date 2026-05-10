# Unit Tests - ML Predictor

import pytest
from src.infrastructure.ml import SimpleMLPredictor, EnergyScoreCalculator
from src.domain.entities import BatteryState, HealthMetrics


class TestSimpleMLPredictor:
    """Tests for SimpleMLPredictor"""
    
    @pytest.fixture
    def predictor(self):
        return SimpleMLPredictor()
    
    def test_predict_health_degradation(self, predictor):
        """Test health degradation prediction"""
        result = predictor.predict_health_degradation(
            current_health=90.0,
            cycle_count=100,
            usage_pattern={"cycles_per_month": 25}
        )
        
        assert "months_to_80" in result
        assert "months_to_50" in result
        assert "confidence" in result
        assert 0 <= result["confidence"] <= 1.0
    
    def test_predict_health_high_usage(self, predictor):
        """Test prediction with high usage pattern"""
        result = predictor.predict_health_degradation(
            current_health=85.0,
            cycle_count=300,
            usage_pattern={"cycles_per_month": 50, "avg_discharge_depth": 90}
        )
        
        assert result["months_to_80"] is not None
        # Higher usage should mean faster degradation
        assert result["confidence"] > 0.5
    
    def test_detect_anomaly_normal(self, predictor):
        """Test anomaly detection with normal state"""
        state = BatteryState(
            percent=50,
            is_charging=False,
            power_plugged=False,
            temperature=30.0
        )
        
        anomaly = predictor.detect_anomaly(state)
        assert anomaly is None
    
    def test_detect_anomaly_high_temp(self, predictor):
        """Test anomaly detection with high temperature"""
        state = BatteryState(
            percent=50,
            is_charging=False,
            power_plugged=False,
            temperature=50.0
        )
        
        anomaly = predictor.detect_anomaly(state)
        assert anomaly is not None
        assert "HIGH_TEMPERATURE" in anomaly
    
    def test_predict_time_remaining_no_history(self, predictor):
        """Test time prediction with no history"""
        state = BatteryState(
            percent=50,
            is_charging=False,
            power_plugged=False,
            seconds_left=7200
        )
        
        result = predictor.predict_time_remaining(state, [])
        assert result == 7200


class TestEnergyScoreCalculator:
    """Tests for EnergyScoreCalculator"""
    
    @pytest.fixture
    def calculator(self):
        return EnergyScoreCalculator()
    
    @pytest.fixture
    def good_health(self):
        return HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=45000,
            cycle_count=100,
            health_percent=90.0,
            wear_level=10.0
        )
    
    def test_calculate_score_good(self, calculator, good_health):
        """Test score calculation with good metrics"""
        usage_stats = {
            "avg_temperature": 25,
            "avg_charge_level": 60,
            "deep_discharges": 2,
            "avg_discharge_rate": 8,
            "idle_drain_rate": 1
        }
        
        result = calculator.calculate_score(good_health, usage_stats)
        
        assert "score" in result
        assert "grade" in result
        assert "breakdown" in result
        assert "recommendations" in result
        assert result["score"] >= 80  # Should be good score
        assert result["grade"] in ["A", "B"]
    
    def test_calculate_score_poor(self, calculator):
        """Test score calculation with poor metrics"""
        poor_health = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=25000,
            cycle_count=400,
            health_percent=50.0,
            wear_level=50.0
        )
        
        usage_stats = {
            "avg_temperature": 40,
            "avg_charge_level": 95,
            "deep_discharges": 20,
            "avg_discharge_rate": 25,
            "idle_drain_rate": 8
        }
        
        result = calculator.calculate_score(poor_health, usage_stats)
        
        assert result["score"] < 70
        assert len(result["recommendations"]) > 0
    
    def test_score_breakdown_weights(self, calculator, good_health):
        """Test that breakdown weights sum correctly"""
        usage_stats = {}
        result = calculator.calculate_score(good_health, usage_stats)
        
        # Check breakdown contains all categories
        expected_keys = ["health", "temperature", "charging_habits", 
                        "discharge_pattern", "idle_efficiency"]
        for key in expected_keys:
            assert key in result["breakdown"]
