import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from process_data import haversine_km, clean_chunk

def test_haversine_zero_distance():
    assert float(haversine_km(np.array([40.7]), np.array([-74.0]), np.array([40.7]), np.array([-74.0]))[0]) == 0

def test_haversine_manhattan_scale():
    distance = haversine_km(np.array([40.7128]), np.array([-74.0060]), np.array([40.7580]), np.array([-73.9855]))[0]
    assert 5.0 < distance < 6.0

def test_clean_chunk_rejects_bad_passenger_and_keeps_valid_trip():
    import pandas as pd
    frame = pd.DataFrame([
        {"id":"good", "vendor_id":1, "pickup_datetime":"2016-03-14 17:24:55", "dropoff_datetime":"2016-03-14 17:32:30", "passenger_count":1, "pickup_longitude":-73.982155, "pickup_latitude":40.767937, "dropoff_longitude":-73.964630, "dropoff_latitude":40.765602, "store_and_fwd_flag":"N", "trip_duration":455},
        {"id":"bad", "vendor_id":1, "pickup_datetime":"2016-03-14 17:24:55", "dropoff_datetime":"2016-03-14 17:32:30", "passenger_count":0, "pickup_longitude":-73.982155, "pickup_latitude":40.767937, "dropoff_longitude":-73.964630, "dropoff_latitude":40.765602, "store_and_fwd_flag":"N", "trip_duration":455},
    ])
    rows, rejected = clean_chunk(frame)
    assert len(rows) == 1
    assert rows[0][0] == "good"
    assert rejected == [{"trip_id":"bad", "reason":"passenger_count_out_of_range"}]
