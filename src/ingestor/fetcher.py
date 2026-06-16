# Here, we'll write a clean, defensive class responsible for downloading the raw TLE stream 
# and parsing it into neat, iterable dictionaries.

import requests
from typing import Dict, List, Optional
from src.config import config

class TleFetcher:
    """Handles network requests to space data providers to fetch satellite orbital elements."""

    def __init__(self, url: str = config.CELESTRAK_URL):
        self.url = url

    def fetch_raw_tle_data(self) -> Optional[str]:
        """Fetches the raw global TLE text dataset from CelesTrak."""
        try:
            response = requests.get(self.url, timeout=10)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Error: Failed to connect to satellite registry endpoint:{e}")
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
            
            # If TRACK_ALL_SATELLITES is true, bypass the whitelist entirely and capture everything!
            if config.TRACK_ALL_SATELLITES or any(target in name for target in config.TARGET_SATELLITES):
                parsed_satellites.append({
                    "name": name,
                    "line1": line1,
                    "line2": line2
                })
                
        return parsed_satellites


    # def parse_tle_dataset(self, raw_data: str) -> List[Dist[str,str]]:
    #     """
    #     Parses a raw multi-line TLE text dump into structured satellite dictionaries.
    #     Filters data to target our specified satellites of interest.
    #     """

    #     if not raw_data:
    #         return []
        
    #     parsed_satellites = []
    #     lines = [line.strip() for line in raw_data.splitlines() if line.strip()]

    #     # TLE datasets run in clean 3-line blocks: Name, Line 1, Line 2
    #     for i in range(0, len(lines) - 2, 3):
    #         name = lines[i]
    #         line1 = lines[i+1]
    #         line2 = lines[i+2]

    #         # Match against our configuration whitelist
    #         if any(target in name for target in config.TARGET_SATELLITES):
    #             parsed_satellites.append({
    #                 "name": name,
    #                 "line1": line1,
    #                 "line2": line2
    #             })

    #     return parsed_satellites

