# REST API - FastAPI Application

from fastapi import FastAPI, HTTPException, Depends
from fastapi import Query
from pathlib import Path
from src.version import VERSION
import os
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime, timezone
from enum import Enum

# Create FastAPI app
app = FastAPI(
    title="Smart Battery Optimizer API",
    description="REST API for battery monitoring, optimization, and health predictions",
    version=VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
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

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "percent": 75,
                "status": "discharging",
                "is_charging": False,
                "power_plugged": False,
                "time_remaining": "2h 30m",
                "timestamp": "2026-01-03T12:00:00Z",
            }
        }
    )


class HealthMetricsResponse(BaseModel):
    """Battery health metrics"""

    health_percent: float = Field(..., ge=0, le=100)
    design_capacity: int
    full_charge_capacity: int
    cycle_count: Optional[int]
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
        "version": VERSION,
    }


@app.get(
    "/api/v1/battery/status", response_model=BatteryStateResponse, tags=["Battery"]
)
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
            timestamp=datetime.now(timezone.utc),
        )
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=503, detail="Service unavailable") from error


@app.get(
    "/api/v1/battery/health", response_model=HealthMetricsResponse, tags=["Battery"]
)
def get_battery_health():
    from src.infrastructure.database import SQLiteHealthRepository

    metrics = SQLiteHealthRepository(history_store()).get_latest_metrics()
    if metrics is None:
        raise HTTPException(503, "Battery health provider unavailable")
    return HealthMetricsResponse(**vars(metrics), condition=metrics.condition.value)


@app.post(
    "/api/v1/predictions/health", response_model=PredictionResponse, tags=["AI/ML"]
)
async def predict_health(request: PredictionRequest):
    """Predict battery health degradation"""
    try:
        from src.infrastructure.ml import SimpleMLPredictor

        predictor = SimpleMLPredictor()
        result = predictor.predict_health_degradation(
            current_health=request.current_health,
            cycle_count=request.cycle_count,
            usage_pattern={"cycles_per_month": request.cycles_per_month},
        )

        return PredictionResponse(
            months_to_80_percent=result.get("months_to_80"),
            months_to_50_percent=result.get("months_to_50"),
            yearly_degradation_rate=result.get("yearly_degradation_rate", 0),
            confidence=result.get("confidence", 0),
        )
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=503, detail="Service unavailable") from error


@app.get("/api/v1/energy-score", response_model=EnergyScoreResponse, tags=["AI/ML"])
async def get_energy_score():
    """Get energy efficiency score"""
    raise HTTPException(503, "Insufficient measured history")


@app.post(
    "/api/v1/optimize", response_model=OptimizationResponse, tags=["Optimization"]
)
async def run_optimization(options: OptimizationRequest):
    """Run battery optimization"""
    raise HTTPException(
        501, "System changes are only available in the desktop application"
    )


@app.get("/api/v1/alerts", response_model=List[AlertResponse], tags=["Alerts"])
def get_alerts(limit: int = Query(10, ge=1, le=500), unacknowledged_only: bool = False):
    rows = history_store().fetch_all(
        "SELECT * FROM alerts WHERE (? = 0 OR acknowledged = 0) ORDER BY timestamp DESC, id DESC LIMIT ?",
        (unacknowledged_only, limit),
    )
    return [dict(row) for row in rows]


def history_store():
    from src.infrastructure.database import DatabaseManager

    directory = Path(os.getenv("BATTERY_DATA_DIR", Path.home() / ".battery_optimizer"))
    path = directory / "battery_data.db"
    if not path.is_file():
        raise HTTPException(503, "History unavailable")
    try:
        return DatabaseManager(path)
    except Exception as error:
        raise HTTPException(503, "History unavailable") from error


@app.get("/api/v1/insights", tags=["History"])
def get_insights():
    from src.insights import summarize

    return summarize(history_store())


@app.get("/api/v1/history", tags=["History"])
def get_battery_history(
    days: int = Query(7, ge=1, le=365), limit: int = Query(100, ge=1, le=1000)
):
    from datetime import timedelta
    from src.infrastructure.database import SQLiteBatteryRepository

    store = history_store()
    now = datetime.now()
    try:
        records = SQLiteBatteryRepository(store).get_states_in_range(
            now - timedelta(days=days), now, limit
        )
    except Exception as error:
        raise HTTPException(503, "History unavailable") from error
    return {"period_days": days, "record_count": len(records), "records": records}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
