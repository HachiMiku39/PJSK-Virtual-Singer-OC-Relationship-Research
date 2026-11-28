"""Build independently lazy-loaded, shadow-scoped views from the research pages."""

import json
from pathlib import Path
import re


DATA_IDS = {"radar": "research-data", "timeline": "timeline-data", "music": "music-data"}
EXTERNAL_LINK = re.compile(r'<a\b[^>]*\bhref="https?://[^"]+"[^>]*>.*?</a>', re.S)


def panel_markup(body, data_id):
    prefix, main = body.split("<main>", 1)
    main, tail = main.rsplit("</main>", 1)
    if tail.strip():
        raise ValueError("Unexpected markup after the panel's main landmark.")

    links = EXTERNAL_LINK.findall(prefix)
    original_nav = re.match(r"\s*<nav>(.*?)</nav>", main, re.S)
    if original_nav:
        links.extend(EXTERNAL_LINK.findall(original_nav[1]))
        main = main[original_nav.end():]

    titles = {DATA_IDS["radar"]: "关系雷达与评分证据", DATA_IDS["timeline"]: "六位虚拟歌手的周年趋势"}
    if data_id in titles:
        main = re.sub(r"<h1>.*?</h1>", f"<h1>{titles[data_id]}</h1>", main, count=1, flags=re.S)

    def subordinate_heading(match):
        level = int(match["level"]) + 1
        title = level == 2 and match["open"] == "<"
        attributes = ' class="panel-title"' if title else ""
        return f'{match["open"]}h{level}{attributes}{match["close"]}'

    main = re.sub(
        r'(?P<open></?)h(?P<level>[1-5])(?P<close>[ >])',
        subordinate_heading,
        main,
    )
    if links:
        navigation = '<nav class="panel-resources" aria-label="研究资料">' + "".join(links) + "</nav>"
        if "</header>" in main:
            main = main.replace("</header>", f"{navigation}</header>", 1)
        else:
            main = main.replace("</h2>", f"</h2>{navigation}", 1)
    return '<div class="panel-content">' + main + "</div>"


def panel_css(stylesheet, theme):
    scoped = stylesheet.replace(":root{", ":host{")
    scoped = re.sub(r'\bbody\{([^{}]*)\}', r'.panel-content{\1}', scoped)
    scoped = re.sub(r'\bmain(?=\s*\{)', ".panel-content", scoped)
    return scoped + """
:host{display:block;min-width:0}
.panel-content{background:transparent;max-width:none;margin:0;padding:0}
""" + theme


def panel_module(page, data_id, theme):
    stylesheet = re.findall(r"<style>(.*?)</style>", page, re.S)
    body = re.search(
        rf'<body>(?P<html>.*?)'
        rf'(?P<data><script id="{re.escape(data_id)}" type="application/json">.*?</script>)'
        r'\s*<script>(?P<script>.*?)</script>\s*</body>',
        page,
        re.S,
    )
    if len(stylesheet) != 1 or not body:
        raise ValueError(f"Cannot extract scoped content for {data_id}.")

    html = json.dumps(panel_markup(body["html"], data_id) + body["data"], ensure_ascii=False)
    css = json.dumps(panel_css(stylesheet[0], theme), ensure_ascii=False)
    script = body["script"]
    if data_id == DATA_IDS["radar"]:
        selection = "if(r.oc===$('oc').value)$('vs').value=r.vs_key;"
        if script.count(selection) != 1:
            raise ValueError("Cannot identify the radar's selected pair.")
        script = script.replace(selection, "if(r.oc===$('oc').value){$('vs').value=r.vs_key;saveState();}")
    return (
        f"export const html = {html};\n"
        f"export const css = {css};\n"
        "export function initialize(environment) {\n"
        "  const {document, location, history, window} = environment;\n"
        f"{script}\n"
        "}\n"
    )


def build_panels(files):
    theme_path = Path(__file__).with_name("panels.css")
    theme = theme_path.read_text(encoding="utf-8") if theme_path.is_file() else ""
    return {
        f"assets/panel-{key}.js": panel_module(files[f"{key}/index.html"], data_id, theme)
        for key, data_id in DATA_IDS.items()
    }
