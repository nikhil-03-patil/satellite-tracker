# run_scale_pipeline.py
import time
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor
from src.ingestor.fetcher import TleFetcher
from src.ingestor.calculator import OrbitCalculator
from src.database.client import QuestDBClient

def process_tle_chunk(satellite_chunk: list, current_time: datetime) -> list:
    """
    Worker Process Task: Processes an entire batch segment of satellites 
    on an independent CPU core, bypassing the GIL completely.
    """
    results = []
    for sat in satellite_chunk:
        coords = OrbitCalculator.calculate_position(sat["line1"], sat["line2"], current_time)
        if coords:
            results.append({
                "name": sat["name"],
                "latitude": coords["latitude"],
                "longitude": coords["longitude"],
                "altitude_km": coords["altitude_km"]
            })
    return results

def main():
    print("=" * 75)
    print("  LAUNCHING HIGH-SCALE REAL-TIME GLOBAL SATELLITE TELEMETRY ENGINE")
    print("=" * 75)

    # 1. Initialize DB Cluster connection
    db = QuestDBClient()
    db.connect()
    db.init_schema()

    # 2. Fetch data stream
    fetcher = TleFetcher()
    print("\n🛰️  Downloading master global TLE orbital records from CelesTrak...")
    raw_data = fetcher.fetch_raw_tle_data()
    if not raw_data:
        print("❌ Initialization aborted: Could not connect to aerospace registry.")
        return

    all_satellites = fetcher.parse_tle_dataset(raw_data)
    total_count = len(all_satellites)
    print(f"✅ Download complete. Active satellites queued for live propagation: {total_count:,}")

    # Determine CPU configuration and create balanced processing chunks
    import os
    num_workers = max(1, os.cpu_count() - 1)  # Leave one core free for OS/DB stability
    chunk_size = max(1, total_count // num_workers)
    
    satellite_chunks = [
        all_satellites[i:i + chunk_size] 
        for i in range(0, total_count, chunk_size)
    ]
    print(f"🛠️  Allocating calculation payload across {num_workers} parallel CPU process workers.")
    print("\n🔥 Stream started. Propagating spatial trajectories... (Ctrl+C to stop)")
    print("-" * 75)

    # Context manager opens the persistent process execution workers
    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        try:
            while True:
                start_tick = time.time()
                current_time = datetime.now(timezone.utc)
                
                # 3. Parallel chunk calculations across completely different CPU cores
                futures = [
                    executor.submit(process_tle_chunk, chunk, current_time) 
                    for chunk in satellite_chunks
                ]
                
                computed_records = []
                for future in futures:
                    computed_records.extend(future.result())

                # 4. Instant network flush into QuestDB over raw ILP TCP socket
                if computed_records:
                    db.bulk_insert_ilp(computed_records)
                
                processing_duration = time.time() - start_tick
                print(f"🕒 [{current_time.strftime('%H:%M:%S')}] "
                      f"Processed & Streamed {len(computed_records):,} paths "
                      f"| Parallel Execution Time: {processing_duration:.3f}s")

                # Track uniform 1-second interval cadence targets
                sleep_time = max(0.01, 1.0 - processing_duration)
                time.sleep(sleep_time)

        except KeyboardInterrupt:
            print("\n🛑 Telemetry pipeline tracking stream terminated by user operator request.")
        finally:
            db.close()

if __name__ == "__main__":
    main()