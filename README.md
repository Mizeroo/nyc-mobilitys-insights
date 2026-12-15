# NYC Mobility Insights

An end-to-end urban mobility analytics application built around the raw 2016 NYC Taxi Trip training dataset. It includes a chunked data pipeline, SQLite relational storage, Flask REST API, and interactive browser dashboard.

> **Dataset limitation:** This training dataset contains trip timestamps, coordinates, passenger count, vendor, storage flag, and trip duration. It does **not** contain fare, tip, payment type, or an official road distance. The application estimates straight-line distance from coordinates and does not invent financial metrics.

## Verified run on the supplied archive

The included pipeline was run against the uploaded raw archive: **1,458,644 rows read, 1,444,407 inserted, and 14,237 excluded** under the documented validation rules. Processing completed in approximately 35 seconds in the build environment with a 50,000-row chunk size. See [`docs/observed-insights.md`](docs/observed-insights.md) for descriptive findings from the retained data. Your results may differ if you change cleaning rules or use a different file version.

## Features

- Chunked CSV/ZIP ingestion for large raw files.
- Data validation and excluded-record audit log (`data/excluded_records.csv`).
- Derived pickup hour, weekday, Haversine distance, and straight-line average speed.
- SQLite schema with vendor dimension, trip fact table, integrity constraints, and indexes.
- Flask API for KPIs, hourly/weekday/monthly trends, vendor comparison, pickup hotspots, and paginated trip records.
- Responsive dashboard with filters, Chart.js visualizations, Leaflet pickup map, and sortable trip explorer.

## Requirements

- Python 3.10 or newer
- A modern browser
- The supplied `train.zip` or extracted `train.csv`

## Setup (Windows PowerShell)

```powershell
# 1. Create and activate a virtual environment
py -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install backend dependencies
pip install -r backend/requirements.txt

# 3. Copy the raw dataset into the project root (or use its absolute path)
#    Example: .\train.zip

# 4. Process raw data and build the SQLite database
python backend/scripts/process_data.py --input .\train.zip

# 5. Start the API in terminal 1
$env:PYTHONPATH="backend"
python -m app
```

## Setup (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/scripts/process_data.py --input ./train.zip
PYTHONPATH=backend python -m app
```

If the data is already extracted, pass `--input ./train.csv`. To rebuild the database from scratch, add `--reset`. Processing is chunked; adjust memory use with `--chunk-size 10000`.

## Start the frontend

Open a second terminal from the project root and serve the `frontend` directory. For example:

```bash
python -m http.server 5500 --directory frontend
```

Then open <http://127.0.0.1:5500>. The API runs at <http://127.0.0.1:5000>. The frontend uses CDN-hosted Chart.js, Leaflet, and OpenStreetMap tiles, so an internet connection is required for charts/maps libraries and map tiles.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | API health check |
| GET | `/api/overview` | Summary KPIs |
| GET | `/api/trends/hourly` | Trips by pickup hour |
| GET | `/api/trends/weekday` | Trips by weekday (Monday = 0) |
| GET | `/api/trends/monthly` | Monthly trip counts and mean duration |
| GET | `/api/vendors` | Vendor-level volume and averages |
| GET | `/api/hotspots?limit=25` | Top rounded pickup-coordinate grid cells |
| GET | `/api/trips?page=1&per_page=25&sort=trip_distance_km&direction=desc` | Paginated trip records |

Dashboard filters supported by analytical endpoints: `start_date`, `end_date`, `vendor_id`, `min_distance`, `max_distance`, `min_duration`, `max_duration`, and `passenger_count`. Dates use `YYYY-MM-DD`.

## Data cleaning rules

The pipeline excludes missing/unparseable required values, missing IDs, unknown vendors, passenger counts outside 1–6, trip durations under 60 seconds or over 24 hours, coordinates outside a broad NYC sanity box, non-positive timestamp intervals, timestamp/duration mismatches greater than five minutes, straight-line distances at or below 20 metres or above 100 km, calculated speeds above 120 km/h, and invalid storage flags. Each excluded row is logged with its trip ID and reason. These are transparent project assumptions, not official TLC rules; revisit them before production use. Duplicate IDs are protected by the primary key and `INSERT OR IGNORE`.

## Derived features

- `trip_distance_km`: Haversine straight-line distance between pickup and drop-off coordinates.
- `average_speed_kmh`: straight-line distance divided by recorded duration.
- `pickup_hour`, `pickup_weekday`, `pickup_date`: derived from pickup timestamp.

`fare_per_km` exists as a nullable extension field only; it remains empty because fare is absent from this dataset.

## Tests

```bash
# from project root, with virtual environment activated
PYTHONPATH=backend pytest backend/tests -q
```

## Project structure

```text
nyc-mobility-insights/
├── backend/
│   ├── app/                 # Flask API and SQL analytics
│   ├── scripts/             # Raw-data ETL
│   ├── tests/               # Unit and API tests
│   └── requirements.txt
├── database/schema.sql      # Relational schema and indexes
├── frontend/                # Dashboard UI, charts, and map
├── docs/                    # Architecture, findings, and insight template
└── data/                    # Generated database and audit log (gitignored)
```

## Limitations and next steps

This dataset is a sample of NYC taxi trips from 2016, not a complete real-time mobility feed. Coordinates are rounded into approximate pickup grid cells; these are not official taxi zones. Straight-line distance underestimates actual road travel. Potential next steps include PostGIS, official taxi-zone boundary joins, a PostgreSQL deployment profile, automated ETL tests against representative CSV fixtures, and a deployment pipeline.
