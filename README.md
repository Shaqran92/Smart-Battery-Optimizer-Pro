<p align="center">
  <img src="app_icon.png" alt="Smart Battery Optimizer Pro" width="120" height="120" />
</p>

<h1 align="center">Smart Battery Optimizer Pro</h1>

<p align="center">
  <strong>AI-Powered Battery Management & Optimization System for Windows</strong>
</p>

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-installation">Installation</a> •
  <a href="#-screenshots">Screenshots</a> •
  <a href="#-ai--machine-learning">AI/ML</a> •
  <a href="#%EF%B8%8F-configuration">Configuration</a> •
  <a href="#-contributing">Contributing</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-4.0.0-blue?style=flat-square" alt="Version" />
  <img src="https://img.shields.io/badge/python-3.9%20|%203.10%20|%203.11%20|%203.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PyQt6-6.6+-41CD52?style=flat-square&logo=qt&logoColor=white" alt="PyQt6" />
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License" />
  <img src="https://img.shields.io/badge/platform-Windows%207%20|%208%20|%2010%20|%2011-0078D6?style=flat-square&logo=windows&logoColor=white" alt="Platform" />
  <img src="https://img.shields.io/badge/status-Production%20Ready-brightgreen?style=flat-square" alt="Status" />
</p>

---

## 📋 Overview

**Smart Battery Optimizer Pro** is a production-grade desktop application that monitors, analyzes, and optimizes laptop battery performance in real time. Built with **Clean Architecture (DDD)** principles, it combines a rich PyQt6 interface with custom machine learning models to deliver intelligent battery management — from real-time monitoring and anomaly detection to physics-based wear prediction and automated power optimization.

### Why This Project?

Most battery utilities show a percentage and call it a day. Smart Battery Optimizer Pro goes further:

- **Predicts** when your battery will reach end-of-life using the Arrhenius degradation model
- **Detects** anomalies (phantom drain, temperature spikes, discharge spikes) with Z-score analysis
- **Learns** your usage patterns hour-by-hour to deliver personalized recommendations
- **Optimizes** system settings automatically — brightness, power plans, processes, memory, and temp files
- **Runs light** — engineered to operate on machines with as little as 512 MB RAM

---

## ✨ Features

### 🔋 Real-Time Battery Monitoring
- Live battery percentage, charging status, and time-remaining estimation
- Discharge rate tracking with EMA (Exponential Moving Average) smoothing
- Voltage, current, and temperature telemetry (where hardware supports it)
- System tray integration with real-time status display

### 🤖 AI & Machine Learning Engine
- **Health Degradation Prediction** — Physics-based Arrhenius model with depth-of-discharge stress multipliers
- **Anomaly Detection** — Z-score analysis (configurable warning/critical thresholds) across discharge rate, temperature, rapid drain, and CPU-discharge correlation
- **Battery Life Forecasting** — Weighted linear regression with recency bias and confidence intervals
- **Energy Efficiency Scoring** — Multi-factor A–F grading system (health, discharge, charge level, temperature, cycles)
- **Usage Pattern Learning** — 24-hour heatmap of battery usage intensity with hourly granularity
- **Prediction Accuracy Tracking** — Self-evaluating model that tracks its own forecast accuracy over time

### ⚡ Power Optimization
- **One-Click Optimization** — Terminate background/zombie processes, clear temp files, optimize memory, adjust brightness and volume, enable battery saver
- **Smart Power Profiles** — 4 built-in profiles (Ultra Power Saver, Balanced, Gaming, Office) + custom profiles with persistence
- **Windows Power Plan Control** — Direct integration with `powercfg` for system-level power management
- **Startup Manager** — View and control Windows startup items from within the app
- **Process Manager** — Identify and terminate power-hungry background processes

### 📊 Analytics & Reporting
- **Interactive Charts** — Real-time battery level, discharge rate, and CPU correlation graphs via PyQt6 Charts
- **Usage Heatmap** — Visual hour-by-hour breakdown of battery consumption patterns
- **Battery Timeline** — Historical view of battery events, charge cycles, and health milestones
- **Report Generation** — Export detailed battery reports in JSON and CSV formats
- **System Health Dashboard** — CPU, memory, disk, and temperature monitoring with overall health scoring

### 🎨 Premium User Interface
- **16 navigation pages** organized across 5 sections (Monitor, Optimize, Analyze, Manage, More)
- **Intel-inspired dark theme** with glassmorphism effects, gradient accents, and smooth animations
- **Animated splash screen** with particle effects, pulsing icons, and gradient progress bar
- **System tray** with quick-access context menu
- **Keyboard shortcuts** for all major actions (Alt+B, Alt+O, Alt+A, Alt+S, etc.)
- **Notification center** with battery alerts and optimization reminders
- **Achievements system** for gamified battery-saving milestones

