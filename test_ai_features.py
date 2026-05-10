"""Quick verification test for new AI features"""
from analytics_ml import MLAnalytics, get_ml_analytics

# Test 1: Analytics Engine
print("=== Test 1: Analytics Engine ===")
a = get_ml_analytics()
for i in range(15):
    a.add_sample({
        'battery_percent': 80 - i * 2,
        'cpu_percent': 30 + i,
        'discharge_rate': 8 + i * 0.5,
        'is_charging': False,
        'temperature': 32,
        'apps': []
    })
print(f"  History size: {len(a._history)}")
print(f"  EMA fast: {a._discharge_ema_fast:.2f}")
print(f"  EMA slow: {a._discharge_ema_slow:.2f}")

# Test 2: Usage Pattern Analysis
print("\n=== Test 2: Usage Pattern ===")
r = a.analyze_usage_pattern({
    'avg_discharge_rate': 10,
    'avg_charge_level': 60,
    'health_percent': 88
})
print(f"  Pattern: {r.prediction['usage_pattern']}")
print(f"  Efficiency: {r.prediction['efficiency_score']}")
print(f"  Trend: {r.prediction['usage_trend']}")
print(f"  Confidence: {r.confidence}")

# Test 3: Trend Prediction
print("\n=== Test 3: Trend Prediction ===")
t = a.predict_battery_trend(hours_ahead=1)
if t:
    print(f"  Direction: {t.direction}")
    print(f"  Forecast: {t.forecast_value}%")
    print(f"  Confidence: {t.confidence:.2f}")
else:
    print("  Not enough data (expected)")

# Test 4: Battery Life
print("\n=== Test 4: Battery Life ===")
life = a.predict_battery_life(65, 10)
print(f"  Hours remaining: {life['hours_remaining']}")
print(f"  Range: {life['range']}")

# Test 5: Anomaly Detection
print("\n=== Test 5: Anomaly Detection ===")
anomaly = a.detect_anomalies({
    'discharge_rate': 8,
    'temperature': 35,
    'battery_percent': 65,
    'cpu_percent': 30
})
print(f"  Is anomaly: {anomaly.is_anomaly}")
print(f"  Severity: {anomaly.severity}")

# Test 6: Heatmap
print("\n=== Test 6: Usage Heatmap ===")
hm = a.get_usage_heatmap()
print(f"  Hours with data: {sum(1 for h in hm.values() if h['sample_count'] > 0)}")

# Test 7: Wear Prediction
print("\n=== Test 7: Wear Prediction ===")
wear = a.predict_battery_wear(88, 200, 32)
print(f"  Months to 80%: {wear['months_to_80_percent']}")
print(f"  Years remaining: {wear['years_remaining']}")
print(f"  Temp factor: {wear['temperature_factor']}")

# Test 8: Energy Score
print("\n=== Test 8: Energy Score ===")
score = a.calculate_energy_score({
    'health_percent': 88,
    'discharge_rate': 10,
    'current_percent': 65,
    'temperature': 32,
    'cycle_count': 200
})
print(f"  Score: {score['total_score']}")
print(f"  Grade: {score['grade']}")
print(f"  Components: {list(score['components'].keys())}")

# Test 9: Smart Tip
print("\n=== Test 9: Smart Tip ===")
tip = a.get_smart_tip()
print(f"  {tip}")

# Test 10: Prediction Accuracy
print("\n=== Test 10: Accuracy ===")
acc = a.get_prediction_accuracy()
print(f"  Total predictions: {acc['total_predictions']}")
print(f"  Rating: {acc['rating']}")

print("\n✅ All tests passed!")
