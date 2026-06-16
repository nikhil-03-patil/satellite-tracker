import os

class Config:
    # URL to fetch a curated list of prominent active satellites from CelesTrak
    CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle"

    # We will start by tracking a small collection of iconic satellites for performance testing
    TARGET_SATELLITES = [
        "ISS (ZARYA)",       # International Space Station
        "HST",               # Hubble Space Telescope
        "TIANGONG",          # Chinese Space Station
        "NOAA 19",           # Weather Satellite
        "GOES 16"            # Geostationary Weather Satellite
    ]

config = Config()