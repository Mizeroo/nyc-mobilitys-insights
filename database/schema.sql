PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS vendors (vendor_id INTEGER PRIMARY KEY, vendor_name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trips (
 trip_id TEXT PRIMARY KEY, vendor_id INTEGER NOT NULL REFERENCES vendors(vendor_id),
 pickup_datetime TEXT NOT NULL, dropoff_datetime TEXT NOT NULL, pickup_date TEXT NOT NULL,
 pickup_hour INTEGER NOT NULL CHECK(pickup_hour BETWEEN 0 AND 23),
 pickup_weekday INTEGER NOT NULL CHECK(pickup_weekday BETWEEN 0 AND 6),
 passenger_count INTEGER NOT NULL CHECK(passenger_count >= 0),
 pickup_longitude REAL NOT NULL, pickup_latitude REAL NOT NULL,
 dropoff_longitude REAL NOT NULL, dropoff_latitude REAL NOT NULL,
 store_and_fwd_flag TEXT NOT NULL CHECK(store_and_fwd_flag IN ('Y','N')),
 trip_duration_seconds INTEGER NOT NULL CHECK(trip_duration_seconds > 0),
 trip_distance_km REAL NOT NULL CHECK(trip_distance_km >= 0),
 average_speed_kmh REAL, fare_per_km REAL, inserted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_trips_pickup_datetime ON trips(pickup_datetime);
CREATE INDEX IF NOT EXISTS idx_trips_pickup_date ON trips(pickup_date);
CREATE INDEX IF NOT EXISTS idx_trips_pickup_hour ON trips(pickup_hour);
CREATE INDEX IF NOT EXISTS idx_trips_vendor ON trips(vendor_id);
CREATE INDEX IF NOT EXISTS idx_trips_duration ON trips(trip_duration_seconds);
CREATE INDEX IF NOT EXISTS idx_trips_distance ON trips(trip_distance_km);
CREATE INDEX IF NOT EXISTS idx_trips_pickup_grid ON trips(pickup_latitude,pickup_longitude);
