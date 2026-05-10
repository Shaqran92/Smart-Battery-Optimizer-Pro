# Unit Tests - Domain Entities

import pytest
from datetime import datetime
from src.domain.entities import (
    BatteryState, 
    BatteryStatus,
    HealthMetrics, 
    HealthCondition,
    OptimizationResult,
    EnergyScore
)


class TestBatteryState:
    """Tests for BatteryState entity"""
    
    def test_create_battery_state(self):
        """Test basic creation"""
        state = BatteryState(
            percent=75,
            is_charging=False,
            power_plugged=False
        )
        assert state.percent == 75
        assert state.is_charging is False
        assert state.power_plugged is False
    
    def test_status_discharging(self):
        """Test status when discharging"""
        state = BatteryState(percent=50, is_charging=False, power_plugged=False)
        assert state.status == BatteryStatus.DISCHARGING
    
    def test_status_charging(self):
        """Test status when charging"""
        state = BatteryState(percent=50, is_charging=True, power_plugged=True)
        assert state.status == BatteryStatus.CHARGING
    
    def test_status_full(self):
        """Test status when full"""
        state = BatteryState(percent=100, is_charging=True, power_plugged=True)
        assert state.status == BatteryStatus.FULL
    
    def test_time_remaining_format(self):
        """Test time remaining formatting"""
        state = BatteryState(
            percent=50, 
            is_charging=False, 
            power_plugged=False,
            seconds_left=5400  # 1h 30m
        )
        assert state.time_remaining == "1h 30m"
    
    def test_time_remaining_none(self):
        """Test time remaining when not available"""
        state = BatteryState(percent=50, is_charging=True, power_plugged=True)
        assert state.time_remaining is None
    
    def test_is_low_battery(self):
        """Test low battery detection"""
        state = BatteryState(percent=15, is_charging=False, power_plugged=False)
        assert state.is_low_battery(threshold=20) is True
        
        state_charging = BatteryState(percent=15, is_charging=True, power_plugged=True)
        assert state_charging.is_low_battery(threshold=20) is False
    
    def test_is_high_battery(self):
        """Test high battery detection"""
        state = BatteryState(percent=85, is_charging=True, power_plugged=True)
        assert state.is_high_battery(threshold=80) is True


class TestHealthMetrics:
    """Tests for HealthMetrics entity"""
    
    def test_create_health_metrics(self):
        """Test basic creation"""
        metrics = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=45000,
            cycle_count=100,
            health_percent=90.0,
            wear_level=10.0
        )
        assert metrics.design_capacity == 50000
        assert metrics.health_percent == 90.0
    
    def test_condition_excellent(self):
        """Test excellent condition"""
        metrics = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=47500,
            cycle_count=50,
            health_percent=95.0,
            wear_level=5.0
        )
        assert metrics.condition == HealthCondition.EXCELLENT
    
    def test_condition_good(self):
        """Test good condition"""
        metrics = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=40000,
            cycle_count=150,
            health_percent=80.0,
            wear_level=20.0
        )
        assert metrics.condition == HealthCondition.GOOD
    
    def test_condition_poor(self):
        """Test poor condition"""
        metrics = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=20000,
            cycle_count=500,
            health_percent=40.0,
            wear_level=60.0
        )
        assert metrics.condition == HealthCondition.POOR
    
    def test_capacity_loss(self):
        """Test capacity loss calculation"""
        metrics = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=45000,
            cycle_count=100,
            health_percent=90.0,
            wear_level=10.0
        )
        assert metrics.capacity_loss == 5000
    
    def test_estimated_lifespan(self):
        """Test lifespan estimation"""
        metrics = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=45000,
            cycle_count=200,
            health_percent=90.0,
            wear_level=10.0
        )
        # With 200 cycles used out of 800, 600 remaining
        # At 300 cycles/year = 2 years
        lifespan = metrics.estimated_lifespan_years(avg_cycles_per_year=300)
        assert lifespan == 2.0


class TestOptimizationResult:
    """Tests for OptimizationResult entity"""
    
    def test_create_successful_result(self):
        """Test successful result"""
        result = OptimizationResult(
            success=True,
            actions_performed=["Reduced brightness", "Enabled battery saver"],
            energy_saved_estimate=10.5,
            duration_seconds=2.5
        )
        assert result.success is True
        assert len(result.actions_performed) == 2
    
    def test_create_failed_result(self):
        """Test failed result"""
        result = OptimizationResult(
            success=False,
            errors=["Permission denied", "Feature unavailable"]
        )
        assert result.success is False
        assert len(result.errors) == 2
    
    def test_summary_success(self):
        """Test summary for success"""
        result = OptimizationResult(
            success=True,
            actions_performed=["A", "B", "C"]
        )
        assert "3 actions" in result.summary
    
    def test_summary_failure(self):
        """Test summary for failure"""
        result = OptimizationResult(
            success=False,
            errors=["E1", "E2"]
        )
        assert "2 errors" in result.summary


class TestEnergyScore:
    """Tests for EnergyScore entity"""
    
    def test_grade_a(self):
        """Test grade A score"""
        score = EnergyScore(
            score=95,
            grade="A",
            recommendations=[]
        )
        assert score.grade == "A"
    
    def test_grade_calculation(self):
        """Test score calculation"""
        state = BatteryState(percent=80, is_charging=False, power_plugged=False)
        health = HealthMetrics(
            design_capacity=50000,
            full_charge_capacity=45000,
            cycle_count=100,
            health_percent=90.0,
            wear_level=10.0
        )
        
        score = EnergyScore.calculate(state, health)
        assert 0 <= score.score <= 100
        assert score.grade in ["A", "B", "C", "D", "F"]
