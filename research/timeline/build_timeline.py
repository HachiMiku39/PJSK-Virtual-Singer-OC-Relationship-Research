#!/usr/bin/env python3
"""Build the evidence calendar and render stage views for all 120 relationships."""
import argparse
import calendar
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
from urllib.parse import quote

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

STORY_REVISION = "aa934ac00875eae6e89066292fe96c8bd9abb283"
METRICS = ("growth", "emotion")
GROUP_SCORE_KEYS = ("growth_relative", "emotion_relative", "combined_relative")
GRADE_LIMITS = (4, 10, 4, 3, 4, 4, 4, 4, 4)
STARTING_GRADES = [0] * len(DIMENSIONS)


def ordered_unique(items):
    return list(dict.fromkeys(items))


def audit_sources(dataset, corpus, events, cards, known=None):
    refs = {}
    for key, ref in dataset["audit_refs"].items():
        source = dataset["source_catalog"][ref["source_id"]]
        path = Path(source["path"])
        if known is not None and key in known:
            # Existing audit IDs retain the public date. The URL uses the actual
            # source revision and window stored by the current audit.
            day, reason = known[key]["date"], known[key]["basis"]
        elif (corpus / path).is_file():
            discovered, reason = date_for_reference(source, ref, corpus, events, cards)
            day = discovered.isoformat() if discovered else None
        else:
            day, reason = None, "当前语料快照，未用于历史截点"
        refs[key] = {
            "date": day,
            "basis": reason,
            "title": path.stem,
            "url": source["url"] + f"#L{ref['start_line']}-L{ref['end_line']}",
        }
    return refs


def additional_sources(corpus, events, cards):
    refs = {}
    for key, item in load(ROOT / "historical-sources.json").items():
        path = item["path"]
        start, end = item["segment_start"], item["segment_end"]
        window = {"start_line": start, "end_line": end}
        day, reason = date_for_reference({"path": path}, window, corpus, events, cards)
        assert day and day.isoformat() == item["date"], (key, day)
        assert end <= len((corpus / path).read_text().splitlines()), key
        refs[key] = {
            "date": day.isoformat(), "basis": reason, "title": Path(path).stem,
            "url": f"https://github.com/ci-ke/ProjectSekai-story/blob/{STORY_REVISION}/{quote(path)}#L{start}-L{end}",
        }
    return refs


def read_milestones():
    notes = defaultdict(list)
    for r in load(ROOT / "historical-review.json")["reviews"]:
        notes[r["pair_id"], r["through"]].append((r["grades"][:5], r["grades"][5:], r["refs"], r["rationale"]))
    with (ROOT / "historical-milestones.tsv").open() as file:
        for r in csv.DictReader(file, delimiter="\t"):
            phase = int(r["phase"])
            assert 1 <= phase <= 6, r
            pair = r["pair"]
            through = date(2020 + phase, 9, 30).isoformat()
            refs = [k if k.startswith(("OC", "H")) else f"{pair}_{k}" for k in r["refs"].split(",")]
            groups = [list(map(float, r[name].split(","))) if r[name] else [] for name in METRICS]
            for grades, limits in zip(groups, (GRADE_LIMITS[:5], GRADE_LIMITS[5:])):
                if grades:
                    assert len(grades) == len(limits)
                    assert all(0 <= g <= upper and (g * 4).is_integer() for g, upper in zip(grades, limits)), r
            assert groups[0] or groups[1], r
            assert not notes[pair, through], (pair, through)
            notes[pair, through].append((*groups, refs, r["rationale"]))
    return notes


def audit_support(r):
    j = r["refinement_judgment"]
    ids = r["audit"]["growth_dimension_refs"] + r["audit"]["emotion_dimension_refs"]
    fine = [j["growth_subgrades"][0], 0, j["growth_subgrades"][1], 0, 0] + j["emotion_subgrades"]
    return [
        ordered_unique(group + (j["growth_refs" if i < 5 else "emotion_refs"] if fine[i] else []))
        for i, group in enumerate(ids)
    ]


def raw_scores(grades):
    k, c, s, t, b = grades[:5]
    return 50*k/4 + 15*c/10 + 20*s/4 + 10*t/3 + 5*b/4, sum(grades[5:])*100/16


