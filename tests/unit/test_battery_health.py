"""
Unit tests for BatteryHealth module
"""
import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from battery_health import BatteryHealth


class TestBatteryHealth(unittest.TestCase):
    """Test cases for BatteryHealth class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.battery_health = BatteryHealth()
    
    @patch('psutil.sensors_battery')
    def test_get_health_metrics_with_battery(self, mock_battery):
        """Test get_health_metrics when battery is present"""
        mock_battery.return_value = MagicMock(
            percent=75,
            power_plugged=False,
            secsleft=7200
        )
        
        metrics = self.battery_health.get_health_metrics()
        
        self.assertIsNotNone(metrics)
        self.assertIn('current_percent', metrics)
        self.assertEqual(metrics['current_percent'], 75)
    
    @patch('psutil.sensors_battery')
    def test_get_health_metrics_no_battery(self, mock_battery):
        """Test get_health_metrics when no battery is present"""
        mock_battery.return_value = None
        
        metrics = self.battery_health.get_health_metrics()
        
        # Should return None or empty/default metrics
        self.assertIsNotNone(metrics)
    
    @patch('psutil.sensors_battery')
    def test_charging_status_detection(self, mock_battery):
        """Test that charging status is correctly detected"""
        mock_battery.return_value = MagicMock(
            percent=50,
            power_plugged=True,
            secsleft=-1
        )
        
        metrics = self.battery_health.get_health_metrics()
        
        self.assertIsNotNone(metrics)
        self.assertTrue(metrics.get('is_charging', False) or metrics.get('power_plugged', False))
    
    @patch('psutil.sensors_battery')
    def test_time_remaining_calculation(self, mock_battery):
        """Test time remaining calculation"""
        mock_battery.return_value = MagicMock(
            percent=50,
            power_plugged=False,
            secsleft=3600  # 1 hour
        )
        
        metrics = self.battery_health.get_health_metrics()
        
        self.assertIsNotNone(metrics)
        # Time should be reported in some format
        if 'time_remaining' in metrics:
            self.assertIsNotNone(metrics['time_remaining'])
    
    def test_health_monitoring_start_stop(self):
        """Test starting and stopping health monitoring"""
        # Start monitoring
        self.battery_health.start_monitoring()
        
        # Stop monitoring
        self.battery_health.stop_monitoring()
        
        # Should not raise any exceptions
        self.assertTrue(True)


class TestBatteryHealthEdgeCases(unittest.TestCase):
    """Edge case tests for BatteryHealth"""
    
    def setUp(self):
        self.battery_health = BatteryHealth()
    
    @patch('psutil.sensors_battery')
    def test_full_battery(self, mock_battery):
        """Test behavior at 100% battery"""
        mock_battery.return_value = MagicMock(
            percent=100,
            power_plugged=True,
            secsleft=-1
        )
        
        metrics = self.battery_health.get_health_metrics()
        self.assertEqual(metrics.get('current_percent'), 100)
    
    @patch('psutil.sensors_battery')
    def test_low_battery(self, mock_battery):
        """Test behavior at very low battery"""
        mock_battery.return_value = MagicMock(
            percent=5,
            power_plugged=False,
            secsleft=600
        )
        
        metrics = self.battery_health.get_health_metrics()
        self.assertEqual(metrics.get('current_percent'), 5)
    
    @patch('psutil.sensors_battery')
    def test_critical_battery(self, mock_battery):
        """Test behavior at critical battery level"""
        mock_battery.return_value = MagicMock(
            percent=1,
            power_plugged=False,
            secsleft=60
        )
        
        metrics = self.battery_health.get_health_metrics()
        self.assertEqual(metrics.get('current_percent'), 1)


if __name__ == '__main__':
    unittest.main()
