#!/usr/bin/env python3
"""Build the evidence calendar and render stage views for all 120 relationships."""
import argparse
import calendar
import json
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
JST = timezone(timedelta(hours=9))
LAUNCH = date(2020, 9, 30)
DIMENSIONS = ["K 关键作用", "C 独立线", "S 归因", "T 剧情时期", "B 功能",
              "情感表达", "信任／袒露", "主动投入", "关系定位"]

def load(path):
    return json.loads(path.read_text())

def local_day(milliseconds):
    return datetime.fromtimestamp(milliseconds / 1000, JST).date()

def date_for_reference(source, ref, corpus, events, cards):
    path = Path(source["path"])
    family = path.parts[1]
    name = path.name
    if family == "main" and re.search(r"_(01)_\d+ ", name):
        return LAUNCH, "开服主线"
    if family == "event" and name[:3].isdigit():
        event = events.get(int(name[:3]))
        if event:
            return local_day(event["aggregateAt"]), "活动结算日作为整篇可读的保守日期"
    if family == "card" and name[:4].isdigit():
        release = cards.get(int(name[:4]))
        if release is not None:
            return local_day(release), "卡片实装日"
    if family == "area":
        lines = (corpus / path).read_text().splitlines()
        headers = [(i, ln.split(":", 1)[1]) for i, ln in enumerate(lines, 1)
                   if re.match(r"^\d+ \d+:areatalk_", ln)]
        if not headers:
            return None, "区域对话未定位资源ID"
        in_window = [(i, key) for i, key in headers if ref["start_line"] < i <= ref["end_line"]]
        first = next((h for h in reversed(headers) if h[0] <= ref["start_line"]), None)
        keys = ([first] if first else []) + in_window
        dates = []
        for _, key in keys:
            event_file = re.fullmatch(r"talk_event_(\d+)\.txt", name)
            month = re.search(r"areatalk_monthly(\d{2})(\d{2})", key)
            anniversary = re.search(r"areatalk_(\d)(?:st|nd|rd|th)aniv_", key)
            if month:
                y, m = 2000 + int(month[1]), int(month[2])
                if not 1 <= m <= 12:
                    return None, "月度区域对话月份待核"
                dates.append((date(y, m, calendar.monthrange(y, m)[1]), "月度区域对话按月末计"))
            elif anniversary:
                dates.append((date(2020 + int(anniversary[1]), 9, 30), "周年区域对话资源"))
            elif event_file and key.startswith("areatalk_ev_") and int(event_file[1]) in events:
                event = events[int(event_file[1])]
                dates.append((local_day(event["aggregateAt"]), "活动区域对话按结算日计"))
            else:
                return None, "区域对话的公开日未定位"
        if dates:
            return max(dates)
    return None, "公开日未定位"

def build(baseline, latest, music, corpus, events, cards):
    reviews = {(r["pair_id"], r["through"]): r for r in load(ROOT/"historical-review.json")["reviews"]}
    refs = {}
    for key, ref in baseline["audit_refs"].items():
        source = baseline["source_catalog"][ref["source_id"]]
        day, reason = date_for_reference(source, ref, corpus, events, cards)
        refs[key] = {"date": day.isoformat() if day else None, "basis": reason,
                     "title": Path(source["path"]).stem,
                     "url": source["url"] + "#L" + str(ref["start_line"])}
    result = []
    for r in baseline["records"]:
        j = r["refinement_judgment"]
        ids = r["audit"]["growth_dimension_refs"] + r["audit"]["emotion_dimension_refs"]
        # Current quarter-grade notes summarize whole dimensions. Until those references
        # can be assigned to individual subgrades, require the entire metric's list.
        fine = [j["growth_subgrades"][0], 0, j["growth_subgrades"][1], 0, 0] + j["emotion_subgrades"]
        supports = [list(dict.fromkeys(dimension + (j["growth_refs" if i < 5 else "emotion_refs"] if fine[i] else [])))
                    for i, dimension in enumerate(ids)]
        scores = r["refined"]["growth_vector"] + r["refined"]["emotion_vector"]
        relevant = sorted({key for group in supports for key in group})
        checkpoints = []
        for cut in music[:-1]:
            through = cut["through"]
            grades = [grade if all(refs[key]["date"] and refs[key]["date"] <= through for key in evidence)
                      else None for grade, evidence in zip(scores, supports)]
            review = reviews.get((r["pair_id"], through))
            if review:
                assert all(refs[key]["date"] and refs[key]["date"] <= through for key in review["refs"]), review
                grades = review["grades"]
            g, e = grades[:5], grades[5:]
            if None not in g:
                k, c, s, t, b = g
                grow = 50*k/4 + 15*c/10 + 20*s/4 + 10*t/3 + 5*b/4
            else:
                grow = None
            emotion = sum(e)*100/16 if None not in e else None
            dated = [key for key in relevant if refs[key]["date"] and refs[key]["date"] <= through]
            checkpoints.append({"grades": grades, "growth": grow, "emotion": emotion,
                                "eligible_refs": review["refs"] if review else dated,
                                "rationale": review["rationale"] if review else None})
        current = latest[r["pair_id"]]["refined"]
        checkpoints.append({"grades":current["growth_vector"] + current["emotion_vector"],
                            "growth":current["growth_index_raw"],"emotion":current["emotion_index_raw"],
                            "combined_relative":current["combined_index"],"rank":current["combined_rank"]})
        result.append({key:r[key] for key in ("pair_id","oc","vs","unit")} |
                      {"checkpoints":checkpoints,"date_unresolved":[key for key in relevant if refs[key]["date"] is None]})
    return {"checkpoints": [{"label":x["label"],"through":x["through"]} for x in music],
            "dimensions": DIMENSIONS, "records": result, "refs": refs, "music": music}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "latest", "music", "corpus", "event-dates", "card-dates"):
        parser.add_argument("--"+name, required=True, type=Path)
    args = parser.parse_args()
    baseline = load(args.baseline)
    latest = {r["pair_id"]:r for r in load(args.latest)["records"]}
    events = {r["id"]:r for r in load(args.event_dates)}
    cards = {int(k):v for k,v in load(args.card_dates).items()}
    data = build(baseline,latest,load(args.music),args.corpus,events,cards)
    serialized = json.dumps(data,ensure_ascii=False,separators=(",",":"))
    (ROOT/"timeline-data.json").write_text(serialized+"\n")
    (ROOT/"index.html").write_text((ROOT/"index.template.html").read_text().replace("__TIMELINE_DATA__",serialized.replace("<","\\u003c")))
    for i,c in enumerate(data["checkpoints"]):
        count=Counter((r["checkpoints"][i]["growth"] is not None,r["checkpoints"][i]["emotion"] is not None) for r in data["records"])
        print(c,dict(count))