def normalize_history(records, checkpoint):
    by_character = defaultdict(list)
    for record in records:
        by_character[record["oc"]].append(record["checkpoints"][checkpoint])
    for six in by_character.values():
        assert len(six) == 6
        top_growth, top_emotion = (max(row[m] for row in six) for m in METRICS)
        assert top_growth > 0 and top_emotion > 0, checkpoint
        for row in six:
            row["growth_relative"] = 100 * row["growth"] / top_growth
            row["emotion_relative"] = 100 * row["emotion"] / top_emotion
            row["combined"] = (row["growth"] + row["emotion"]) / 2
            row["combined_before_rescale"] = (row["growth_relative"] + row["emotion_relative"]) / 2
        top_combined = max(row["combined_before_rescale"] for row in six)
        for row in six:
            row["combined_relative"] = 100 * row["combined_before_rescale"] / top_combined
        for metric in GROUP_SCORE_KEYS:
            for row in six:
                row[f"{metric}_rank"] = 1 + sum(other[metric] > row[metric] + 1e-10 for other in six)


def historical_ties(records, phases):
    with (ROOT / "historical-tie-review.tsv").open() as file:
        explanations = {
            (frozenset((r["first"], r["second"])), r["metric"]): r["rationale"]
            for r in csv.DictReader(file, delimiter="\t")
        }
    by_character = defaultdict(list)
    for r in records:
        by_character[r["oc"]].append(r)
    results = []
    for stage, p in enumerate(phases):
        matches = []
        for six in by_character.values():
            for a, b in combinations(six, 2):
                x, y = (r["checkpoints"][stage] for r in (a, b))
                keys = (a["pair_id"], b["pair_id"])
                for m in (*METRICS, "combined_relative"):
                    if abs(x[m] - y[m]) > 1e-10:
                        continue
                    if p["label"] == "当前":
                        raise ValueError(f"Unexpected tie at current checkpoint {keys}: {m}")
                    if x[m] > 0:
                        reason = explanations[frozenset(keys), m]
                    else:
                        reason = "截点前的正文没有为这两组授出该项正分。已知同场与未找到个别互动均不提供差档依据。"
                    matches.append({"pairs": list(keys), "metric": m, "value": x[m], "rationale": reason})
        results.append(matches)
    return results


