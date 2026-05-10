import logging
import json
from datetime import datetime
from pathlib import Path
import threading
import time

logger = logging.getLogger(__name__)

class LocationTimeService:
    """Service to fetch and cache user location and time information"""
    
    _instance = None
    _lock = threading.Lock()
    _location_cache = None
    _cache_time = None
    _cache_ttl = 300  # 5 minutes - fresher data
    _manual_location = None  # Manual location override
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.cache_file = Path.home() / ".battery_optimizer" / "location_cache.json"
        self.manual_location_file = Path.home() / ".battery_optimizer" / "manual_location.json"
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self._load_manual_location()
    
    def _load_manual_location(self):
        """Load manual location if set"""
        try:
            if self.manual_location_file.exists():
                with open(self.manual_location_file, 'r') as f:
                    LocationTimeService._manual_location = json.load(f)
                    logger.info(f"Manual location loaded: {LocationTimeService._manual_location.get('formatted')}")
        except Exception as e:
            logger.debug(f"No manual location set: {e}")
    
    def set_manual_location(self, city, region="", country="PK"):
        """Set manual location for accuracy"""
        location = {
            "city": city,
            "region": region,
            "country": country,
            "country_code": country,
            "formatted": f"{city}, {region}, {country}" if region else f"{city}, {country}",
            "manual": True,
            "timestamp": time.time()
        }
        LocationTimeService._manual_location = location
        LocationTimeService._location_cache = location
        LocationTimeService._cache_time = time.time()
        
        try:
            with open(self.manual_location_file, 'w') as f:
                json.dump(location, f, indent=2)
            logger.info(f"Manual location set: {location['formatted']}")
        except Exception as e:
            logger.error(f"Failed to save manual location: {e}")
        
        return location
    
    def clear_manual_location(self):
        """Clear manual location and use IP-based detection"""
        LocationTimeService._manual_location = None
        LocationTimeService._location_cache = None
        LocationTimeService._cache_time = None
        
        try:
            if self.manual_location_file.exists():
                self.manual_location_file.unlink()
        except Exception as e:
            logger.debug(f"Failed to delete manual location file: {e}")
    
    def get_current_time(self):
        """Get current time formatted nicely"""
        now = datetime.now()
        time_str = now.strftime("%I:%M:%S %p")  # 12-hour format with AM/PM
        date_str = now.strftime("%A, %B %d, %Y")
        return {
            "time": time_str,
            "date": date_str,
            "formatted": f"{time_str} - {date_str}",
            "timestamp": now.isoformat()
        }
    
    def get_location(self):
        """Get user location with caching"""
        current_time = time.time()
        
        # Check manual location first (highest priority)
        if LocationTimeService._manual_location is not None:
            return LocationTimeService._manual_location
        
        # Check cache
        if LocationTimeService._location_cache is not None and LocationTimeService._cache_time is not None:
            if (current_time - LocationTimeService._cache_time) < LocationTimeService._cache_ttl:
                return LocationTimeService._location_cache
        
        # Try to load from file cache
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r') as f:
                    cached = json.load(f)
                    if cached.get('timestamp'):
                        cache_age = current_time - cached['timestamp']
                        if cache_age < LocationTimeService._cache_ttl:
                            LocationTimeService._location_cache = cached
                            LocationTimeService._cache_time = current_time
                            return cached
            except Exception as e:
                logger.debug(f"Failed to load location cache: {e}")
        
        # Fetch location from API
        location = self._fetch_location_from_api()
        if location:
            LocationTimeService._location_cache = location
            LocationTimeService._cache_time = current_time
            self._save_location_cache(location)
        
        return location
    
    def _fetch_location_from_api(self):
        """Fetch location from multiple APIs for best accuracy"""
        try:
            import requests
            
            # API priority list - ordered by accuracy for Pakistan region
            apis = [
                {
                    "name": "DB-IP (Most Accurate)",
                    "url": "http://api.db-ip.com/v2/free/self",
                    "parser": self._parse_dbip_response,
                    "timeout": 8
                },
                {
                    "name": "ip-api.com",
                    "url": "http://ip-api.com/json/?fields=status,city,country,countryCode,timezone,lat,lon,isp,regionName,district",
                    "parser": self._parse_ipapi_response,
                    "timeout": 8
                },
                {
                    "name": "ipwho.is (Detailed)",
                    "url": "https://ipwho.is/",
                    "parser": self._parse_ipwhois_response,
                    "timeout": 8
                },
                {
                    "name": "IPinfo.io",
                    "url": "https://ipinfo.io/json",
                    "parser": self._parse_ipinfo_response,
                    "timeout": 10
                },
            ]
            
            headers = {"User-Agent": "Smart-Battery-Optimizer/4.5", "Accept": "application/json"}
            
            for api in apis:
                try:
                    logger.debug(f"Trying {api['name']}...")
                    response = requests.get(api["url"], timeout=api["timeout"], headers=headers)
                    
                    if response.status_code == 200:
                        data = response.json()
                        location = api["parser"](data)
                        
                        if location and location.get("city") and location.get("city") not in ["Unknown", ""]:
                            logger.info(f"Location via {api['name']}: {location.get('formatted')}")
                            return location
                except requests.exceptions.Timeout:
                    logger.debug(f"{api['name']} timed out")
                except requests.exceptions.ConnectionError:
                    logger.debug(f"{api['name']} connection failed")
                except Exception as e:
                    logger.debug(f"{api['name']} error: {e}")
                    
        except ImportError:
            logger.debug("requests library not available")
        except Exception as e:
            logger.warning(f"Location fetch failed: {e}")
        
        # Fallback
        return {
            "city": "Unknown",
            "country": "Unknown",
            "formatted": "Location unavailable",
            "timestamp": time.time()
        }
    
    def _parse_dbip_response(self, data):
        """Parse DB-IP response - most accurate"""
        try:
            city = data.get("city", "Unknown")
            region = data.get("stateProv", "")
            country = data.get("countryName", "Unknown")
            country_code = data.get("countryCode", "XX")
            
            formatted = f"{city}, {region}, {country_code}" if region else f"{city}, {country_code}"
            
            return {
                "city": city,
                "region": region,
                "country": country,
                "country_code": country_code,
                "formatted": formatted,
                "isp": data.get("isp", "Unknown"),
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"DB-IP parse error: {e}")
            return None
    
    def _parse_ipwhois_response(self, data):
        """Parse ipwho.is response - includes district level"""
        try:
            if not data.get("success", True):
                return None
                
            city = data.get("city", "Unknown")
            region = data.get("region", "")
            country = data.get("country", "Unknown")
            country_code = data.get("country_code", "XX")
            
            formatted = f"{city}, {region}, {country_code}" if region else f"{city}, {country_code}"
            
            return {
                "city": city,
                "region": region,
                "country": country,
                "country_code": country_code,
                "timezone": data.get("timezone", {}).get("id", "UTC"),
                "latitude": data.get("latitude", 0),
                "longitude": data.get("longitude", 0),
                "isp": data.get("connection", {}).get("isp", "Unknown"),
                "formatted": formatted,
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"ipwho.is parse error: {e}")
            return None
    
    def _parse_ipapi_response(self, data):
        """Parse ip-api.com response"""
        try:
            if data.get("status") != "success":
                return None
                
            city = data.get("city", "Unknown")
            region = data.get("regionName", "")
            country_code = data.get("countryCode", "XX")
            
            # Include district if available for more accuracy
            district = data.get("district", "")
            if district and district != city:
                formatted = f"{city} ({district}), {region}, {country_code}"
            elif region:
                formatted = f"{city}, {region}, {country_code}"
            else:
                formatted = f"{city}, {country_code}"
            
            return {
                "city": city,
                "region": region,
                "district": district,
                "country": data.get("country", "Unknown"),
                "country_code": country_code,
                "timezone": data.get("timezone", "UTC"),
                "latitude": data.get("lat", 0),
                "longitude": data.get("lon", 0),
                "isp": data.get("isp", "Unknown"),
                "formatted": formatted,
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"ip-api.com parse error: {e}")
            return None
        
        # Try to get location from Windows registry as fallback
        try:
            location = self._get_windows_location_from_registry()
            if location and location.get("city") and location.get("city") not in ["Unknown", "Unable to determine"]:
                return location
        except Exception as e:
            logger.debug(f"Windows registry location detection failed: {e}")
        
        # Final fallback: Return default location
        return {
            "city": "Unable to determine",
            "country": "Location service unavailable",
            "country_code": "--",
            "timezone": "UTC",
            "latitude": 0.0,
            "longitude": 0.0,
            "isp": "Unknown",
            "formatted": "Location unavailable (no internet)",
            "timestamp": time.time()
        }
    
    def _parse_ipapi_response(self, data):
        """Parse ipapi.co response"""
        try:
            return {
                "city": data.get("city", "Unknown"),
                "country": data.get("country_name", "Unknown"),
                "country_code": data.get("country_code", "XX"),
                "timezone": data.get("timezone", "UTC"),
                "latitude": float(data.get("latitude", 0)),
                "longitude": float(data.get("longitude", 0)),
                "formatted": f"{data.get('city', 'Unknown')}, {data.get('country_code', 'XX')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse ipapi response: {e}")
            return None
    
    def _parse_ipapi_com_response(self, data):
        """Parse ip-api.com response"""
        try:
            return {
                "city": data.get("city", "Unknown"),
                "country": data.get("country", "Unknown"),
                "country_code": data.get("countryCode", "XX"),
                "timezone": data.get("timezone", "UTC"),
                "latitude": float(data.get("lat", 0)),
                "longitude": float(data.get("lon", 0)),
                "formatted": f"{data.get('city', 'Unknown')}, {data.get('countryCode', 'XX')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse ip-api.com response: {e}")
            return None
    
    def _parse_ipapi_com_v2_response(self, data):
        """Parse ip-api.com v2 response with enhanced accuracy"""
        try:
            if data.get("status") != "success":
                return None
            city = data.get("city", "Unknown")
            region = data.get("regionName", "")
            country_code = data.get("countryCode", "XX")
            
            # Format with region if available
            if region and region != city:
                formatted = f"{city}, {region}, {country_code}"
            else:
                formatted = f"{city}, {country_code}"
            
            return {
                "city": city,
                "region": region,
                "country": data.get("country", "Unknown"),
                "country_code": country_code,
                "timezone": data.get("timezone", "UTC"),
                "latitude": float(data.get("lat", 0)),
                "longitude": float(data.get("lon", 0)),
                "isp": data.get("isp", "Unknown"),
                "formatted": formatted,
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse ip-api.com v2 response: {e}")
            return None
    
    def _parse_ipinfo_token_response(self, data):
        """Parse ipinfo.io token response with enhanced accuracy"""
        try:
            loc_parts = data.get("loc", "0,0").split(",")
            city = data.get("city", "Unknown")
            region = data.get("region", "")
            country = data.get("country", "XX")
            
            # Build formatted string with region for better accuracy
            if region and region != city:
                formatted = f"{city}, {region}, {country}"
            else:
                formatted = f"{city}, {country}"
            
            return {
                "city": city,
                "region": region,
                "country": country,
                "country_code": country,
                "timezone": data.get("timezone", "UTC"),
                "latitude": float(loc_parts[0]) if len(loc_parts) > 0 else 0.0,
                "longitude": float(loc_parts[1]) if len(loc_parts) > 1 else 0.0,
                "postal": data.get("postal", ""),
                "org": data.get("org", ""),
                "hostname": data.get("hostname", ""),
                "isp": data.get("org", "Unknown"),
                "formatted": formatted,
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse ipinfo.io token response: {e}")
            return None
    
    def _parse_geoip_response(self, data):
        """Parse json.geoip.rs response"""
        try:
            return {
                "city": data.get("city", "Unknown"),
                "country": data.get("country_name", "Unknown"),
                "country_code": data.get("country_code", "XX"),
                "timezone": data.get("timezone", "UTC"),
                "latitude": float(data.get("latitude", 0)),
                "longitude": float(data.get("longitude", 0)),
                "formatted": f"{data.get('city', 'Unknown')}, {data.get('country_code', 'XX')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse geoip response: {e}")
            return None
    
    def _parse_ipinfo_response(self, data):
        """Parse ipinfo.io response"""
        try:
            loc_parts = data.get("loc", "0,0").split(",")
            return {
                "city": data.get("city", "Unknown"),
                "country": data.get("country", "Unknown"),
                "country_code": data.get("country", "XX"),
                "timezone": data.get("timezone", "UTC"),
                "latitude": float(loc_parts[0]) if len(loc_parts) > 0 else 0.0,
                "longitude": float(loc_parts[1]) if len(loc_parts) > 1 else 0.0,
                "formatted": f"{data.get('city', 'Unknown')}, {data.get('country', 'Unknown')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse ipinfo response: {e}")
            return None
    
    def _get_windows_location(self):
        """Get location from Windows settings as fallback"""
        try:
            import wmi
            w = wmi.WMI()
            
            for item in w.query("Select StandardName from Win32_TimeZone"):
                timezone = item.StandardName
                tz_map = {
                    "Eastern Standard Time": {"city": "New York", "country": "United States", "country_code": "US"},
                    "Central Standard Time": {"city": "Chicago", "country": "United States", "country_code": "US"},
                    "Mountain Standard Time": {"city": "Denver", "country": "United States", "country_code": "US"},
                    "Pacific Standard Time": {"city": "Los Angeles", "country": "United States", "country_code": "US"},
                    "GMT Standard Time": {"city": "London", "country": "United Kingdom", "country_code": "GB"},
                }
                
                if timezone in tz_map:
                    info = tz_map[timezone]
                    return {
                        "city": info["city"],
                        "country": info["country"],
                        "country_code": info["country_code"],
                        "timezone": timezone,
                        "latitude": 0.0,
                        "longitude": 0.0,
                        "formatted": f"{info['city']}, {info['country_code']}",
                        "timestamp": time.time()
                    }
        except Exception as e:
            logger.debug(f"Failed to get Windows location: {e}")
        return None
    
    def _get_windows_location_from_registry(self):
        """Get location from Windows registry timezone"""
        try:
            import wmi
            w = wmi.WMI(namespace="root\\cimv2")
            
            for item in w.query("Select Bias, StandardName from Win32_TimeZone"):
                timezone = item.StandardName
                # Map Windows timezones to approximate locations
                tz_map = {
                    "Eastern Standard Time": {"city": "New York", "country": "United States", "country_code": "US"},
                    "Central Standard Time": {"city": "Chicago", "country": "United States", "country_code": "US"},
                    "Mountain Standard Time": {"city": "Denver", "country": "United States", "country_code": "US"},
                    "Pacific Standard Time": {"city": "Los Angeles", "country": "United States", "country_code": "US"},
                    "GMT Standard Time": {"city": "London", "country": "United Kingdom", "country_code": "GB"},
                    "Central European Standard Time": {"city": "Berlin", "country": "Germany", "country_code": "DE"},
                    "China Standard Time": {"city": "Beijing", "country": "China", "country_code": "CN"},
                    "Tokyo Standard Time": {"city": "Tokyo", "country": "Japan", "country_code": "JP"},
                    "AUS Eastern Standard Time": {"city": "Sydney", "country": "Australia", "country_code": "AU"},
                }
                
                if timezone in tz_map:
                    info = tz_map[timezone]
                    return {
                        "city": info["city"],
                        "country": info["country"],
                        "country_code": info["country_code"],
                        "timezone": timezone,
                        "latitude": 0.0,
                        "longitude": 0.0,
                        "isp": "Windows Registry",
                        "formatted": f"{info['city']}, {info['country_code']}",
                        "timestamp": time.time()
                    }
        except Exception as e:
            logger.debug(f"Failed to get Windows registry location: {e}")
        return None
    
    def _parse_maxmind_response(self, data):
        """Parse MaxMind GeoIP2 response"""
        try:
            city_obj = data.get("city", {})
            country_obj = data.get("country", {})
            location_obj = data.get("location", {})
            
            return {
                "city": city_obj.get("names", {}).get("en", "Unknown"),
                "country": country_obj.get("names", {}).get("en", "Unknown"),
                "country_code": country_obj.get("iso_code", "XX"),
                "timezone": location_obj.get("time_zone", "UTC"),
                "latitude": float(location_obj.get("latitude", 0)),
                "longitude": float(location_obj.get("longitude", 0)),
                "formatted": f"{city_obj.get('names', {}).get('en', 'Unknown')}, {country_obj.get('iso_code', 'XX')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse MaxMind response: {e}")
            return None
    
    def _parse_dbip_response(self, data):
        """Parse DB-IP response"""
        try:
            return {
                "city": data.get("city", "Unknown"),
                "country": data.get("country", "Unknown"),
                "country_code": data.get("countryCode", "XX"),
                "timezone": data.get("timezone", "UTC"),
                "latitude": float(data.get("latitude", 0)),
                "longitude": float(data.get("longitude", 0)),
                "formatted": f"{data.get('city', 'Unknown')}, {data.get('countryCode', 'XX')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse DB-IP response: {e}")
            return None
    
    def _parse_ipify_response(self, data):
        """Parse IPify response"""
        try:
            return {
                "city": data.get("city", "Unknown"),
                "country": data.get("country", "Unknown"),
                "country_code": data.get("country_code", "XX"),
                "timezone": data.get("timezone", "UTC"),
                "latitude": 0.0,
                "longitude": 0.0,
                "formatted": f"{data.get('city', 'Unknown')}, {data.get('country_code', 'XX')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse IPify response: {e}")
            return None
    
    def _parse_geojs_response(self, data):
        """Parse GeoJS response"""
        try:
            return {
                "city": data.get("city", "Unknown"),
                "country": data.get("country", "Unknown"),
                "country_code": data.get("country_code", "XX"),
                "timezone": "UTC",
                "latitude": float(data.get("latitude", 0)),
                "longitude": float(data.get("longitude", 0)),
                "isp": data.get("organization_name", "Unknown"),
                "formatted": f"{data.get('city', 'Unknown')}, {data.get('country_code', 'XX')}",
                "timestamp": time.time()
            }
        except Exception as e:
            logger.debug(f"Failed to parse GeoJS response: {e}")
            return None
    
    def _save_location_cache(self, location):
        """Save location to cache file"""
        try:
            with open(self.cache_file, 'w') as f:
                json.dump(location, f, indent=2)
        except Exception as e:
            logger.debug(f"Failed to save location cache: {e}")
    
    def get_location_and_time(self):
        """Get both location and time information"""
        return {
            "location": self.get_location(),
            "time": self.get_current_time()
        }

# Singleton instance
_location_time_service = LocationTimeService()

def get_location_time_service():
    """Get the singleton instance of LocationTimeService"""
    return _location_time_service
