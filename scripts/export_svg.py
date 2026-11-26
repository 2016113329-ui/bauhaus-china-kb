# -*- coding: utf-8 -*-
"""将知识图谱导出为 SVG 文本格式（便于版本库预览与纯文本推送）。"""
import json, os, math, random, html

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
OUT = os.path.join(BASE, "viz", "screenshots")
os.makedirs(OUT, exist_ok=True)

entities = {e["id"]: e for e in json.load(open(os.path.join(DATA, "entities.json"), encoding="utf-8"))["entities"]}
relations = json.load(open(os.path.join(DATA, "relations.json"), encoding="utf-8"))["relations"]

COLORS = {
    "人物": "#185fa5", "机构": "#0f6e56", "作品/出版物": "#ba7517",
    "概念/议题": "#993556", "事件": "#534ab7", "地点": "#5f5e5a",
}
RELCOL = {
    "师承/影响": "#185fa5", "提出/阐释": "#993556", "著录/引证": "#5f5e5a",
    "演变/转化": "#0f6e56", "批评/回应": "#a32d2d", "组织/任职": "#ba7517",
    "时空关联": "#888780",
}

def layout(nodes, links, w, h, seed=42, iters=260):
    random.seed(seed)
    n = len(nodes)
    pos = {}
    cx, cy = w / 2, h / 2
    for i, nid in enumerate(nodes):
        a = i * 2.399963 + seed * 0.1
        r = 80 + math.sqrt(i + 1) * min(w, h) / math.sqrt(n) * 0.75
        pos[nid] = [cx + math.cos(a) * r, cy + math.sin(a) * r]
    vel = {k: [0.0, 0.0] for k in nodes}
    degree = {k: 0 for k in nodes}
    for l in links:
        if l["subject"] in degree: degree[l["subject"]] += 1
        if l["object"] in degree: degree[l["object"]] += 1
    alpha = 1.0
    for _ in range(iters):
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                dx = pos[b][0] - pos[a][0]; dy = pos[b][1] - pos[a][1]
                d2 = dx * dx + dy * dy
                if d2 < 1: dx, dy, d2 = 0.5, 0.5, 0.5
                d = math.sqrt(d2)
                rep = 150000 / d2 * alpha
                fx, fy = dx / d * rep, dy / d * rep
                vel[a][0] -= fx; vel[a][1] -= fy
                vel[b][0] += fx; vel[b][1] += fy
        for l in links:
            a, b = l["subject"], l["object"]
            if a not in pos or b not in pos: continue
            dx = pos[b][0] - pos[a][0]; dy = pos[b][1] - pos[a][1]
            d = math.sqrt(dx * dx + dy * dy) or 1
            ideal = 240 if degree[a] > 4 or degree[b] > 4 else 180
            att = (d - ideal) * 0.014 * alpha
            fx, fy = dx / d * att, dy / d * att
            vel[a][0] += fx; vel[a][1] += fy
            vel[b][0] -= fx; vel[b][1] -= fy
        for k in nodes:
            vel[k][0] += (cx - pos[k][0]) * 0.0010 * alpha
            vel[k][1] += (cy - pos[k][1]) * 0.0010 * alpha
            vel[k][0] *= 0.82; vel[k][1] *= 0.82
            pos[k][0] += max(-18, min(18, vel[k][0]))
            pos[k][1] += max(-18, min(18, vel[k][1]))
            pos[k][0] = max(70, min(w - 70, pos[k][0]))
            pos[k][1] = max(70, min(h - 70, pos[k][1]))
        alpha *= 0.985
    return pos