def build(baseline, latest, music, corpus, events, cards):
    reviews = read_milestones()
    refs = audit_sources(baseline, corpus, events, cards)
    refs.update(additional_sources(corpus, events, cards))
    live_refs = audit_sources(latest, corpus, events, cards, known=refs)
    current_map = {r["pair_id"]: r for r in latest["records"]}
    results = []
    for old in baseline["records"]:
        pair = old["pair_id"]
        supports = audit_support(old)
        relevant = ordered_unique(key for evidence in supports for key in evidence)
        old_scores = old["refined"]["growth_vector"] + old["refined"]["emotion_vector"]
        available_grades = STARTING_GRADES.copy()
        grading_sources = []
        dated_audit_adopted = set()
        checkpoints = []
        for cut in music[:-1]:
            through = cut["through"]
            notes = reviews.get((pair, through), [])
            eligible = lambda key: refs[key]["date"] and refs[key]["date"] <= through
            # A completely dated prior group contributes once. The dated audit
            # can advance a dimension whose supporting windows are now complete.
            ready_groups = []
            ready_refs = []
            rejudged_groups = set()
            new_notes = []
            for growth, emotion, keys, rationale in notes:
                assert all(eligible(key) for key in keys), (pair, through, keys)
                new_notes.append({"through": through, "text": rationale, "refs": keys})
                grading_sources.extend(keys)
                for group, vector, s in ((0, growth, slice(0, 5)), (1, emotion, slice(5, 9))):
                    if vector:
                        available_grades[s] = vector
                        rejudged_groups.add(group)
            for i, (grade, evidence) in enumerate(zip(old_scores, supports)):
                group = int(i >= 5)
                if group in rejudged_groups or i in dated_audit_adopted:
                    continue
                if evidence and all(eligible(key) for key in evidence):
                    dated_audit_adopted.add(i)
                    if grade > available_grades[i]:
                        available_grades[i] = grade
                        grading_sources.extend(evidence)
                        ready_groups.append(DIMENSIONS[i])
                        ready_refs.extend(evidence)
            if ready_groups:
                new_notes.append({
                    "through": through, "text": "既有全文复核中的相关引用已全公开，具备复用条件：" + "、".join(ready_groups) + "。",
                    "refs": ordered_unique(ready_refs),
                })
            grow, emotion = raw_scores(available_grades)
            status = "复评更新" if notes else "定日复用" if ready_groups else "沿用前期"
            if not any(available_grades):
                status = "未见可授分证据" if grading_sources else "尚无可授分定位"
            checkpoints.append({
                "grades": available_grades.copy(), "growth": grow, "emotion": emotion,
                "eligible_refs": ordered_unique(grading_sources), "status": status,
                "review_notes": new_notes,
            })
        live = current_map[pair]
        refined = live["refined"]
        judge = live["refinement_judgment"]
        live_keys = ordered_unique(judge["growth_refs"] + judge["emotion_refs"] +
                                   [key for keys in live["audit"]["growth_dimension_refs"] + live["audit"]["emotion_dimension_refs"]
                                    for key in keys])
        live_keys = [key if live_refs[key] == refs.get(key) else f"now:{key}" for key in live_keys if key in live_refs]
        checkpoints.append({
            "grades": refined["growth_vector"] + refined["emotion_vector"],
            "growth": refined["growth_index_raw"], "emotion": refined["emotion_index_raw"],
            "combined": (refined["growth_index_raw"] + refined["emotion_index_raw"]) / 2,
            "growth_relative": refined["growth_index"], "emotion_relative": refined["emotion_index"],
            "combined_before_rescale": refined["combined_index_raw"],
            "combined_relative": refined["combined_index"], "combined_relative_rank": refined["combined_rank"],
            "growth_relative_rank": refined["growth_rank"], "emotion_relative_rank": refined["emotion_rank"],
            "eligible_refs": live_keys, "status": "11月28日核验",
            "review_notes": [{"through": latest["as_of"], "text": judge["growth_comparison"] + " " + judge["emotion_comparison"],
                              "refs": live_keys}],
        })
        results.append({key: old[key] for key in ("pair_id", "oc", "vs", "unit")} |
                       {"checkpoints": checkpoints, "date_unresolved": [key for key in relevant if refs[key]["date"] is None]})
    for i in range(len(music) - 1):
        normalize_history(results, i)
    used = {key for r in results for row in r["checkpoints"] for key in row["eligible_refs"] if not key.startswith("now:")}
    used.update(key for r in results for key in r["date_unresolved"])
    used_live = {key for r in results for key in r["checkpoints"][-1]["eligible_refs"]}
    all_refs = {key: refs[key] for key in sorted(used)}
    all_refs.update({key: live_refs[key.removeprefix("now:")] for key in sorted(used_live)})
    palette = load(ROOT.parent / "all-characters" / "character-colors.json")
    return {
        "checkpoints": [{"label": x["label"], "through": x["through"]} for x in music],
        "dimensions": DIMENSIONS, "records": results, "refs": all_refs, "music": music,
        "palette": palette, "as_of": latest["as_of"],
        "ties": historical_ties(results, music),
        "historical_scale": "同一口径的已核累积评分。尚无可授分定位的0为语料下界。",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "latest", "music", "corpus", "event-dates", "card-dates"):
        parser.add_argument("--"+name, required=True, type=Path)
    args = parser.parse_args()
    baseline = load(args.baseline)
    latest = load(args.latest)
    events = {r["id"]:r for r in load(args.event_dates)}
    cards = {int(k):v for k,v in load(args.card_dates).items()}
    data = build(baseline,latest,load(args.music),args.corpus,events,cards)
    serialized = json.dumps(data,ensure_ascii=False,separators=(",",":"))
    (ROOT/"timeline-data.json").write_text(serialized+"\n")
    (ROOT/"index.html").write_text((ROOT/"index.template.html").read_text().replace("__TIMELINE_DATA__",serialized.replace("<","\\u003c")))
    for i,c in enumerate(data["checkpoints"]):
        count = Counter(r["checkpoints"][i]["status"] for r in data["records"])
        print(c,dict(count))
