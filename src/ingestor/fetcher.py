# src/ingestor/fetcher.py
import os
import time
import requests
from typing import Dict, List, Optional
from src.config import config

class TleFetcher:
    """Handles network requests and local disk caching for satellite orbital elements."""
    
    def __init__(self, url: str = config.CELESTRAK_URL):
        self.url = url
        # Define a local path to save the master text dump
        self.cache_filename = "active_satellites_cache.tle"
        # 24 hours in seconds (86400 seconds)
        self.cache_expiry = 86400 

    def fetch_raw_tle_data(self) -> Optional[str]:
        """Fetches raw TLE data from local file cache or falls back to CelesTrak if expired."""
        
        # Check if we have a fresh local cache copy on disk
        if os.path.exists(self.cache_filename):
            file_age = time.time() - os.path.getmtime(self.cache_filename)
            if file_age < self.cache_expiry:
                print(f"📦 Local Cache Hit: Loading TLE records directly from disk ({int(file_age/60)}m old).")
                with open(self.cache_filename, "r", encoding="utf-8") as f:
                    return f.read()
            else:
                print("⏳ Local TLE cache has expired. Attempting network synchronization...")
        else:
            print("🔍 No local TLE cache found. Querying aerospace registry...")

        # Network Fallback
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            response = requests.get(self.url, headers=headers, timeout=15)
            response.raise_for_status()
            
            # Save the successful file down to our local disk cache immediately
            with open(self.cache_filename, "w", encoding="utf-8") as f:
                f.write(response.text)
            print("💾 Successfully refreshed local TLE snapshot cache on disk.")
            return response.text
            
        except requests.RequestException as e:
            print(f"❌ Error: Failed to connect to satellite registry endpoint: {e}")
            
            # High-availability fallback: If the network fails/403s but an old cache exists, use it anyway!
            if os.path.exists(self.cache_filename):
                print("⚠️ Network blocked. Falling back to expired local cache file to keep system alive!")
                with open(self.cache_filename, "r", encoding="utf-8") as f:
                    return f.read()
            return None

    def parse_tle_dataset(self, raw_data: str) -> List[Dict[str, str]]:
        """Parses a raw multi-line TLE text dump into structured satellite dictionaries."""
        if not raw_data:
            return []

        parsed_satellites = []
        lines = [line.strip() for line in raw_data.splitlines() if line.strip()]
        
        for i in range(0, len(lines) - 2, 3):
            name = lines[i]
            line1 = lines[i+1]
            line2 = lines[i+2]
            
            if config.TRACK_ALL_SATELLITES or any(target in name for target in config.TARGET_SATELLITES):
                parsed_satellites.append({
                    "name": name,
                    "line1": line1,
                    "line2": line2
                })
                
        return parsed_satellites