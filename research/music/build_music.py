#!/usr/bin/env python3
"""Build an offline team/VS song explorer from a pinned JP master snapshot."""
import argparse
import json
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHANGHAI = timezone(timedelta(hours=8))
UNITS = {
    "light_sound": "Leo/need",
    "idol": "MORE MORE JUMP！",
    "street": "Vivid BAD SQUAD",
    "theme_park": "Wonderlands×Showtime",
    "school_refusal": "25时，在Nightcord。",
}
SINGERS = {
    21: ("初音未来", "#33CCBB"), 22: ("镜音铃", "#FFCC11"),
    23: ("镜音连", "#FFEE11"), 24: ("巡音流歌", "#FFBBCC"),
    25: ("MEIKO", "#DD4444"), 26: ("KAITO", "#3366CC"),
}
# The first two launch tracks carry an old placeholder publishing timestamp.
JP_LAUNCH = date(2020, 9, 30)

def build(master: Path, through: date, source_commit: str):
    def read(name):
        return json.loads((master / (name + ".json")).read_text())

    songs = {song["id"]: song for song in read("musics")}
    units = {char["id"]: char["unit"] for char in read("gameCharacters")}
    cutoff = int(datetime.combine(through + timedelta(days=1), time.min, SHANGHAI).timestamp() * 1000)
    inactive = {
        row["musicId"] for row in read("limitedTimeMusics")
        if not row["startAt"] < cutoff <= row["endAt"] + 1
    }

    tracks = {}
    audit = Counter()
    for vocal in read("musicVocals"):
        if vocal["musicVocalType"] != "sekai":
            continue
        song = songs.get(vocal["musicId"])
        if song is None or song["publishedAt"] >= cutoff or song["id"] in inactive:
            audit["excluded_unavailable_versions"] += 1
            continue

        members = {char["characterId"] for char in vocal["characters"] if char["characterType"] == "game_character"}
        teams = {units[member] for member in members if units[member] in UNITS}
        if len(teams) != 1:
            audit["excluded_cross_or_no_teams_versions"] += 1
            continue

        unit, = teams
        key = (unit, song["id"])
        published = datetime.fromtimestamp(song["publishedAt"] / 1000, SHANGHAI).date()
        track = tracks.setdefault(key, {
            "unit": unit, "id": song["id"], "title": song["title"],
            "published": max(published, JP_LAUNCH).isoformat(),
            "commissioned": song["isNewlyWrittenMusic"],
            "singers": set(), "versions": [],
        })
        track["singers"].update(members & SINGERS.keys())
        track["versions"].append(vocal["id"])

    for track in tracks.values():
        track["singers"] = sorted(track["singers"])
        track["versions"].sort()
    return {
        "as_of": through.isoformat(), "source_commit": source_commit,
        "source_url": f"https://github.com/Team-Haruki/haruki-sekai-master/tree/{source_commit}/master",
        "units": UNITS, "singers": SINGERS, "audit": dict(audit),
        "tracks": sorted(tracks.values(), key=lambda track: (track["published"], track["id"], track["unit"]), reverse=True),
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master-dir", type=Path, required=True)
    parser.add_argument("--through", type=date.fromisoformat, required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    data = build(args.master_dir, args.through, args.source_commit)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (ROOT / "music-data.json").write_text(payload + "\n")
    template = (ROOT / "index.template.html").read_text()
    (ROOT / "index.html").write_text(template.replace("__MUSIC_DATA__", payload.replace("<", "\\u003c")))
    for unit, label in UNITS.items():
        tracks = [track for track in data["tracks"] if track["unit"] == unit]
        counts = Counter(singer for track in tracks for singer in track["singers"])
        print(label, len(tracks), sum(bool(track["singers"]) for track in tracks), dict(sorted(counts.items())))
