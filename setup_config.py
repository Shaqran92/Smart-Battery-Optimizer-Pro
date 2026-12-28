"""
Smart Battery Optimizer v5.0 - Installation & Configuration Guide

This guide helps set up the application for both high-end and low-spec machines.
"""

import json
from pathlib import Path


# Configuration templates for different machine types

ULTRA_LOW_SPEC = {
    "battery": {
        "low_threshold": 15,
        "high_threshold": 85,
        "full_threshold": 100,
        "check_interval": 120,  # Check every 2 minutes
        "enable_smart_charging": True
    },
    "optimization": {
        "auto_optimize_on_low_battery": True,
        "brightness_level": 20,
        "volume_level": 30,
        "memory_threshold": 500,  # Optimize if > 500MB available
        "enable_memory_optimization": True
    },
    "ui": {
        "theme": "light",
        "show_notifications": True,
        "minimize_to_tray": True,
        "start_minimized": False,
        "refresh_interval": 10,  # Slower UI updates
        "disable_animations": True
    },
    "processes": {
        "excluded": ["explorer.exe", "dwm.exe"],
        "protected": ["System", "Registry", "smss.exe", "csrss.exe"],
        "auto_terminate_stopped": False
    },
    "logging": {
        "level": "WARNING",  # Reduce logging overhead
        "max_file_size": 5242880,  # 5MB
        "backup_count": 3
    },
    "performance": {
        "memory_threshold_warning": 80,
        "memory_threshold_critical": 95,
        "cache_ttl": 5,
        "adaptive_intervals": True,
        "max_process_cache_size": 100,
        "enable_performance_monitor": True
    }
}

LOW_SPEC = {
    "battery": {
        "low_threshold": 20,
        "high_threshold": 80,
        "full_threshold": 100,
        "check_interval": 60,  # Check every minute
        "enable_smart_charging": True
    },
    "optimization": {
        "auto_optimize_on_low_battery": True,
        "brightness_level": 30,
        "volume_level": 30,
        "memory_threshold": 300,
        "enable_memory_optimization": True
    },
    "ui": {
        "theme": "light",
        "show_notifications": True,
        "minimize_to_tray": True,
        "start_minimized": False,
        "refresh_interval": 5,
        "disable_animations": True
    },
    "processes": {
        "excluded": ["explorer.exe", "Code.exe", "python.exe", "dwm.exe"],
        "protected": ["System", "Registry", "smss.exe", "csrss.exe", "services.exe"],
        "auto_terminate_stopped": False
    },
    "logging": {
        "level": "INFO",
        "max_file_size": 10485760,  # 10MB
        "backup_count": 5
    },
    "performance": {
        "memory_threshold_warning": 75,
        "memory_threshold_critical": 90,
        "cache_ttl": 5,
        "adaptive_intervals": True,
        "max_process_cache_size": 200,
        "enable_performance_monitor": True
    }
}

BALANCED = {
    "battery": {
        "low_threshold": 20,
        "high_threshold": 80,
        "full_threshold": 100,
        "check_interval": 30,  # Check every 30 seconds
        "enable_smart_charging": True
    },
    "optimization": {
        "auto_optimize_on_low_battery": True,
        "brightness_level": 50,
        "volume_level": 30,
        "memory_threshold": 200,
        "enable_memory_optimization": False
    },
    "ui": {
        "theme": "light",
        "show_notifications": True,
        "minimize_to_tray": True,
        "start_minimized": False,
        "refresh_interval": 5,
        "disable_animations": False
    },
    "processes": {
        "excluded": ["explorer.exe", "Code.exe", "python.exe", "chrome.exe"],
        "protected": ["System", "Registry", "smss.exe", "csrss.exe"],
        "auto_terminate_stopped": False
    },
    "logging": {
        "level": "INFO",
        "max_file_size": 10485760,
        "backup_count": 5
    },
    "performance": {
        "memory_threshold_warning": 75,
        "memory_threshold_critical": 90,
        "cache_ttl": 5,
        "adaptive_intervals": True,
        "max_process_cache_size": 500,
        "enable_performance_monitor": False
    }
}

