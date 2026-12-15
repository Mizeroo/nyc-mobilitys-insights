# Architecture and design notes

```mermaid
flowchart LR
  A[train.zip / train.csv] --> B[Chunked pandas ETL]
  B --> C[Validation + feature engineering]
  C --> D[(SQLite relational database)]
  D --> E[Flask REST API]
  E --> F[HTML / CSS / JavaScript dashboard]
  F --> G[Chart.js charts]
  F --> H[Leaflet pickup map]
```

## Data model

`vendors` is a small dimension table keyed by `vendor_id`. `trips` stores one row per trip and references the vendor. The trip ID is the primary key. Indexes support common filtering and ordering by pickup time/date, vendor, duration, distance, and pickup grid coordinates.

## Processing assumptions

- The expected source is the NYC TLC Kaggle 2016 trip-level training CSV with the 11 documented fields.
- Timestamps are parsed as local-naive source timestamps; the source does not include a timezone field.
- A broad NYC bounding box is used to catch obviously misplaced coordinates, not to classify official taxi zones.
- Passenger counts outside 1–6, durations outside 1 second–24 hours (with the implemented lower threshold of 60 seconds), inconsistent timestamp intervals, implausible coordinate pairs, very short/long straight-line distances, and calculated speeds above 120 km/h are excluded and logged. Review these thresholds for a production pipeline.
- Haversine distance is straight-line distance, not road-network distance. Average speed is therefore a straight-line estimate.
- Fare per kilometre is retained as a nullable schema field but is not populated because this dataset has no fare amount.

## Manual algorithm

The ETL implements the Haversine great-circle distance formula directly using trigonometric operations rather than a geospatial package. For each trip it takes constant time and constant extra space: **O(1) time, O(1) space**. For N trips the feature calculation is O(N) total.
