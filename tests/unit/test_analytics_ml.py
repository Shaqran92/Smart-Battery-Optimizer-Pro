"""
Unit tests for MLAnalytics module
"""
import unittest
from unittest.mock import patch, MagicMock
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from analytics_ml import MLAnalytics, AnalyticsResult, TrendPrediction, get_ml_analytics


class TestMLAnalytics(unittest.TestCase):
    """Test cases for MLAnalytics class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.analytics = MLAnalytics()
    
    def test_analyze_usage_pattern_normal(self):
        """Test usage pattern analysis with normal data"""
        data = {
            'avg_discharge_rate': 10,
            'avg_charge_level': 60,
            'health_percent': 90
        }
        
        result = self.analytics.analyze_usage_pattern(data)
        
        self.assertIsInstance(result, AnalyticsResult)
        self.assertIsNotNone(result.prediction)
        self.assertGreater(result.confidence, 0)
        self.assertIn('efficiency_score', result.prediction)
        self.assertIn('usage_pattern', result.prediction)
    
    def test_analyze_usage_pattern_heavy(self):
        """Test usage pattern with heavy usage"""
        data = {
            'avg_discharge_rate': 20,
            'avg_charge_level': 40,
            'health_percent': 75
        }
        
        result = self.analytics.analyze_usage_pattern(data)
        
        self.assertIn(result.prediction['usage_pattern'], ['heavy', 'intensive'])
    
    def test_analyze_usage_pattern_light(self):
        """Test usage pattern with light usage"""
        data = {
            'avg_discharge_rate': 5,
            'avg_charge_level': 70,
            'health_percent': 95
        }
        
        result = self.analytics.analyze_usage_pattern(data)
        
        self.assertEqual(result.prediction['usage_pattern'], 'light')
    
    def test_confidence_interval(self):
        """Test that confidence intervals are calculated"""
        data = {'avg_discharge_rate': 10, 'avg_charge_level': 50}
        
        result = self.analytics.analyze_usage_pattern(data)
        
        self.assertIsNotNone(result.confidence_interval)
        self.assertEqual(len(result.confidence_interval), 2)
        low, high = result.confidence_interval
        self.assertLessEqual(low, high)
    
    def test_predict_battery_life_valid(self):
        """Test battery life prediction with valid data"""
        result = self.analytics.predict_battery_life(50, 10)
        
        self.assertIsNotNone(result)
        self.assertIn('hours_remaining', result)
        self.assertEqual(result['hours_remaining'], 5.0)
    
    def test_predict_battery_life_zero_discharge(self):
        """Test battery life prediction with zero discharge rate"""
        result = self.analytics.predict_battery_life(50, 0)
        
        self.assertIsNone(result['hours_remaining'])
    
    def test_predict_battery_life_negative_discharge(self):
        """Test battery life prediction with negative discharge rate"""
        result = self.analytics.predict_battery_life(50, -5)
        
        self.assertIsNone(result['hours_remaining'])
    
    def test_calculate_energy_score(self):
        """Test energy score calculation"""
        metrics = {
            'health_percent': 90,
            'discharge_rate': 10,
            'current_percent': 60,
            'temperature': 30,
            'cycle_count': 100
        }
        
        result = self.analytics.calculate_energy_score(metrics)
        
        self.assertIn('total_score', result)
        self.assertIn('grade', result)
        self.assertIn('components', result)
        self.assertLessEqual(result['total_score'], 100)
        self.assertGreaterEqual(result['total_score'], 0)
    
    def test_get_recommendations_healthy_battery(self):
        """Test recommendations for healthy battery"""
        recommendations = self.analytics.get_recommendations(90)
        
        self.assertIsInstance(recommendations, list)
        self.assertGreater(len(recommendations), 0)
    
    def test_get_recommendations_degraded_battery(self):
        """Test recommendations for degraded battery"""
        recommendations = self.analytics.get_recommendations(65)
        
        self.assertIsInstance(recommendations, list)
        # Should have replacement recommendation
        has_replacement_rec = any('replacement' in rec.lower() for rec in recommendations)
        self.assertTrue(has_replacement_rec)
    
    def test_get_recommendations_critical_battery(self):
        """Test recommendations for critical battery"""
        recommendations = self.analytics.get_recommendations(45)
        
        self.assertIsInstance(recommendations, list)
        # Should have critical recommendation
        has_critical_rec = any('critical' in rec.lower() for rec in recommendations)
        self.assertTrue(has_critical_rec)
    
    def test_add_sample(self):
        """Test adding data samples"""
        sample = {
            'battery_percent': 75,
            'cpu_percent': 30,
            'discharge_rate': 8,
            'is_charging': False
        }
        
        # Should not raise
        self.analytics.add_sample(sample)
        self.assertEqual(len(self.analytics._history), 1)
    
    def test_singleton_instance(self):
        """Test singleton pattern for get_ml_analytics"""
        instance1 = get_ml_analytics()
        instance2 = get_ml_analytics()
        
        self.assertIs(instance1, instance2)


class TestTrendPrediction(unittest.TestCase):
    """Test trend prediction functionality"""
    
    def setUp(self):
        self.analytics = MLAnalytics()
    
    def test_trend_prediction_insufficient_data(self):
        """Test trend prediction with insufficient data"""
        result = self.analytics.predict_battery_trend()
        
        self.assertIsNone(result)
    
    def test_trend_prediction_with_data(self):
        """Test trend prediction with sufficient data"""
        # Add enough samples
        base_time = datetime.now() - timedelta(hours=1)
        for i in range(10):
            sample = {
                'battery_percent': 100 - i * 5,
                'cpu_percent': 30,
                'discharge_rate': 10,
                'is_charging': False
            }
            self.analytics._history.append({
                'timestamp': base_time + timedelta(minutes=i * 6),
                **sample
            })
        
        result = self.analytics.predict_battery_trend()
        
        if result is not None:
            self.assertIsInstance(result, TrendPrediction)
            self.assertIn(result.direction, ['up', 'down', 'stable'])


class TestEnergyScoring(unittest.TestCase):
    """Test energy scoring edge cases"""
    
    def setUp(self):
        self.analytics = MLAnalytics()
    
    def test_perfect_score_conditions(self):
        """Test conditions that should yield high score"""
        metrics = {
            'health_percent': 100,
            'discharge_rate': 5,
            'current_percent': 50,
            'temperature': 25,
            'cycle_count': 50
        }
        
        result = self.analytics.calculate_energy_score(metrics)
        
        self.assertGreater(result['total_score'], 80)
        self.assertIn(result['grade'], ['A+', 'A', 'B+'])
    
    def test_poor_score_conditions(self):
        """Test conditions that should yield low score"""
        metrics = {
            'health_percent': 50,
            'discharge_rate': 30,
            'current_percent': 95,
            'temperature': 50,
            'cycle_count': 800
        }
        
        result = self.analytics.calculate_energy_score(metrics)
        
        self.assertLess(result['total_score'], 50)
        self.assertIn(result['grade'], ['D', 'F'])


if __name__ == '__main__':
    unittest.main()