### 🛡️ Enterprise & Production Features
- **SQLite persistence** with repository pattern for efficient historical data storage
- **Structured logging** with configurable levels and file rotation
- **Auto-update system** with version checking and download management
- **Crash handler** with file-based crash logs for post-mortem debugging
- **Thread-safe architecture** with PyQt signals/slots for non-blocking UI
- **Adaptive monitoring intervals** (5–60 seconds) that adjust based on system load
- **Docker support** with Dockerfile and docker-compose for containerized deployment
- **Inno Setup installer** for professional Windows distribution

---

## 🏗️ Architecture

The project follows **Clean Architecture** with **Domain-Driven Design (DDD)** principles, ensuring separation of concerns and testability at every layer.

```
┌─────────────────────────────────────────────────────────────────┐
│                      PRESENTATION LAYER                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   PyQt6     │  │   Web UI    │  │   REST API  │             │
│  │   Desktop   │  │  (Planned)  │  │  (Planned)  │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                      APPLICATION LAYER                          │
│  BatteryMonitorService · OptimizationService · PredictionService│
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                       DOMAIN LAYER                              │
│  BatteryState · HealthMetrics · OptimizationResult · EnergyScore│
│  BatteryStatus (Enum) · HealthCondition (Enum)                  │
│  Repository Interfaces · ML Predictor Interface                 │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                          │
│  SQLite Database · ML Predictor · System APIs · Caching Engine  │
└─────────────────────────────────────────────────────────────────┘
```

### Project Structure

```
Smart Battery Optimizer/
│
├── main.py                      # Application entry point, splash screen, bootstrapping
├── optimizer.py                 # Core optimization engine (processes, memory, brightness, power plans)
├── battery_health.py            # Battery health monitoring and cycle tracking
├── analytics_ml.py              # Custom ML engine (EMA, Z-score, regression, Arrhenius model)
├── config.py                    # Configuration management with JSON persistence
├── profiles.py                  # Power profile management (Ultra Saver, Balanced, Gaming, Office)
├── notifications.py             # Desktop notification system via system tray
├── scheduler.py                 # Task scheduling with APScheduler
├── system_health.py             # System health dashboard (CPU, memory, disk, temperature)
├── performance_optimizer.py     # Memory manager, adaptive intervals, CPU monitoring
├── advanced_caching.py          # Multi-level LRU cache with TTL and thread-safe singleton
├── keyboard_shortcuts.py        # Global keyboard shortcut manager
├── system_tray.py               # System tray integration
├── auto_update.py               # Version checking and update management
├── admin_utils.py               # Administrator privilege handling
├── logger_config.py             # Structured logging configuration
├── process_manager.py           # Process enumeration and management
├── power_tracking.py            # Power consumption tracking
├── report_generator.py          # Battery report generation (JSON/CSV)
├── platform_adapter.py          # Windows API abstraction layer
├── pattern_learning.py          # Usage pattern learning engine
├── location_time_service.py     # Location and time-aware features
│
├── src/                         # Clean Architecture layers
│   ├── domain/
│   │   ├── entities/
│   │   │   └── battery_entities.py   # BatteryState, HealthMetrics, OptimizationResult, EnergyScore
│   │   └── interfaces.py             # Repository & ML predictor interfaces (ports)
│   ├── application/
│   │   └── services/                 # Business logic orchestration
│   └── infrastructure/
│       ├── database/
│       │   ├── db_manager.py         # SQLite connection management
│       │   └── repositories.py       # Concrete repository implementations
│       └── ml/
│           └── health_predictor.py   # ML predictor & energy score calculator
│
├── ui/                          # PyQt6 presentation layer (26 modules)
│   ├── main_window.py           # Main window with sidebar navigation
│   ├── dashboard_widget.py      # Home dashboard with live stats
│   ├── ai_insights_widget.py    # AI/ML predictions display
│   ├── optimization_widget.py   # Optimization controls
│   ├── battery_health_widget.py # Health analysis view
│   ├── charts_widget.py         # Interactive chart components
│   ├── analytics_charts_widget.py # Analytics visualization
│   ├── power_monitor_widget.py  # Per-app power monitoring
│   ├── temperature_widget.py    # Temperature monitoring
│   ├── profiles_widget.py       # Profile management UI
│   ├── settings_dialog.py       # Application settings
│   ├── system_monitor.py        # System resource monitor
│   ├── diagnostics_widget.py    # Battery diagnostics
│   ├── calibration_wizard.py    # Battery calibration wizard
│   ├── achievements_widget.py   # Gamified achievements
│   ├── reports_widget.py        # Report viewer
│   ├── scheduler_widget.py      # Task scheduler UI
│   ├── notification_center_widget.py # Notification center
│   ├── battery_timeline_widget.py    # Battery event timeline
│   ├── startup_manager_widget.py     # Windows startup manager
│   ├── power_plans_widget.py         # Windows power plan control
│   ├── system_properties_dialog.py   # System information dialog
│   ├── custom_widgets.py        # Reusable animated widgets
│   ├── animations.py            # UI animation utilities
│   └── theme.py                 # Theme definitions
│
├── themes/
│   └── theme_manager.py         # Theme engine (light, dark, intel_dark)
│
├── tests/                       # Test suite
│   ├── unit/                    # Unit tests (entities, config, ML, health, analytics)
│   ├── integration/             # Integration tests
│   └── test_optimization.py     # Optimization engine tests
│
├── docs/                        # Documentation
│   ├── architecture.md          # Architecture documentation
│   ├── api.md                   # API reference
│   └── deployment.md            # Deployment guide
│
├── docker/                      # Containerization
│   ├── Dockerfile               # Docker image definition
│   └── docker-compose.yml       # Multi-container orchestration
│
├── requirements.txt             # Python dependencies
├── setup.iss                    # Inno Setup installer script
├── SmartBatteryOptimizer.spec   # PyInstaller build specification
├── version.json                 # Version metadata and changelog
└── CHANGELOG.md                 # Detailed version history
```

