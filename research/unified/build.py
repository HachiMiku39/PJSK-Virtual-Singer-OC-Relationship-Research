#!/usr/bin/env python3
"""Build the unified, buildless Project SEKAI GitHub Pages dashboard."""

import argparse
from hashlib import sha1
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import quote, urlsplit

from panels import DATA_IDS, build_panels


HERE = Path(__file__).resolve().parent
REPOSITORY = "HachiMiku39/PJSK-Virtual-Singer-OC-Relationship-Research"
SOURCES = {
    "radar": "research/all-characters/dashboard.html",
    "timeline": "research/timeline/index.html",
    "music": "research/music/index.html",
}
RELATIVE_RESEARCH_LINK = re.compile(r'href="((?:\.\./)*[A-Za-z][\w./-]*\.(?:html|md|json))"')


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag in ("link", "a", "script"):
            self.urls.extend(value for key, value in attrs if key in ("href", "src") and value)


def legacy_redirect(view, title):
    fragment = f"#view={view}"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} · PJSK 关系研究</title>
  <link rel="canonical" href="../">
  <script>
    const destination = new URL('../', location.href);
    const state = new URLSearchParams(location.hash.slice(1));
    const filters = new URLSearchParams({{ view: '{view}' }});
    for (const [key, value] of state) {{
      if (key !== 'view') filters.append(key, value);
    }}
    destination.search = location.search;
    destination.hash = filters.toString();
    location.replace(destination);
  </script>
</head>
<body><p><a href="../{fragment}">打开{title}</a></p></body>
</html>
"""


def research_page(repo, path, source_url):
    destination = repo / path

    def resolve(match):
        linked = (destination.parent / match[1]).resolve()
        relative = linked.relative_to(repo).as_posix()
        if not linked.is_file():
            raise FileNotFoundError(linked)
        for view, original in SOURCES.items():
            if relative == original:
                return f'href="../{view}/"'
        return f'href="{source_url}{relative}"'

    return RELATIVE_RESEARCH_LINK.sub(resolve, destination.read_text(encoding="utf-8"))


def embedded_data(html, view):
    data_id = DATA_IDS[view]
    match = re.search(rf'<script id="{data_id}" type="application/json">(.*?)</script>', html, re.S)
    if not match:
        raise ValueError(f"Missing source data for {view}.")
    return json.loads(match[1])


def concert_panel(repo, source_url):
    data = json.loads((repo / "research/concerts/concerts.json").read_text(encoding="utf-8"))
    colors = json.loads((repo / "research/all-characters/character-colors.json").read_text(encoding="utf-8"))["entries"]
    singers = [(key, colors[key]["name"], colors[key]["hex"]) for key in ("Miku", "Rin", "Len", "Luka", "MEIKO", "KAITO")]
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (HERE / "concerts.html").read_text(encoding="utf-8")
    if template.count("__CONCERTS__") != 1:
        raise ValueError("Missing unique concert data placeholder.")
    markup = template.replace("__CONCERTS__", payload).replace("__CONCERT_REPORT__", source_url + "research/concerts/README.md")
    css = "\n".join((HERE / name).read_text(encoding="utf-8") for name in ("panels.css", "concerts.css"))
    script = (HERE / "concerts.js").read_text(encoding="utf-8")
    script = script.replace("__CONCERT_SINGERS__", json.dumps(singers, ensure_ascii=False))
    return (
        f"export const html = {json.dumps(markup, ensure_ascii=False)};\n"
        f"export const css = {json.dumps(css, ensure_ascii=False)};\n{script}\n"
    )


def check_links(out, files):
    for name, content in files.items():
        if not name.endswith(".html"):
            continue
        parser = LocalLinks()
        parser.feed(content)
        for link in parser.urls:
            url = urlsplit(link)
            if not url.path or url.scheme or url.netloc:
                continue
            path = (out / PurePosixPath(name).parent / url.path).resolve()
            if url.path.endswith("/"):
                path /= "index.html"
            if path.relative_to(out).as_posix() not in files:
                raise ValueError(f"Broken destination in {name}: {link}")


def build(repo, out, source_ref):
    source_url = f"https://github.com/{REPOSITORY}/blob/{quote(source_ref, safe='/')}/"
    originals = {f"{view}/index.html": research_page(repo, path, source_url) for view, path in SOURCES.items()}
    radar, timeline, music = (embedded_data(originals[f"{view}/index.html"], view) for view in SOURCES)
    home = (HERE / "index.html").read_text(encoding="utf-8")
    for key, value in {
        "__REPORT__": source_url + "research/timeline/README.md",
        "__CUTOFF__": radar["exhaustive"]["as_of"],
        "__RELATIONS__": len(radar["records"]),
        "__CHECKPOINTS__": len(timeline["checkpoints"]),
        "__TEAMS__": len(music["units"]),
    }.items():
        if key not in home:
            raise ValueError(f"Missing dashboard template value {key}.")
        home = home.replace(key, str(value))

    files = {
        ".nojekyll": "",
        "index.html": home,
        "radar/index.html": legacy_redirect("radar", "关系雷达"),
        "timeline/index.html": legacy_redirect("timeline", "周年趋势"),
        "music/index.html": legacy_redirect("music", "歌曲统计"),
        "assets/app.js": (HERE / "app.js").read_text(encoding="utf-8"),
        "assets/styles.css": (HERE / "styles.css").read_text(encoding="utf-8"),
        "assets/panel-concerts.js": concert_panel(repo, source_url),
    }
    files.update(build_panels(originals))
    check_links(out, files)

    manifest = []
    for name, content in sorted(files.items()):
        data = content.encode("utf-8")
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        manifest.append({
            "repo_path": name, "staged_path": name, "bytes": len(data),
            "git_blob_sha": sha1(f"blob {len(data)}\0".encode() + data).hexdigest(),
        })
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[1])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-ref", required=True, help="Pin report links to a GitHub commit or branch")
    parser.add_argument("--manifest", type=Path, help="Optionally emit an upload manifest outside the public output")
    args = parser.parse_args()
    manifest = build(args.repo.resolve(), args.out.resolve(), args.source_ref)
    if args.manifest:
        args.manifest.write_text(json.dumps(manifest, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"files": len(manifest), "bytes": sum(item["bytes"] for item in manifest)}))


if __name__ == "__main__":
    main()