def render_svg(title, subtitle, node_ids, filename, seed=42, size=(2400, 1600)):
    w, h = size
    nodes = [nid for nid in node_ids if nid in entities]
    links = [r for r in relations if r["subject"] in nodes and r.get("object") in nodes]
    pos = layout(nodes, links, w, h - 250, seed=seed)
    for p in pos.values(): p[1] += 170

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" font-family="Microsoft YaHei, SimHei, sans-serif">',
           f'<rect width="{w}" height="{h}" fill="#fafbfc"/>',
           f'<text x="60" y="66" font-size="46" font-weight="bold" fill="#1c2026">{html.escape(title)}</text>',
           f'<text x="60" y="118" font-size="24" fill="#696e76">{html.escape(subtitle)}</text>',
           '<line x1="60" y1="148" x2="%d" y2="148" stroke="#dce0e5" stroke-width="2"/>' % (w - 60)]

    def esc(s): return html.escape(str(s))
    def marker(name, color):
        return (f'<marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
                f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/></marker>')

    colors_used = {RELCOL.get(r["predicate"], "#969696") for r in links}
    for i, c in enumerate(sorted(colors_used)):
        out.append(marker(f"a{i}", c))
    mids = {c: f"a{i}" for i, c in enumerate(sorted(colors_used))}

    for r in links:
        p1, p2 = pos[r["subject"]], pos[r["object"]]
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        d = math.sqrt(dx * dx + dy * dy)
        if d < 5: continue
        ux, uy = dx / d, dy / d
        sx, sy = p1[0] + ux * 26, p1[1] + uy * 26
        ex, ey = p2[0] - ux * 24, p2[1] - uy * 24
        c = RELCOL.get(r["predicate"], "#969696")
        out.append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{c}" stroke-width="2" marker-end="url(#{mids[c]})"/>')

    for nid in nodes:
        e = entities[nid]
        x, y = pos[nid]
        deg = sum(1 for r in links if r["subject"] == nid or r["object"] == nid)
        rad = 15 + min(deg, 8) * 1.3
        c = COLORS.get(e["category"], "#646464")
        name = esc(e["name"])
        tw = len(e["name"]) * 24
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" fill="{c}" stroke="#fff" stroke-width="3"/>')
        out.append(f'<rect x="{x - tw/2 - 8:.1f}" y="{y + rad + 6:.1f}" width="{tw + 16:.1f}" height="34" rx="6" fill="#fff"/>')
        out.append(f'<text x="{x:.1f}" y="{y + rad + 31:.1f}" font-size="24" font-weight="bold" text-anchor="middle" fill="#232629">{name}</text>')

    ly = h - 92
    out.append(f'<text x="60" y="{ly-34}" font-size="18" fill="#5a5f64">实体分类：</text>')
    cur = 165
    for cat, c in COLORS.items():
        out.append(f'<circle cx="{cur}" cy="{ly-6}" r="7" fill="{c}"/>')
        out.append(f'<text x="{cur+20}" y="{ly-10}" font-size="18" fill="#464a50">{esc(cat)}</text>')
        cur += 20 + len(cat) * 20 + 30
    out.append(f'<text x="60" y="{ly+20}" font-size="18" fill="#787c82">连线颜色＝关系类型（师承/影响·提出/阐释·著录/引证·演变/转化·批评/回应·组织/任职·时空关联）</text>')
    out.append('</svg>')

    path = os.path.join(OUT, filename)
    open(path, "w", encoding="utf-8").write("\n".join(out))
    print(f"已生成 {path} ({len(nodes)} 节点 / {len(links)} 关系, {os.path.getsize(path)//1024} KB)")

core = ["PER01","PER02","PER03","PER04","PER05","PER06","PER07","PER08","PER09","PER10","PER12","PER13",
        "ORG01","ORG02","ORG03","ORG04","ORG05","ORG06","ORG07","ORG09",
        "CON01","CON02","CON03","CON04","CON05","CON06","CON07","CON09","CON11"]
render_svg("图1  包豪斯在华接受史 · 核心传播网络",
           "节点＝实体（71个中的核心29个）；连线＝可核验的知识元。颜色区分实体类别。",
           core, "01_core_network.svg", seed=7)

early = ["PER01","PER02","PER03","PER04","PER05","PER12","PER17","PER18","PER13",
         "ORG01","ORG02","ORG03","ORG04","ORG10",
         "CON01","CON06","CON07","CON08","CON09",
         "EVT01","EVT02","EVT03","EVT04","EVT05","EVT06",
         "LOC01","LOC02","LOC05","LOC06"]
render_svg("图2  早期接受与制度移植（1929—1957）",
           "从庞薰琹参观德绍，到圣约翰大学建筑系移植包豪斯教学，再到1952年院系调整的断裂。",
           early, "02_early_transmission.svg", seed=13)

debate = ["PER01","PER04","PER06","PER07","PER08","PER09","PER10","PER11","PER14","PER16",
          "ORG01","ORG03","ORG05","ORG06","ORG09","ORG08",
          "CON02","CON03","CON04","CON05","CON10","CON11","CON12","CON13",
          "WORK06","WORK07","WORK08","WORK09","WORK03","WORK02",
          "EVT08","EVT09","EVT10","EVT11","EVT12","EVT13","EVT14"]
render_svg("图3  误读、版本与争议 · 知识发现子图",
           "高亮学术争议节点：文远楼风格定论、陈之佛介绍说、误读与自觉误读、匿名化传播、多版本。",
           debate, "03_disputes_discovery.svg", seed=21)
