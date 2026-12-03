"""Build a small, checksummed snapshot from ECCC GeoMet daily observations."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).parent
SOURCE = "https://api.weather.gc.ca/collections/climate-daily/items"
STATIONS = {"8202251": "Halifax Stanfield", "8205092": "Shearwater"}
YEARS = range(2018, 2027)


def compile_snapshot(loader, root=ROOT):
    observations = {}
    files = []
    for station in STATIONS:
        for year in YEARS:
            url = f"{SOURCE}?CLIMATE_IDENTIFIER={station}&LOCAL_YEAR={year}&limit=400&sortby=LOCAL_DATE"
            raw = loader(station, year, url)
            payload = json.loads(raw)
            features = payload["features"]
            if payload.get("numberMatched") != len(features) or any(link.get("rel") == "next" for link in payload["links"]):
                raise ValueError(f"Incomplete source response for {station} {year}")
            files.append({"url": url, "rows": len(features), "sha256": sha256(raw).hexdigest()})
            for row in features:
                p = row["properties"]
                day = p["LOCAL_DATE"][:10]
                if p["CLIMATE_IDENTIFIER"] != station or int(day[:4]) != year or (station, day) in observations:
                    raise ValueError(f"Invalid source identity for {station} {day}")
                observations[station, day] = [p["MIN_TEMPERATURE"], p["MAX_TEMPERATURE"],
                                              p["MIN_TEMPERATURE_FLAG"], p["MAX_TEMPERATURE_FLAG"]]

    csv_path = root / "data" / "daily.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as out:
        csv_out = csv.writer(out, lineterminator="\n")
        csv_out.writerow(["station", "date", "low", "high", "low_flag", "high_flag"])
        for (station, day), values in sorted(observations.items()):
            csv_out.writerow([station, day, *values])
    summary = {"source": "Environment and Climate Change Canada, MSC GeoMet Daily Observations",
               "licence": "https://eccc-msc.github.io/open-data/licence/readme_en/",
               "download_recorded_utc": datetime.now(timezone.utc).date().isoformat(),
               "station_names": STATIONS, "files": files, "rows": len(observations), "csv_sha256": sha256(csv_path.read_bytes()).hexdigest()}
    (root / "data" / "manifest.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path)
    args = parser.parse_args()

    def read(station, year, url):
        if args.raw_dir:
            return (args.raw_dir / f"{station}-{year}.json").read_bytes()
        with urlopen(url, timeout=30) as response:
            return response.read()

    compile_snapshot(read)