HIGH_END = {
    "battery": {
        "low_threshold": 20,
        "high_threshold": 80,
        "full_threshold": 100,
        "check_interval": 10,  # Check every 10 seconds
        "enable_smart_charging": True
    },
    "optimization": {
        "auto_optimize_on_low_battery": False,
        "brightness_level": 100,
        "volume_level": 100,
        "memory_threshold": 100,
        "enable_memory_optimization": False
    },
    "ui": {
        "theme": "dark",
        "show_notifications": True,
        "minimize_to_tray": False,
        "start_minimized": False,
        "refresh_interval": 1,
        "disable_animations": False
    },
    "processes": {
        "excluded": ["explorer.exe"],
        "protected": ["System", "Registry"],
        "auto_terminate_stopped": False
    },
    "logging": {
        "level": "DEBUG",
        "max_file_size": 52428800,  # 50MB
        "backup_count": 10
    },
    "performance": {
        "memory_threshold_warning": 80,
        "memory_threshold_critical": 95,
        "cache_ttl": 10,
        "adaptive_intervals": False,
        "max_process_cache_size": 1000,
        "enable_performance_monitor": False
    }
}


def detect_machine_spec():
    """
    Auto-detect machine specifications
    Returns: 'ultra_low', 'low', 'balanced', or 'high'
    """
    try:
        import psutil
        
        ram_gb = psutil.virtual_memory().total / (1024 ** 3)
        cpu_count = psutil.cpu_count()
        
        if ram_gb < 1 or cpu_count <= 1:
            return 'ultra_low'
        elif ram_gb < 2 or cpu_count <= 2:
            return 'low'
        elif ram_gb < 4 or cpu_count <= 4:
            return 'balanced'
        else:
            return 'high'
    except:
        return 'balanced'


def get_recommended_config():
    """Get recommended configuration based on machine specs"""
    spec = detect_machine_spec()
    
    if spec == 'ultra_low':
        return ULTRA_LOW_SPEC
    elif spec == 'low':
        return LOW_SPEC
    elif spec == 'balanced':
        return BALANCED
    else:
        return HIGH_END


def setup_configuration():
    """
    Setup initial configuration
    Prompts user for preferences
    """
    print("=" * 60)
    print("Smart Battery Optimizer v5.0 - Initial Setup")
    print("=" * 60)
    
    # Detect machine spec
    print("\nDetecting machine specifications...")
    spec = detect_machine_spec()
    print(f"Detected: {spec.upper()} END MACHINE")
    
    # Ask for manual config
    print("\nConfiguration Options:")
    print("1. Use recommended settings (auto-detected)")
    print("2. Use Ultra Low Spec settings (for very old machines)")
    print("3. Use Low Spec settings (1GB+ RAM)")
    print("4. Use Balanced settings (2-4GB RAM)")
    print("5. Use High End settings (4GB+ RAM)")
    print("6. Custom configuration")
    
    choice = input("\nSelect option (1-6): ").strip()
    
    if choice == '1':
        config = get_recommended_config()
    elif choice == '2':
        config = ULTRA_LOW_SPEC
    elif choice == '3':
        config = LOW_SPEC
    elif choice == '4':
        config = BALANCED
    elif choice == '5':
        config = HIGH_END
    else:
        config = get_recommended_config()
    
    # Save configuration
    config_dir = Path.home() / ".battery_optimizer"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / "config.json"
    
    from config import Config
    settings = Config(config_dir)
    merged = settings.load_config()
    for section, values in config.items():
        if isinstance(values, dict):
            merged.setdefault(section, {}).update(values)
        else:
            merged[section] = values
    settings.save_config(merged)

    print(f"\n✓ Configuration saved to: {config_file}")
    print("\nRecommended optimizations:")
    
    if spec in ['ultra_low', 'low']:
        print("• Enable 'Ultra Power Saver' profile for maximum battery life")
        print("• Set check interval to 60+ seconds")
        print("• Disable UI animations in settings")
        print("• Monitor memory usage regularly")
        print("• Consider closing other applications")
    
    print("\n✓ Setup complete! Run 'python main.py' to start.")


def optimize_for_low_spec():
    """
    Apply aggressive optimizations for low-spec machines
    """
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        from performance_optimizer import memory_manager, adaptive_interval
        from advanced_caching import cache_factory
        
        logger.info("Optimizing for low-spec machine...")
        
        # Enable aggressive memory optimization
        if memory_manager.should_optimize():
            logger.info("Running memory optimization...")
            memory_manager.optimize_memory()
        
        # Use adaptive intervals
        optimal_interval = adaptive_interval.get_optimal_interval()
        logger.info(f"Adaptive interval set to: {optimal_interval}s")
        
        # Clear caches if memory is critical
        memory_stats = memory_manager.get_memory_stats()
        if memory_stats.get('system_used_percent', 0) > 90:
            logger.warning("Memory critical - clearing caches")
            cache_factory.clear_all()
        
        logger.info("Low-spec optimizations complete")
        
    except Exception as e:
        logger.error(f"Failed to apply optimizations: {e}")


