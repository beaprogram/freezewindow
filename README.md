# FreezeWindow

![Verified browser walkthrough](docs/walkthrough.png)

A reproducible analysis of when daily air temperatures cross the freezing point at Halifax Stanfield and Shearwater RCS. The dashboard compares the same local dates across stations and shows how the result changes when the threshold moves away from 0 °C.

## Open the live dashboard

[Open FreezeWindow](https://beaprogram.github.io/freezewindow/) to compare temperatures across thresholds and download the analysis. The site is generated from the versioned station snapshot.

## Run the analysis and dashboard

Requires Python 3.11 or later.

```sh
python3 -m unittest -v
python3 analyze.py
python3 -m http.server 8765 --bind 127.0.0.1 --directory site
```

Open [the dashboard](http://127.0.0.1:8765), switch between the 0 °C, 1 °C and 2 °C thresholds, and download the aggregate CSV. The checked-in site also opens directly from disk.

## Main finding

At 0 °C the stations agreed on the threshold classification on 920 of 1,152 comparable days across eight November–March winters, out of 1,210 expected dates. Halifax Stanfield had 604 crossings and Shearwater 618, while classifications differed on 232 individual days. Similar counts can therefore mask a different set of dates. Air-temperature extrema alone cannot establish road ice or the time and number of temperature crossings.

## Provenance and quality checks

The [snapshot manifest](data/manifest.json) identifies every source query, SHA-256 checksum, station and row count. `python3 freeze.py` refreshes the snapshot using the public API. The pipeline rejects partial pages, duplicate dates and station identity mismatches. SQLite generates a complete calendar and excludes missing, inconsistent or flagged extrema before comparing the stations. A strict crossing requires the minimum below and maximum above the selected bounds.

Data from Environment and Climate Change Canada, [MSC GeoMet Daily Observations](https://api.weather.gc.ca/collections/climate-daily?f=html), reused under the [ECCC Data Services End-use Licence](https://eccc-msc.github.io/open-data/licence/readme_en/).
