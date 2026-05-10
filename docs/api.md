# API Documentation

## Overview

Smart Battery Optimizer Pro provides a REST API for integration with external systems.

**Base URL**: `http://localhost:8000`

**Documentation**:
- Swagger UI: `/docs`
- ReDoc: `/redoc`

---

## Endpoints

### Health Check

```
GET /
```

**Response**:
```json
{
  "status": "healthy",
  "service": "Smart Battery Optimizer API",
  "version": "3.0.0"
}
```

---

### Battery Status

```
GET /api/v1/battery/status
```

**Response**:
```json
{
  "percent": 75,
  "status": "discharging",
  "is_charging": false,
  "power_plugged": false,
  "time_remaining": "2h 30m",
  "timestamp": "2026-01-03T12:00:00Z"
}
```

---

### Battery Health

```
GET /api/v1/battery/health
```

**Response**:
```json
{
  "health_percent": 87.5,
  "design_capacity": 50000,
  "full_charge_capacity": 43750,
  "cycle_count": 150,
  "wear_level": 12.5,
  "condition": "good",
  "estimated_lifespan_years": 2.5
}
```

---

### Health Prediction

```
POST /api/v1/predictions/health
```

**Request**:
```json
{
  "current_health": 85.0,
  "cycle_count": 200,
  "cycles_per_month": 25
}
```

**Response**:
```json
{
  "months_to_80_percent": 4.0,
  "months_to_50_percent": 28.0,
  "yearly_degradation_rate": 15.0,
  "confidence": 0.8
}
```

---

### Energy Score

```
GET /api/v1/energy-score
```

**Response**:
```json
{
  "score": 78,
  "grade": "B",
  "breakdown": {
    "health": 87,
    "temperature": 92,
    "charging_habits": 75,
    "discharge_pattern": 70,
    "idle_efficiency": 80
  },
  "recommendations": [
    "Avoid keeping battery above 80% for extended periods"
  ]
}
```

---

### Run Optimization

```
POST /api/v1/optimize
```

**Request**:
```json
{
  "reduce_brightness": true,
  "brightness_level": 50,
  "reduce_volume": true,
  "volume_level": 50,
  "kill_background_apps": true,
  "clear_temp_files": true,
  "enable_battery_saver": true
}
```

**Response**:
```json
{
  "success": true,
  "actions_performed": [
    "Reduced brightness to 50%",
    "Enabled battery saver mode"
  ],
  "energy_saved_estimate": 15.5,
  "duration_seconds": 2.3
}
```

---

### Alerts

```
GET /api/v1/alerts?limit=10&unacknowledged_only=false
```

**Response**:
```json
[
  {
    "id": 1,
    "alert_type": "low_battery",
    "message": "Battery dropped below 20%",
    "priority": "high",
    "timestamp": "2026-01-03T12:00:00Z",
    "acknowledged": false
  }
]
```

---

## Running the API

```bash
# Install dependencies
pip install fastapi uvicorn

# Run server
uvicorn src.presentation.api.main:app --reload --port 8000
```

## Docker

```bash
# Build
docker build -t battery-optimizer-api -f docker/Dockerfile .

# Run
docker run -p 8000:8000 battery-optimizer-api
```
