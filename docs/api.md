# Local API · v5.0.0

Install `requirements-api.txt` and run from the repository root.

```powershell
python -m uvicorn src.presentation.api.main:app --host 127.0.0.1 --port 8000
```

Use [interactive API documentation](http://127.0.0.1:8000/docs) or [OpenAPI](http://127.0.0.1:8000/openapi.json). Keep this unauthenticated service on loopback. Set `BATTERY_DATA_DIR` to the directory containing a compatible battery_data.db. The database manager may apply schema migrations. Use a writable copy for evaluation. The Docker volume starts separately from the desktop and cannot be assumed to expose the laptop sensors.

| Request | Behavior |
| --- | --- |
| GET / | Process liveness and application version |
| GET /ready | Latest sample timestamp. Returns 503 when history is unavailable or empty. Check the timestamp for freshness. |
| GET /api/v1/battery/status | Host battery. Returns 404 if absent. AC suppresses remaining runtime. Charging below 100% on AC is inferred. |
| GET /api/v1/battery/health | Latest saved firmware metrics or 503 |
| GET /api/v1/history?days=7&limit=100 | Recent battery states. Days 1–365 and limit 1–1000. |
| GET /api/v1/alerts?limit=10&unacknowledged_only=false | Saved alerts with limit 1–500 |
| GET /api/v1/insights | Rolling historical discharge estimates and absolute errors |
| GET /api/v1/sessions?days=30 | Session rates, plan statistics, health records and storage counts. Days 1–365. |
| GET /api/v1/energy-score | Heuristic score from health and recent charge measurements. Requires health and at least four measurements. Otherwise 503. |
| POST /api/v1/predictions/health | Send `{"current_health":92,"cycle_count":240,"cycles_per_month":25}`. Wear estimates use assumptions. The confidence field is null in v5. |
| POST /api/v1/optimize | Reserved endpoint. Always returns 501. Review Windows changes in the desktop app. |

A missing history database returns 503 on history-dependent routes. Out-of-range request fields return 422. The presence of readings does not establish that a device is currently connected.
