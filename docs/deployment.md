# Deployment Guide

## Desktop Application

### Build Executable

```bash
# Install PyInstaller
pip install pyinstaller

# Build using spec file
pyinstaller SmartBatteryOptimizer.spec

# Or build directly
pyinstaller --onefile --windowed --name "SmartBatteryOptimizer" main.py
```

**Output**: `dist/SmartBatteryOptimizer.exe`

### Distribution

1. **Single Executable**: Share the `.exe` file directly
2. **Installer**: Use [NSIS](https://nsis.sourceforge.io/) or [Inno Setup](https://jrsoftware.org/isinfo.php)
3. **Portable**: Include Python runtime for USB deployment

---

## Docker Deployment

### Build Image

```bash
cd docker
docker build -t battery-optimizer-api -f Dockerfile ..
```

### Run Container

```bash
docker run -d \
  --name battery-optimizer \
  -p 8000:8000 \
  -v battery_data:/app/data \
  battery-optimizer-api
```

### Docker Compose

```bash
cd docker
docker-compose up -d
```

---

## Cloud Deployment

### AWS EC2

1. Launch EC2 instance (t3.micro minimum)
2. Install Docker
3. Deploy container

```bash
# On EC2 instance
docker pull your-registry/battery-optimizer-api:latest
docker run -d -p 80:8000 your-registry/battery-optimizer-api:latest
```

### Azure Container Instances

```bash
az container create \
  --resource-group myResourceGroup \
  --name battery-optimizer \
  --image your-registry/battery-optimizer-api:latest \
  --ports 8000 \
  --dns-name-label battery-optimizer
```

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ENVIRONMENT` | `production` | Environment name |
| `LOG_LEVEL` | `INFO` | Logging level |
| `DATABASE_PATH` | `~/.battery_optimizer/battery_data.db` | SQLite path |
| `PORT` | `8000` | API port |

### Config File

Location: `~/.battery_optimizer/config.json`

```json
{
  "battery": {
    "low_threshold": 20,
    "high_threshold": 80
  },
  "ui": {
    "theme": "light",
    "show_notifications": true
  }
}
```

---

## Health Checks

### API Health

```bash
curl http://localhost:8000/
```

### Container Health

```bash
docker inspect --format='{{.State.Health.Status}}' battery-optimizer
```

---

## Monitoring

### Logs

```bash
# Docker logs
docker logs -f battery-optimizer

# Application logs
tail -f ~/.battery_optimizer/logs/battery_optimizer_*.log
```

### Metrics

Prometheus metrics available at `/metrics` (enterprise feature)

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "No battery detected" | Run on device with battery |
| "Permission denied" | Run as administrator |
| "Port in use" | Change PORT environment variable |
| "Database locked" | Check for other running instances |