def performance_tuning_guide():
    """
    Print performance tuning guide
    """
    guide = """
╔════════════════════════════════════════════════════════════════╗
║          SMART BATTERY OPTIMIZER v5.0                         ║
║          Performance Tuning Guide                             ║
╚════════════════════════════════════════════════════════════════╝

FOR LOW-SPEC MACHINES (512MB - 1GB RAM):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. USE ULTRA POWER SAVER PROFILE
   • Reduces CPU usage by 30-40%
   • Disables unnecessary features
   • Maximizes battery life
   
2. INCREASE CHECK INTERVAL
   • Set battery check to 120 seconds
   • Reduces wake-ups and CPU usage
   • Still responsive for critical changes

3. REDUCE UI REFRESH RATE
   • Change refresh_interval to 10-15 seconds
   • Reduces GPU/CPU usage by 20%
   • Smoother operation overall

4. DISABLE ANIMATIONS
   • Set disable_animations: true
   • Saves 5-10% CPU usage
   • Better for older machines

5. ENABLE MEMORY OPTIMIZATION
   • Automatic cleanup at 80% memory
   • Prevents system slowdown
   • Maintains performance

6. REDUCE HISTORY SIZE
   • Keep battery history at 300 records (default: 500)
   • Saves ~5-10MB disk space
   • Faster data processing

FOR BALANCED MACHINES (2-4GB RAM):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. USE BALANCED PROFILE
   • Good balance of features and performance
   • Suitable for office/general use

2. SET CHECK INTERVAL TO 30-60 SECONDS
   • Good responsiveness and battery life
   • Monitors without excessive overhead

3. ENABLE CACHING
   • Reduces repeated computations
   • Improves perceived performance

4. MONITOR PERFORMANCE
   • Use performance monitor to track usage
   • Adjust settings as needed

FOR HIGH-END MACHINES (4GB+ RAM):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. USE DESIRED PROFILE
   • All features available
   • No performance limitations

2. SET CHECK INTERVAL TO 10-30 SECONDS
   • Maximum responsiveness
   • Excellent battery monitoring

3. ENABLE ALL FEATURES
   • Animations
   • Real-time monitoring
   • Advanced analytics

MEMORY OPTIMIZATION TIPS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

• Use memory_manager.optimize_memory() in code
• Clear caches: cache_factory.clear_all()
• Monitor with: memory_manager.get_memory_stats()
• Check process list: top 10 memory-consuming processes

CPU OPTIMIZATION TIPS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

• Use adaptive intervals (enabled by default)
• Reduce monitoring frequency when not needed
• Disable background optimization when plugged in
• Close browser tabs when not in use

BATTERY OPTIMIZATION TIPS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

• Use power profiles matched to activity
• Lower screen brightness to 30-50%
• Disable Bluetooth/WiFi when not needed
• Close power-hungry applications
• Avoid deep discharges (charge at 20-80%)

MONITORING PERFORMANCE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from performance_optimizer import performance_monitor, memory_manager

# Start monitoring
performance_monitor.start()

# Get current stats
stats = memory_manager.get_memory_stats()
print(f"Memory: {stats['percent']:.1f}%")

# Get metrics
metrics = performance_monitor.get_metrics()
print(f"Avg CPU: {metrics['avg_cpu']:.1f}%")

# Stop when done
performance_monitor.stop()

TROUBLESHOOTING:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Issue: High CPU usage
→ Increase check interval
→ Disable background features
→ Close other applications

Issue: High memory usage
→ Enable memory optimization
→ Clear caches manually
→ Reduce history size

Issue: Slow UI
→ Disable animations
→ Reduce refresh rate
→ Close extra windows

Issue: Poor battery life
→ Use Ultra Power Saver profile
→ Lower screen brightness
→ Close power-hungry apps

═════════════════════════════════════════════════════════════════
"""
    print(guide)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == 'setup':
            setup_configuration()
        elif sys.argv[1] == 'tune':
            performance_tuning_guide()
        elif sys.argv[1] == 'detect':
            spec = detect_machine_spec()
            print(f"Detected machine spec: {spec}")
            config = get_recommended_config()
            print("\nRecommended configuration:")
            print(json.dumps(config, indent=2))
    else:
        print("Smart Battery Optimizer v5.0 - Configuration Tools")
        print("\nUsage:")
        print("  python setup_config.py setup   - Initial setup wizard")
        print("  python setup_config.py tune    - Show tuning guide")
        print("  python setup_config.py detect  - Auto-detect machine specs")
