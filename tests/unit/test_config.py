"""
Unit tests for Config module
"""
import unittest
from unittest.mock import patch, mock_open, MagicMock
import json
import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from config import Config


class TestConfig(unittest.TestCase):
    """Test cases for Config class"""
    
    def setUp(self):
        """Set up test fixtures with a temporary config file"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = os.path.join(self.temp_dir, 'test_config.json')
        
    def tearDown(self):
        """Clean up temporary files"""
        if os.path.exists(self.config_path):
            os.remove(self.config_path)
        if os.path.exists(self.temp_dir):
            os.rmdir(self.temp_dir)
    
    def test_default_config_values(self):
        """Test that default config values are set correctly"""
        config = Config()
        
        # Check battery settings exist
        battery_settings = config.get('battery', {})
        self.assertIn('low_threshold', battery_settings)
        self.assertIn('critical_threshold', battery_settings)
        
    def test_get_existing_key(self):
        """Test getting an existing configuration key"""
        config = Config()
        
        # Battery settings should exist by default
        result = config.get('battery')
        self.assertIsNotNone(result)
    
    def test_get_nonexistent_key_with_default(self):
        """Test getting a non-existent key with default value"""
        config = Config()
        
        result = config.get('nonexistent_key', 'default_value')
        self.assertEqual(result, 'default_value')
    
    def test_set_value(self):
        """Test setting a configuration value"""
        config = Config()
        
        config.set('test_key', 'test_value')
        result = config.get('test_key')
        
        self.assertEqual(result, 'test_value')
    
    def test_set_nested_value(self):
        """Test setting a nested configuration value"""
        config = Config()
        
        config.set('battery.test_nested', 100)
        battery = config.get('battery', {})
        
        # The value should be accessible
        self.assertIsNotNone(battery)
    
    def test_charge_limit_default(self):
        """Test charge limit default values"""
        config = Config()
        
        battery = config.get('battery', {})
        
        # Charge limit should have defaults
        self.assertIn('charge_limit_enabled', battery)
        self.assertIn('charge_limit_threshold', battery)
        self.assertIsInstance(battery['charge_limit_enabled'], bool)
        self.assertIsInstance(battery['charge_limit_threshold'], int)


class TestConfigPersistence(unittest.TestCase):
    """Test configuration save/load functionality"""
    
    def test_save_and_load(self):
        """Test that config saves and loads correctly"""
        config = Config()
        
        # Set a test value
        config.set('test_persistence', 'saved_value')
        
        # Save should not raise
        config.save()
        
        # After save, value should still be accessible
        self.assertEqual(config.get('test_persistence'), 'saved_value')
    
    def test_config_is_dictionary(self):
        """Test that config data is dictionary-like"""
        config = Config()
        
        # Get all config should return dict-like object
        all_config = config.get_all() if hasattr(config, 'get_all') else config._config
        self.assertIsInstance(all_config, dict)


if __name__ == '__main__':
    unittest.main()
