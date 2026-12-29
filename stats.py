"""Record deltas of public package counts in Vietnam local time."""
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

def collect():
    counts = {}
    page = 1
    while True:
        url = f"https://api.github.com/repos/MarcusTr98/giao-viec-nhanh/releases?per_page=100&page={page}"
        request = urllib.request.Request(url)
        if os.getenv("GH_TOKEN"):
            request.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
        with urllib.request.urlopen(request, timeout=30) as response:
            releases = json.load(response)
        for release in releases:
            if not release["draft"]:
                for asset in release["assets"]:
                    if asset["name"] in {"GiaoViecNhanh-V3.zip", "GiaoViecNhanh-V3-Mac.zip", "GiaoViecNhanh-V3-Windows.zip", "GiaoViecNhanh-Setup.exe", "GiaoViecNhanh-V2.zip", "GiaoViecNhanh-V2-Windows.zip", "GiaoViecNhanh-V2-Mac.zip"} and asset["state"] == "uploaded":
                        counts[str(asset["id"])] = asset["download_count"]
        if len(releases) < 100:
            break
        page += 1
    if not counts:
        raise ValueError("No public installer found")
    return counts

def update(data, counts, now):
    old = data.setdefault("counts", {})
    days = data.setdefault("daily", {})
    day = now.date().isoformat()
    # Keep retired assets in the lifetime total. Do not attribute historical
    # downloads to the first observation day.
    days.setdefault(day, 0)
    initial = not old
    for key, value in counts.items():
        previous = old.get(key, 0)
        if not initial:
            days[day] += max(0, value - previous)
        old[key] = max(previous, value)
    data["total"] = sum(old.values())
    data["updated"] = now.isoformat(timespec="minutes")
    return data

if __name__ == "__main__":
    path = Path("stats.json")
    data = json.loads(path.read_text()) if path.exists() else {}
    counts = collect()
    now = datetime.now(timezone(timedelta(hours=7)))
    path.write_text(json.dumps(update(data, counts, now), indent=2) + "\n")
