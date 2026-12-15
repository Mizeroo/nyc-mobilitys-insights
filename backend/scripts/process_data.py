"""Stream the raw NYC taxi CSV into SQLite with vectorized validation and enrichment.

Usage: python backend/scripts/process_data.py --input train.zip
"""
import argparse
import csv
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.db import initialize_database, get_connection  # noqa: E402

EXPECTED = {
    "id", "vendor_id", "pickup_datetime", "dropoff_datetime", "passenger_count",
    "pickup_longitude", "pickup_latitude", "dropoff_longitude", "dropoff_latitude",
    "store_and_fwd_flag", "trip_duration",
}
BOUNDS = {"min_lon": -74.30, "max_lon": -73.60, "min_lat": 40.40, "max_lat": 41.10}
INDEX_DDL = [
    "CREATE INDEX IF NOT EXISTS idx_trips_pickup_datetime ON trips(pickup_datetime)",
    "CREATE INDEX IF NOT EXISTS idx_trips_pickup_date ON trips(pickup_date)",
    "CREATE INDEX IF NOT EXISTS idx_trips_pickup_hour ON trips(pickup_hour)",
    "CREATE INDEX IF NOT EXISTS idx_trips_vendor ON trips(vendor_id)",
    "CREATE INDEX IF NOT EXISTS idx_trips_duration ON trips(trip_duration_seconds)",
    "CREATE INDEX IF NOT EXISTS idx_trips_distance ON trips(trip_distance_km)",
    "CREATE INDEX IF NOT EXISTS idx_trips_pickup_grid ON trips(pickup_latitude,pickup_longitude)",
]
INSERT_SQL = """INSERT INTO trips(
 trip_id,vendor_id,pickup_datetime,dropoff_datetime,pickup_date,pickup_hour,pickup_weekday,
 passenger_count,pickup_longitude,pickup_latitude,dropoff_longitude,dropoff_latitude,
 store_and_fwd_flag,trip_duration_seconds,trip_distance_km,average_speed_kmh,fare_per_km)
 VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""


def haversine_km(lat1, lon1, lat2, lon2):
    """Vectorized Haversine great-circle distance; returns kilometres."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    return 6371.0088 * 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))


def write_rejections(path, rows, write_header):
    if not rows:
        return write_header
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["trip_id", "reason"])
        if write_header:
            writer.writeheader()
        writer.writerows(rows)
    return False


