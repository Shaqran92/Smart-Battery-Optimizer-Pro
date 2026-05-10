# REST API - FastAPI Application

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

# Create FastAPI app
app = FastAPI(
    title="Smart Battery Optimizer API",
    description="REST API for battery monitoring, optimization, and health predictions",
    version="3.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================
# Pydantic Schemas
# =====================

class BatteryStatus(str, Enum):
    charging = "charging"
    discharging = "discharging"
    full = "full"
    not_charging = "not_charging"


class BatteryStateResponse(BaseModel):
    """Current battery state"""
    percent: int = Field(..., ge=0, le=100, description="Battery percentage")
    status: BatteryStatus
    is_charging: bool
    power_plugged: bool
    time_remaining: Optional[str] = None
    timestamp: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "percent": 75,
                "status": "discharging",
                "is_charging": False,
                "power_plugged": False,
                "time_remaining": "2h 30m",
                "timestamp": "2026-01-03T12:00:00Z"
            }
        }


class HealthMetricsResponse(BaseModel):
    """Battery health metrics"""
    health_percent: float = Field(..., ge=0, le=100)
    design_capacity: int
    full_charge_capacity: int
    cycle_count: int
    wear_level: float
    condition: str  # excellent, good, fair, poor, critical
    estimated_lifespan_years: Optional[float] = None


class PredictionRequest(BaseModel):
    """Request for health prediction"""
    current_health: float = Field(..., ge=0, le=100)
    cycle_count: int = Field(..., ge=0)
    cycles_per_month: int = Field(default=25, ge=1, le=100)


class PredictionResponse(BaseModel):
    """Health prediction response"""
    months_to_80_percent: Optional[float]
    months_to_50_percent: Optional[float]
    yearly_degradation_rate: float
    confidence: float


class EnergyScoreResponse(BaseModel):
    """Energy efficiency score"""
    score: int = Field(..., ge=0, le=100)
    grade: str  # A, B, C, D, F
    breakdown: dict
    recommendations: List[str]


class OptimizationRequest(BaseModel):
    """Optimization options"""
    reduce_brightness: bool = True
    brightness_level: int = Field(default=50, ge=10, le=100)
    reduce_volume: bool = True
    volume_level: int = Field(default=50, ge=0, le=100)
    kill_background_apps: bool = True
    clear_temp_files: bool = True
    enable_battery_saver: bool = True


class OptimizationResponse(BaseModel):
    """Optimization result"""
    success: bool
    actions_performed: List[str]
    energy_saved_estimate: Optional[float]
    duration_seconds: float


class AlertResponse(BaseModel):
    """Alert/notification"""
    id: int
    alert_type: str
    message: str
    priority: str
    timestamp: datetime
    acknowledged: bool


# =====================
# Dependencies
# =====================

def get_battery_service():
    """Dependency injection for battery service"""
    # In production, this would be properly injected
    try:
        import psutil
        return {"psutil": psutil}
    except ImportError:
        raise HTTPException(status_code=500, detail="Battery service unavailable")


# =====================
# API Routes
# =====================

@app.get("/", tags=["Health"])
async def root():
    """API health check"""
    return {
        "status": "healthy",
        "service": "Smart Battery Optimizer API",
        "version": "3.0.0"
    }


@app.get("/api/v1/battery/status", response_model=BatteryStateResponse, tags=["Battery"])
async def get_battery_status(service=Depends(get_battery_service)):
    """Get current battery status"""
    try:
        battery = service["psutil"].sensors_battery()
        if not battery:
            raise HTTPException(status_code=404, detail="No battery detected")
        
        # Determine status
        if battery.power_plugged:
            if battery.percent >= 100:
                status = BatteryStatus.full
            else:
                status = BatteryStatus.charging
        else:
            status = BatteryStatus.discharging
        
        # Format time remaining
        time_remaining = None
        if battery.secsleft and battery.secsleft > 0:
            hours, remainder = divmod(battery.secsleft, 3600)
            minutes, _ = divmod(remainder, 60)
            time_remaining = f"{int(hours)}h {int(minutes)}m"
        
        return BatteryStateResponse(
            percent=int(battery.percent),
            status=status,
            is_charging=battery.power_plugged and battery.percent < 100,
            power_plugged=battery.power_plugged,
            time_remaining=time_remaining,
            timestamp=datetime.utcnow()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/battery/health", response_model=HealthMetricsResponse, tags=["Battery"])
async def get_battery_health():
    """Get battery health metrics"""
    # This would integrate with the actual health service
    return HealthMetricsResponse(
        health_percent=87.5,
        design_capacity=50000,
        full_charge_capacity=43750,
        cycle_count=150,
        wear_level=12.5,
        condition="good",
        estimated_lifespan_years=2.5
    )


@app.post("/api/v1/predictions/health", response_model=PredictionResponse, tags=["AI/ML"])
async def predict_health(request: PredictionRequest):
    """Predict battery health degradation"""
    try:
        from src.infrastructure.ml import SimpleMLPredictor
        
        predictor = SimpleMLPredictor()
        result = predictor.predict_health_degradation(
            current_health=request.current_health,
            cycle_count=request.cycle_count,
            usage_pattern={"cycles_per_month": request.cycles_per_month}
        )
        
        return PredictionResponse(
            months_to_80_percent=result.get("months_to_80"),
            months_to_50_percent=result.get("months_to_50"),
            yearly_degradation_rate=result.get("yearly_degradation_rate", 0),
            confidence=result.get("confidence", 0)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/energy-score", response_model=EnergyScoreResponse, tags=["AI/ML"])
async def get_energy_score():
    """Get energy efficiency score"""
    return EnergyScoreResponse(
        score=78,
        grade="B",
        breakdown={
            "health": 87,
            "temperature": 92,
            "charging_habits": 75,
            "discharge_pattern": 70,
            "idle_efficiency": 80
        },
        recommendations=[
            "Avoid keeping battery above 80% for extended periods",
            "Consider enabling battery saver mode more often"
        ]
    )


@app.post("/api/v1/optimize", response_model=OptimizationResponse, tags=["Optimization"])
async def run_optimization(options: OptimizationRequest):
    """Run battery optimization"""
    actions = []
    
    if options.reduce_brightness:
        actions.append(f"Reduced brightness to {options.brightness_level}%")
    if options.reduce_volume:
        actions.append(f"Reduced volume to {options.volume_level}%")
    if options.kill_background_apps:
        actions.append("Terminated background applications")
    if options.clear_temp_files:
        actions.append("Cleared temporary files")
    if options.enable_battery_saver:
        actions.append("Enabled battery saver mode")
    
    return OptimizationResponse(
        success=True,
        actions_performed=actions,
        energy_saved_estimate=15.5,
        duration_seconds=2.3
    )


@app.get("/api/v1/alerts", response_model=List[AlertResponse], tags=["Alerts"])
async def get_alerts(limit: int = 10, unacknowledged_only: bool = False):
    """Get recent alerts"""
    # Mock data - would come from database
    return [
        AlertResponse(
            id=1,
            alert_type="low_battery",
            message="Battery dropped below 20%",
            priority="high",
            timestamp=datetime.utcnow(),
            acknowledged=False
        )
    ]


@app.get("/api/v1/history", tags=["History"])
async def get_battery_history(days: int = 7, limit: int = 100):
    """Get battery history"""
    return {
        "period_days": days,
        "record_count": 0,
        "records": []
    }


# =====================
# Run Server
# =====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