---

## 🚀 Installation

### Prerequisites

| Requirement | Version |
|-------------|---------|
| **OS** | Windows 7 SP1 / 8 / 8.1 / 10 / 11 |
| **Python** | 3.9, 3.10, 3.11, or 3.12+ |
| **RAM** | 512 MB minimum, 2 GB+ recommended |
| **Disk** | 100 MB free space |
| **CPU** | Intel/AMD 1.8+ GHz |

### From Source

```bash
# Clone the repository
git clone https://github.com/your-repo/smart-battery-optimizer.git
cd smart-battery-optimizer

# Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate      # Windows

# Install dependencies
pip install -r requirements.txt

# Launch the application
python main.py
```

### Build Standalone Executable

```bash
# Using the included PyInstaller spec
pyinstaller SmartBatteryOptimizer.spec

# Or build manually
pyinstaller --onefile --windowed --icon=app_icon.ico --name="SmartBatteryOptimizer" main.py
```

The compiled executable will be in the `dist/` directory.

### Build Windows Installer

Requires [Inno Setup](https://jrsoftware.org/isinfo.php):

```bash
# 1. Build the executable first
pyinstaller SmartBatteryOptimizer.spec

# 2. Compile the installer
iscc setup.iss
```

The installer will be output to `installer_output/SmartBatteryOptimizer_Setup_v4.0.0.exe`.

---

## 📖 Usage

### Quick Start

```python
from src.infrastructure import DatabaseManager, SQLiteBatteryRepository
from src.application import BatteryMonitorService

# Initialize database and repository
db = DatabaseManager()
repository = SQLiteBatteryRepository(db)
monitor = BatteryMonitorService(repository)

# Start monitoring
monitor.start()

# Subscribe to battery state changes
def on_battery_change(state):
    print(f"Battery: {state.percent}% | Status: {state.status.value}")

monitor.subscribe(on_battery_change)
```

### ML Predictions

```python
from src.infrastructure import SimpleMLPredictor

predictor = SimpleMLPredictor()

# Predict battery health degradation
result = predictor.predict_health_degradation(
    current_health=85.0,
    cycle_count=200,
    usage_pattern={"cycles_per_month": 25}
)
print(f"Months to 80% health: {result['months_to_80']}")
print(f"Confidence: {result['confidence']:.0%}")
```

### Advanced Analytics

```python
from analytics_ml import MLAnalytics

ml = MLAnalytics()

# Add real-time data samples
ml.add_sample({
    "battery_percent": 72,
    "cpu_percent": 35,
    "discharge_rate": 12.5,
    "is_charging": False,
    "temperature": 38.2
})

# Predict battery trend (1 hour ahead)
trend = ml.predict_battery_trend(hours_ahead=1)
print(f"Direction: {trend.direction}")
print(f"Forecast: {trend.forecast_value}%")
print(f"Confidence: {trend.confidence:.0%}")

# Detect anomalies
report = ml.detect_anomalies({
    "discharge_rate": 28.5,
    "temperature": 46.0,
    "battery_percent": 55,
    "cpu_percent": 15
})
print(f"Anomaly detected: {report.is_anomaly}")
print(f"Severity: {report.severity}")

# Physics-based wear prediction
wear = ml.predict_battery_wear(
    health_percent=88.0,
    cycle_count=180,
    avg_temperature=32.0
)
print(f"Months to 80%: {wear['months_to_80_percent']}")
print(f"Projected health (6 months): {wear['projected_health_6mo']}%")
```

---

## 🤖 AI & Machine Learning

All ML models are implemented from scratch using pure Python and NumPy — **no scikit-learn, no TensorFlow, no heavy frameworks**. This keeps the application lightweight while delivering production-quality predictions.

### Models & Algorithms

| Model | Algorithm | Purpose |
|-------|-----------|---------|
| **Discharge Smoothing** | Dual EMA (α=0.3 fast, α=0.05 slow) | Noise-resistant discharge rate estimation |
| **Trend Prediction** | Weighted Linear Regression | Battery level forecasting with recency bias |
| **Anomaly Detection** | Z-Score Analysis | Discharge spikes, temperature anomalies, phantom drain |
| **Wear Prediction** | Arrhenius Degradation Model | Physics-based battery lifespan estimation |
| **Energy Scoring** | Multi-Factor Weighted Score | A–F efficiency grading across 5 dimensions |
| **Pattern Learning** | Hourly Usage Aggregation | 24-hour consumption heatmap |
| **Accuracy Tracking** | Prediction vs. Actual Comparison | Self-evaluating forecast quality |

### Key Constants

```
EMA Fast Alpha:     0.3          (responsive to recent changes)
EMA Slow Alpha:     0.05         (stable long-term trend)
Z-Score Warning:    2.0σ         (elevated anomaly threshold)
Z-Score Critical:   3.0σ         (critical anomaly threshold)
Arrhenius Ea:       0.3 eV       (Li-ion activation energy)
Reference Temp:     298.15 K     (25°C baseline)
```

---

## ⌨️ Keyboard Shortcuts

| Action | Shortcut |
|--------|----------|
| Show Application | `Alt + B` |
| Minimize to Tray | `Alt + M` |
| View Analytics | `Alt + A` |
| Open Settings | `Alt + S` |
| Optimize Now | `Alt + O` |
| Ultra Power Saver Profile | `Alt + 1` |
| Balanced Profile | `Alt + 2` |
| Gaming Profile | `Alt + 3` |
| Office Profile | `Alt + 4` |
| Open Settings | `Ctrl + ,` |
| System Monitor | `Ctrl + M` |
| Quick Optimize | `Ctrl + O` |
| System Information | `Ctrl + I` |
| Exit | `Ctrl + Q` |

---

## ⚙️ Configuration

Configuration is persisted to `~/.battery_optimizer/config.json` and auto-generated on first launch.

```json
{
  "battery": {
    "low_threshold": 20,
    "high_threshold": 80,
    "monitor_interval": 10000
  },
  "ui": {
    "theme": "intel_dark",
    "show_notifications": true,
    "start_minimized": false
  },
  "performance": {
    "memory_threshold_warning": 75,
    "memory_threshold_critical": 90,
    "cache_ttl": 5,
    "adaptive_intervals": true,
    "enable_performance_monitor": true
  },
  "optimization": {
    "target_apps": ["whatsapp.exe", "spotify.exe", "discord.exe"]
  },
  "processes": {
    "excluded": [],
    "protected": ["explorer.exe", "svchost.exe", "csrss.exe"]
  }
}
```

### Machine-Specific Presets

The setup wizard auto-detects system specs and applies an optimized configuration:

| Preset | RAM | Monitor Interval | Cache TTL | Animations |
|--------|-----|------------------|-----------|------------|
| Ultra Low Spec | ≤ 512 MB | 60s | 10s | Disabled |
| Low Spec | ≤ 1 GB | 30s | 8s | Minimal |
| Balanced | 2–4 GB | 10s | 5s | Standard |
| High End | 4 GB+ | 5s | 3s | Full |

---

## 📈 Performance

Smart Battery Optimizer v4.0 was specifically engineered for efficiency. Compared to v3.0:

### Resource Usage

| Metric | v3.0 | v4.0 | Improvement |
|--------|------|------|-------------|
| **Memory (idle)** | 200–300 MB | 80–120 MB | **60% ↓** |
| **Memory (monitoring)** | 250–350 MB | 150–200 MB | **40% ↓** |
| **CPU (idle)** | 2–3% | < 1% | **65% ↓** |
| **CPU (monitoring)** | 5–8% | 2–5% | **40% ↓** |
| **System calls** | Baseline | 10–15% of baseline | **85–90% ↓** |
| **Cold start** | 5–7s | 3–5s | **30% ↓** |
| **UI response** | 200ms | 50ms | **75% ↓** |

### How We Achieved It

- **Removed heavy dependencies** — pandas, scikit-learn, matplotlib, GPUtil replaced with manual implementations
- **Multi-level LRU caching** — TTL-based cache with thread-safe singleton factory (90% fewer system calls)
- **Adaptive monitoring intervals** — 5–60 seconds based on real-time system load
- **Lazy widget loading** — Only active UI pages receive timer updates
- **Smart resource cleanup** — Automatic memory optimization at 75%+ threshold
- **Compressed history** — Battery history capped at 500 records with automatic eviction

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run unit tests only
pytest tests/unit/ -v

# Run with coverage report
pytest tests/ --cov=src --cov-report=html

# Run specific test files
pytest tests/unit/test_analytics_ml.py -v
pytest tests/unit/test_entities.py -v
pytest tests/unit/test_ml_predictor.py -v
```

### Test Coverage

| Module | Tests |
|--------|-------|
| Domain Entities | `test_entities.py` — BatteryState, HealthMetrics, EnergyScore |
| ML Predictor | `test_ml_predictor.py` — Health prediction, anomaly detection |
| Analytics Engine | `test_analytics_ml.py` — EMA, Z-score, trend prediction, wear model |
| Battery Health | `test_battery_health.py` — Health monitoring, cycle tracking |
| Configuration | `test_config.py` — Config loading, saving, defaults |
| Optimization | `test_optimization.py` — Full optimization pipeline |

---

## 🔧 Development

### Code Quality

| Tool | Purpose | Command |
|------|---------|---------|
| **Black** | Code formatting | `black src/ ui/ *.py` |
| **Ruff** | Linting | `ruff check src/ ui/ *.py` |
| **mypy** | Type checking | `mypy src/` |
| **pytest** | Testing | `pytest tests/ -v` |

### Adding a New UI Page

1. Create a widget in `ui/your_widget.py` extending `QWidget`
2. Add the widget to `stacked_widget` in `ui/main_window.py`
3. Add a navigation entry in the `sections` list of `ModernSidebar`
4. Wire up `_pause_widget_updates()` and `_resume_active_widget()` for resource management

### Adding a New ML Model

1. Define the interface in `src/domain/interfaces.py`
2. Implement the model in `analytics_ml.py` or `src/infrastructure/ml/`
3. Add prediction tracking to `_prediction_history` for accuracy monitoring
4. Write unit tests in `tests/unit/`

---

## 🐳 Docker

```bash
# Build and run
cd docker
docker-compose up --build

# Or build manually
docker build -t battery-optimizer -f docker/Dockerfile .
```

---

## 🗺️ Roadmap

| Version | Timeline | Features |
|---------|----------|----------|
| **v4.1** | Q1 2024 | ONNX ML model integration, temperature monitoring, advanced anomaly detection |
| **v4.2** | Q2 2024 | REST API (FastAPI), web dashboard, multi-device sync, cloud analytics |
| **v5.0** | Q4 2024 | Mobile companion app, advanced ML models, enterprise logging, LDAP integration |

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### Guidelines

- Follow the existing code style (Black formatting, type hints)
- Add tests for new features
- Update documentation for user-facing changes
- Keep PR scope focused — one feature per PR

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgements

- **[psutil](https://github.com/giampaolo/psutil)** — Cross-platform system monitoring
- **[PyQt6](https://www.riverbankcomputing.com/software/pyqt/)** — Desktop UI framework
- **[NumPy](https://numpy.org/)** — Numerical computing
- **[APScheduler](https://apscheduler.readthedocs.io/)** — Task scheduling
- **[PyInstaller](https://pyinstaller.org/)** — Executable packaging
- **[Inno Setup](https://jrsoftware.org/isinfo.php)** — Windows installer creation

---

<p align="center">
  <strong>Made with ❤️ for better battery life</strong>
  <br />
  <sub>© 2026 Smart Battery Optimizer Pro</sub>
</p>
