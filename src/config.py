import os

class Config:
    # URL to fetch a curated list of prominent active satellites from CelesTrak
    CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle"

    # We set this flag to True if we want to track absolutely everything available
    TRACK_ALL_SATELLITES = True

    # Kept as a fallback alternative
    TARGET_SATELLITES = [
        "ISS (ZARYA)",       # International Space Station
        "HST",               # Hubble Space Telescope
        "TIANGONG",          # Chinese Space Station
        
    ]

config = Config()