def clean_chunk(chunk):
    """Return enriched valid rows and a list of excluded records with reasons."""
    frame = chunk.copy()
    reasons = pd.Series("", index=frame.index, dtype="object")

    for column in ("pickup_datetime", "dropoff_datetime"):
        frame[column] = pd.to_datetime(frame[column], errors="coerce")
    numeric = ["vendor_id", "passenger_count", "pickup_longitude", "pickup_latitude",
               "dropoff_longitude", "dropoff_latitude", "trip_duration"]
    for column in numeric:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    def reject(mask, reason):
        nonlocal reasons
        reasons.loc[mask & reasons.eq("")] = reason

    missing = frame[list(EXPECTED)].isna().any(axis=1)
    reject(missing, "missing_or_unparseable_value")
    reject(frame["id"].astype("string").str.strip().eq("").fillna(True), "missing_trip_id")
    reject(~frame["vendor_id"].isin([1, 2]), "unknown_vendor")
    reject(~frame["passenger_count"].between(1, 6), "passenger_count_out_of_range")
    reject(~frame["trip_duration"].between(60, 86400), "duration_out_of_range")

    coord_ok = (
        frame["pickup_longitude"].between(BOUNDS["min_lon"], BOUNDS["max_lon"])
        & frame["dropoff_longitude"].between(BOUNDS["min_lon"], BOUNDS["max_lon"])
        & frame["pickup_latitude"].between(BOUNDS["min_lat"], BOUNDS["max_lat"])
        & frame["dropoff_latitude"].between(BOUNDS["min_lat"], BOUNDS["max_lat"])
    )
    reject(~coord_ok, "coordinates_outside_nyc_sanity_bounds")
    timestamp_seconds = (frame["dropoff_datetime"] - frame["pickup_datetime"]).dt.total_seconds()
    reject(timestamp_seconds.le(0), "non_positive_timestamp_interval")
    reject((timestamp_seconds - frame["trip_duration"]).abs().gt(300), "duration_timestamp_mismatch")
    frame["store_and_fwd_flag"] = frame["store_and_fwd_flag"].astype("string").str.strip().str.upper()
    reject(~frame["store_and_fwd_flag"].isin(["Y", "N"]), "invalid_store_and_fwd_flag")

    distance = haversine_km(frame["pickup_latitude"].to_numpy(dtype=float),
                            frame["pickup_longitude"].to_numpy(dtype=float),
                            frame["dropoff_latitude"].to_numpy(dtype=float),
                            frame["dropoff_longitude"].to_numpy(dtype=float))
    frame["trip_distance_km"] = distance
    reject((frame["trip_distance_km"] <= 0.02) | (frame["trip_distance_km"] > 100), "distance_outlier")
    speed = frame["trip_distance_km"] / (frame["trip_duration"] / 3600)
    reject(speed.gt(120), "average_speed_over_120_kmh")

    rejected = [{"trip_id": str(tid) if pd.notna(tid) else "", "reason": reason}
                for tid, reason in zip(frame.loc[reasons.ne(""), "id"], reasons[reasons.ne("")])]
    valid = frame.loc[reasons.eq("")].copy()
    if valid.empty:
        return [], rejected

    valid["pickup_date"] = valid["pickup_datetime"].dt.strftime("%Y-%m-%d")
    valid["pickup_hour"] = valid["pickup_datetime"].dt.hour
    valid["pickup_weekday"] = valid["pickup_datetime"].dt.weekday
    valid["pickup_datetime"] = valid["pickup_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    valid["dropoff_datetime"] = valid["dropoff_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    valid["average_speed_kmh"] = speed.loc[valid.index].round(2)
    valid["trip_distance_km"] = valid["trip_distance_km"].round(4)
    valid["fare_per_km"] = None  # Source dataset has no fare field.
    columns = ["id", "vendor_id", "pickup_datetime", "dropoff_datetime", "pickup_date",
               "pickup_hour", "pickup_weekday", "passenger_count", "pickup_longitude",
               "pickup_latitude", "dropoff_longitude", "dropoff_latitude", "store_and_fwd_flag",
               "trip_duration", "trip_distance_km", "average_speed_kmh", "fare_per_km"]
    output = valid[columns].rename(columns={"id": "trip_id", "trip_duration": "trip_duration_seconds"})
    return list(output.itertuples(index=False, name=None)), rejected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to train.csv or train.zip")
    parser.add_argument("--chunk-size", type=int, default=25000)
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    source = Path(args.input).expanduser().resolve()
    log_path = ROOT / "data" / "excluded_records.csv"
    (ROOT / "data").mkdir(exist_ok=True)
    if not source.exists():
        raise SystemExit(f"Input file not found: {source}")
    if args.chunk_size < 1:
        raise SystemExit("--chunk-size must be positive")

    initialize_database()
    # Bulk loading is substantially faster without maintaining secondary indexes per row.
    index_names = ["idx_trips_pickup_datetime", "idx_trips_pickup_date", "idx_trips_pickup_hour",
                   "idx_trips_vendor", "idx_trips_duration", "idx_trips_distance", "idx_trips_pickup_grid"]
    with get_connection() as conn:
        for index_name in index_names:
            conn.execute(f"DROP INDEX IF EXISTS {index_name}")
    if args.reset:
        with get_connection() as conn:
            conn.execute("DELETE FROM trips")
            conn.execute("DELETE FROM vendors")
        if log_path.exists():
            log_path.unlink()

    archive = zipfile.ZipFile(source) if source.suffix.lower() == ".zip" else None
    csv_name = next((n for n in archive.namelist() if n.lower().endswith(".csv")), None) if archive else None
    if archive and not csv_name:
        raise SystemExit("ZIP archive does not contain a CSV file")
    stream = archive.open(csv_name) if archive else source
    counts = {"read": 0, "inserted": 0, "excluded": 0}
    write_header = not log_path.exists()
    try:
        for chunk in pd.read_csv(stream, chunksize=args.chunk_size):
            missing = EXPECTED - set(chunk.columns)
            if missing:
                raise SystemExit(f"Dataset is missing required columns: {sorted(missing)}")
            rows, rejected = clean_chunk(chunk)
            counts["read"] += len(chunk)
            counts["excluded"] += len(rejected)
            write_header = write_rejections(log_path, rejected, write_header)
            if not rows:
                continue

            # Check IDs against the database and within this chunk before insertion.
            ids = [str(row[0]) for row in rows]
            existing = set()
            with get_connection() as conn:
                for offset in range(0, len(ids), 800):
                    batch = ids[offset:offset + 800]
                    marks = ",".join("?" for _ in batch)
                    existing.update(r[0] for r in conn.execute(
                        f"SELECT trip_id FROM trips WHERE trip_id IN ({marks})", batch))
            seen, unique = set(), []
            for row in rows:
                trip_id = str(row[0])
                if trip_id in existing or trip_id in seen:
                    rejected.append({"trip_id": trip_id, "reason": "duplicate_trip_id"})
                    counts["excluded"] += 1
                else:
                    seen.add(trip_id)
                    unique.append(row)
            if rejected and len(rejected) > 0:
                # The first write above handled ordinary validation rejects; append duplicate rows only.
                duplicate_rows = [r for r in rejected if r["reason"] == "duplicate_trip_id"]
                write_header = write_rejections(log_path, duplicate_rows, write_header)
            if unique:
                with get_connection() as conn:
                    conn.executemany("INSERT OR IGNORE INTO vendors(vendor_id,vendor_name) VALUES(?,?)",
                                     [(1, "Creative Mobile Technologies"), (2, "VeriFone Inc.")])
                    conn.executemany(INSERT_SQL, unique)
                counts["inserted"] += len(unique)
        print("Processing complete:", counts)
        print("Excluded-record log:", log_path if log_path.exists() else "No records excluded")
    finally:
        # Restore query indexes even if ingestion stops part-way through.
        with get_connection() as conn:
            for statement in INDEX_DDL:
                conn.execute(statement)
        if archive:
            archive.close()


if __name__ == "__main__":
    main()
