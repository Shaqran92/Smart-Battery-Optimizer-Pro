# Architecture Documentation

## System Overview

The active Windows client starts at `main.py`. PyQt pages use both top-level desktop modules and the shared services in `src/`. `history_writer.py` queues desktop writes. `battery_health.py` saves each state and any related health measurement in one SQLite transaction. `src/session_report.py` and `src/insights.py` serve desktop and API projections. `operations.py` owns the local settings journal. See [v5 behavior](version-5.md).

The following design notes describe the earlier architecture and goals. Some interfaces and optional adapters remain outside the desktop execution path.

## Architecture Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                      PRESENTATION LAYER                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   PyQt6     │  │   Web UI    │  │   REST API  │             │
│  │   Desktop   │  │  (Future)   │  │   (FastAPI) │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                      APPLICATION LAYER                          │
│  BatteryMonitorService, OptimizationService, PredictionService  │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                       DOMAIN LAYER                              │
│  BatteryState, HealthMetrics, OptimizationResult, EnergyScore   │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                          │
│  SQLite Database, ML Predictor, System APIs, Cloud Sync         │
└─────────────────────────────────────────────────────────────────┘
```

## Key Components

### Domain Layer (`src/domain/`)
- **Entities**: Pure Python dataclasses representing business objects
- **Interfaces**: Abstract base classes defining contracts

### Application Layer (`src/application/`)
- **Services**: Business logic orchestration
- **Use Cases**: Single-purpose operations

### Infrastructure Layer (`src/infrastructure/`)
- **Database**: SQLite with repository pattern
- **ML**: Health prediction and anomaly detection
- **System**: Windows battery APIs, power management

### Presentation Layer (`src/presentation/`)
- **Desktop**: PyQt6 UI (existing)
- **API**: FastAPI REST endpoints

## Data Flow

1. **Battery Monitoring**:
   - `BatteryMonitorService` polls system every 10-30s
   - State changes saved to `SQLiteBatteryRepository`
   - UI updated via PyQt signals

2. **Health Prediction**:
   - `SimpleMLPredictor` analyzes historical data
   - Predictions cached for performance
   - Alerts generated for anomalies

3. **Optimization**:
   - User triggers via UI or API
   - `OptimizationService` coordinates actions
   - Results logged to database

## Security Considerations

- Admin privileges required for system modifications
- No sensitive data stored (battery data only)
- API supports authentication (enterprise feature)

## Performance

- Adaptive monitoring intervals (5-60s)
- SQLite with indexed queries
- Background threading for non-blocking UI
- ML inference caching
