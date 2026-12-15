# Initial findings from the supplied 2016 training dataset

These figures were calculated from the uploaded `train.zip` using this project's cleaning rules. They describe the retained records, not all NYC taxi journeys or current mobility conditions.

## Processing summary

| Measure | Result |
|---|---:|
| Raw records read | 1,458,644 |
| Records inserted | 1,444,407 |
| Records excluded | 14,237 |
| Retained share | 99.02% |
| Average recorded duration | 15.97 minutes |
| Average estimated straight-line distance | 3.46 km |
| Average estimated straight-line speed | 14.43 km/h |

The excluded-record CSV records one primary reason per rejected row. Rules are project assumptions; changing them will change the retained sample and all results below.

## Finding 1 — evening demand is highest

The strongest hourly pickup volume occurs in the 18:00 hour, with 89,816 trips. The 19:00 hour is close behind at 89,539 trips. This suggests a strong early-evening demand period in this sample. It does not by itself establish why demand is higher.

## Finding 2 — Friday has the largest weekday volume

Friday (weekday index 4, where Monday is 0) has 221,350 trips, followed by Saturday with 218,748. Monday has the lowest count at 185,556. This points to a different demand profile toward the end of the week; the dashboard can be used to compare the shape of hourly activity across days.

## Finding 3 — the highest-volume month is March

March 2016 has 253,808 retained trips, the highest monthly total in this dataset. January has 227,413, the lowest of the six months. The average recorded trip duration also rises from 15.15 minutes in January to 16.97 minutes in June. This is a descriptive difference only; weather, traffic, and other explanatory variables are not included in this file.

## Spatial note

The busiest rounded pickup grid cell is approximately 40.76 latitude, -73.97 longitude, with 89,704 pickups. The map uses rounded coordinate cells, not official TLC taxi zones. Do not interpret a grid cell as a named neighbourhood without a separate geographic boundary dataset.

## Vendor comparison note

Vendor 2 has 772,888 retained trips and a mean duration of 17.72 minutes; vendor 1 has 671,519 trips and a mean duration of 13.95 minutes. This is a comparison of records attributed to the two vendor IDs, not evidence that one vendor is faster or provides better service. Differences in trip mix and coverage may explain the averages.

## Limitations

- The source is a 2016 trip-level training sample, not a live or complete citywide feed.
- The file does not include fares, tips, payment type, official taxi-zone IDs, or road-network distance.
- Distance and speed are calculated from straight-line coordinate distance and should be treated as estimates.
- The cleaning thresholds are documented assumptions and should be reviewed before using results for operational decisions.
