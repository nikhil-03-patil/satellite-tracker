# run_pipeline.py
import time
from datetime import datetime, timezone
from src.ingestor.fetcher import TleFetcher
from src.ingestor.calculator import OrbitCalculator

def main():
    print("=" * 60)
    print("INITIALIZING SATELLITE TRACKING PIPELINE LOGIC")
    print("=" * 60)

    # 1. Initialize our fetcher module
    fetcher = TleFetcher()
    
    print("\n[1/3] Connecting to space registry to download TLE data...")
    raw_data = fetcher.fetch_raw_tle_data()
    
    if not raw_data:
        print("❌ Pipeline stopped: Could not fetch raw data.")
        return

    # 2. Parse and filter the raw text data
    print("[2/3] Filtering and parsing satellite targets...")
    tracked_satellites = fetcher.parse_tle_dataset(raw_data)
    print(f"✅ Found {len(tracked_satellites)} of our configured target satellites.")

    if not tracked_satellites:
        print("❌ Pipeline stopped: No matching target satellites found.")
        return

    # 3. Calculate live orbital tracks in a loop to simulate a real-time stream
    print("\n[3/3] Starting real-time coordinate computation engine (Press Ctrl+C to stop):")
    print("-" * 60)
    
    try:
        # Loop 5 times just to prove the real-time movement calculation works
        for _ in range(5):
            current_time = datetime.now(timezone.utc)
            print(f"\nTimestamp (UTC): {current_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}")
            
            for sat in tracked_satellites:
                coords = OrbitCalculator.calculate_position(sat["line1"], sat["line2"], current_time)
                
                if coords:
                    print(
                        f"🛰️  {sat['name']:<12} | "
                        f"Lat: {coords['latitude']:>10.4f}° | "
                        f"Lon: {coords['longitude']:>10.4f}° | "
                        f"Alt: {coords['altitude_km']:>8.1f} km"
                    )
            
            # Wait 2 seconds before calculating the next tick
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\nPipeline execution stopped by user.")
        
    print("\n" + "=" * 60)
    print("PIPELINE SIMULATION COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()