# Smart Battery Optimizer Pro - Industry Edition

## Domain Layer - Battery State Entity

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum


class BatteryStatus(Enum):
    """Battery charging status"""
    CHARGING = "charging"
    DISCHARGING = "discharging"
    FULL = "full"
    NOT_CHARGING = "not_charging"
    UNKNOWN = "unknown"


class HealthCondition(Enum):
    """Battery health condition"""
    EXCELLENT = "excellent"  # > 90%
    GOOD = "good"           # 70-90%
    FAIR = "fair"           # 50-70%
    POOR = "poor"           # 30-50%
    CRITICAL = "critical"   # < 30%


@dataclass
class BatteryState:
    """
    Domain entity representing battery state at a point in time.
    Immutable value object following DDD principles.
    """
    percent: int
    is_charging: bool
    power_plugged: bool
    seconds_left: Optional[int] = None
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Extended metrics
    voltage: Optional[float] = None
    current: Optional[float] = None  # mA (positive = charging, negative = discharging)
    temperature: Optional[float] = None  # Celsius
    
    @property
    def status(self) -> BatteryStatus:
        """Get current battery status"""
        if self.is_charging:
            if self.percent >= 100:
                return BatteryStatus.FULL
            return BatteryStatus.CHARGING
        elif self.power_plugged:
            return BatteryStatus.NOT_CHARGING
        else:
            return BatteryStatus.DISCHARGING
    
    @property
    def time_remaining(self) -> Optional[str]:
        """Get formatted time remaining"""
        if self.seconds_left is None or self.seconds_left < 0:
            return None
        hours, remainder = divmod(self.seconds_left, 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{int(hours)}h {int(minutes)}m"
    
    @property
    def discharge_rate(self) -> Optional[float]:
        """Estimated discharge rate in %/hour"""
        if self.current and self.current < 0:
            # Simplified calculation
            return abs(self.current) / 100  # Approximate
        return None
    
    def is_low_battery(self, threshold: int = 20) -> bool:
        """Check if battery is low"""
        return self.percent <= threshold and not self.is_charging
    
    def is_high_battery(self, threshold: int = 80) -> bool:
        """Check if battery is high (for charging optimization)"""
        return self.percent >= threshold


@dataclass
class HealthMetrics:
    """
    Domain entity representing battery health metrics.
    """
    design_capacity: int  # mWh
    full_charge_capacity: int  # mWh
    cycle_count: int
    health_percent: float
    wear_level: float
    temperature: Optional[float] = None  # Celsius
    manufacture_date: Optional[datetime] = None
    first_use_date: Optional[datetime] = None
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def condition(self) -> HealthCondition:
        """Get health condition category"""
        if self.health_percent >= 90:
            return HealthCondition.EXCELLENT
        elif self.health_percent >= 70:
            return HealthCondition.GOOD
        elif self.health_percent >= 50:
            return HealthCondition.FAIR
        elif self.health_percent >= 30:
            return HealthCondition.POOR
        else:
            return HealthCondition.CRITICAL
    
    @property
    def capacity_loss(self) -> int:
        """Capacity lost in mWh"""
        return self.design_capacity - self.full_charge_capacity
    
    def estimated_lifespan_years(self, avg_cycles_per_year: int = 300) -> float:
        """Estimate remaining battery lifespan"""
        # Typical Li-ion battery: 500-1000 cycles
        max_cycles = 800  # Conservative estimate
        remaining_cycles = max(0, max_cycles - self.cycle_count)
        return remaining_cycles / avg_cycles_per_year


@dataclass
class OptimizationResult:
    """
    Domain entity representing optimization operation result.
    """
    success: bool
    actions_performed: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    energy_saved_estimate: Optional[float] = None  # Wh
    duration_seconds: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def summary(self) -> str:
        """Get result summary"""
        if self.success:
            return f"Completed {len(self.actions_performed)} actions"
        return f"Failed with {len(self.errors)} errors"


@dataclass
class EnergyScore:
    """
    Domain entity representing energy efficiency score.
    """
    score: int  # 0-100
    grade: str  # A, B, C, D, F
    factors: dict = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    
    @classmethod
    def calculate(cls, battery_state: BatteryState, health: HealthMetrics) -> "EnergyScore":
        """Calculate energy efficiency score"""
        score = 100
        factors = {}
        recommendations = []
        
        # Health factor (40%)
        health_score = min(health.health_percent, 100)
        factors["health"] = health_score
        score -= (100 - health_score) * 0.4
        
        if health.health_percent < 80:
            recommendations.append("Consider battery replacement soon")
        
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
        
        return cls(
            score=int(score),
            grade=grade,
            factors=factors,
            recommendations=recommendations
        )
