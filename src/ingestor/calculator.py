# We will build a clean mathematical wrapper around the sgp4 and datetime libraries 
# to handle this real-time stream propagation seamlessly.

from datetime import datetime, timezone
from typing import Dict, Optional
from sgp4.api import Satrec, WGS84
from sgp4.api import jday

class OrbitCalculator:
    """Uses the SGP4 propagation model to translate raw TLE strings into live planetary coordinates."""

    @staticmethod
    def calculate_position(line1: str, line2: str, target_time: Optional[datetime] = None) -> Optional[Dict[str, float]]:
        """
        Propagates a satellite's TLE state forward to a specific datetime.
        Returns Latitude (degrees), Longitude (degrees), and Altitude (kilometers).
        """
        # If no time is given, use the exact current moment in UTC
        if not target_time:
            target_time = datetime.now(timezone.utc)

        try:
            # Initialize the SGP4 satellite record from the TLE lines
            satellite = Satrec.twoline2rv(line1, line2)

            # SGP4 requires Julian dates split into days and fraction of day
            jd, fr = jday(
                target_time.year, target_time.month, target_time.day,
                target_time.hour, target_time.minute, target_time.second + target_time.microsecond / 1e6
            )

            # Propagate the orbit to our time targets
            # e: error code (0 means successful calculation)
            # r: position vector in TEME space (X, Y, Z in kilometers)
            # v: velocity vector in TEME space (dX, dY, dZ in km/s)
            e,r,v = satellite.sgp4(jd, fr)

            if e!=0:
                print(f"SGP4 Propagation error code: {e}")
                return None
            
            # --- Convert TEME Vectors to Geodetic Coordinates ---
            # We use the standard WGS84 earth shape constant values
            # X, Y, Z values map out relative positions from the Earth's center
            x, y, z = r[0], r[1], r[2]

            # Calculate absolute radial distance from Earth center
            radial_distance = (x**2 + y**2 + z**2)**0.5

            # WGS84 equatorial radius constant is roughly 6378.137 km
            earth_radius = 6378.137
            altitude = radial_distance - earth_radius

            # Calculate Longitude using the arc tangent of Y and X coordinate axes
            import math
            longitude_rad = math.atan2(y,x)


            # Calculate Latitude using the Z vertical axis shift ratio
            latitude_rad = math.asin(z / radial_distance)

            # Convert our radian values into human-readable degrees
            latitude = math.degrees(latitude_rad)
            longitude = math.degrees(longitude_rad)

            # Standardize Longitude into the predictable -180 to +180 degree grid format
            if longitude > 180:
                longitude -= 360
            elif longitude < -180:
                longitude += 360

            return{
                "latitude": round(latitude, 6),
                "longitude": round(longitude, 6),
                "altitude_km": round(altitude, 2)
            }
        
        except Exception as ex:
            print(f"Mathematical processing failure: {ex}")
            return None
