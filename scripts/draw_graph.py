# -*- coding: utf-8 -*-
"""绘制高清知识图谱 PNG（4倍超采样抗锯齿）。"""
import json, os, math, random
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
OUT = os.path.join(BASE, "viz", "screenshots")
os.makedirs(OUT, exist_ok=True)

entities = {e["id"]: e for e in json.load(open(os.path.join(DATA, "entities.json"), encoding="utf-8"))["entities"]}
relations = json.load(open(os.path.join(DATA, "relations.json"), encoding="utf-8"))["relations"]

COLORS = {
    "人物": (24, 95, 165), "机构": (15, 110, 86), "作品/出版物": (186, 117, 23),
    "概念/议题": (153, 53, 86), "事件": (83, 74, 183), "地点": (95, 94, 90),
}
RELCOL = {
    "师承/影响": (24, 95, 165), "提出/阐释": (153, 53, 86), "著录/引证": (95, 94, 90),
    "演变/转化": (15, 110, 86), "批评/回应": (163, 45, 45), "组织/任职": (186, 117, 23),
    "时空关联": (136, 135, 128),
}

def find_font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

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
    for it in range(iters):
        for i, a in enumerate(nodes):
            for b in nodes[i+1:]:
                dx = pos[b][0]-pos[a][0]; dy = pos[b][1]-pos[a][1]
                d2 = dx*dx+dy*dy
                if d2 < 1: dx, dy, d2 = 0.5, 0.5, 0.5
                d = math.sqrt(d2)
                rep = 150000 / d2 * alpha
                fx, fy = dx/d*rep, dy/d*rep
                vel[a][0] -= fx; vel[a][1] -= fy
                vel[b][0] += fx; vel[b][1] += fy
        for l in links:
            a, b = l["subject"], l["object"]
            if a not in pos or b not in pos: continue
            dx = pos[b][0]-pos[a][0]; dy = pos[b][1]-pos[a][1]
            d = math.sqrt(dx*dx+dy*dy) or 1
            ideal = 240 if degree[a] > 4 or degree[b] > 4 else 180
            att = (d-ideal) * 0.014 * alpha
            fx, fy = dx/d*att, dy/d*att
            vel[a][0] += fx; vel[a][1] += fy
            vel[b][0] -= fx; vel[b][1] -= fy
        for k in nodes:
            vel[k][0] += (cx-pos[k][0]) * 0.0010 * alpha
            vel[k][1] += (cy-pos[k][1]) * 0.0010 * alpha
            vel[k][0] *= 0.82; vel[k][1] *= 0.82
            pos[k][0] += max(-18, min(18, vel[k][0]))
            pos[k][1] += max(-18, min(18, vel[k][1]))
            pos[k][0] = max(70, min(w-70, pos[k][0]))
            pos[k][1] = max(70, min(h-70, pos[k][1]))
        alpha *= 0.985
    return pos

def draw_arrow(draw, p1, p2, color, width):
    dx, dy = p2[0]-p1[0], p2[1]-p1[1]
    d = math.sqrt(dx*dx+dy*dy)
    if d < 5: return
    ux, uy = dx/d, dy/d
    # 缩短到节点边缘
    sx, sy = p1[0]+ux*26, p1[1]+uy*26
    ex, ey = p2[0]-ux*24, p2[1]-uy*24
    draw.line([(sx,sy),(ex,ey)], fill=color, width=width)
    # 箭头
    ax, ay = ex-ux*11, ey-uy*11
    px, py = -uy, ux
    tri = [(ex,ey),(ax+px*5,ay+py*5),(ax-px*5,ay-py*5)]
    draw.polygon(tri, fill=color)

def render(title, subtitle, node_ids, rel_filter, filename, seed=42, size=(2400,1600), show_rel=True):
    S = 2
    w, h = size[0]*S, size[1]*S
    img = Image.new("RGB", (w, h), (250, 251, 252))
    draw = ImageDraw.Draw(img)
    nodes = [nid for nid in node_ids if nid in entities]
    links = []
    for r in relations:
        if r["subject"] in nodes and r.get("object") in nodes and rel_filter(r):
            links.append(r)
    # 标题区
    f_title = find_font(46*S, True)
    f_sub = find_font(24*S)
    draw.text((60*S, 42*S), title, font=f_title, fill=(28,32,38))
    draw.text((60*S, 104*S), subtitle, font=f_sub, fill=(105,110,118))
    draw.line([(60*S,148*S),(w-60*S,148*S)], fill=(220,224,229), width=2*S)
    pos = layout(nodes, links, w, h-250*S, seed=seed)
    offy = 170*S
    for p in pos.values(): p[1] += offy
    # 边
    for r in links:
        c = RELCOL.get(r["predicate"], (150,150,150))
        draw_arrow(draw, pos[r["subject"]], pos[r["object"]], c, 2*S)
    # 节点与标签
    f_name = find_font(24*S, True)
    f_small = find_font(18*S)
    for nid in nodes:
        e = entities[nid]
        x, y = pos[nid]
        deg = sum(1 for r in links if r["subject"]==nid or r["object"]==nid)
        rad = (15 + min(deg,8)*1.3)*S
        c = COLORS.get(e["category"], (100,100,100))
        draw.ellipse([x-rad,y-rad,x+rad,y+rad], fill=c, outline=(255,255,255), width=3*S)
        label = e["name"]
        bb = draw.textbbox((0,0), label, font=f_name)
        tw = bb[2]-bb[0]
        draw.rounded_rectangle([x-tw/2-8*S, y+rad+6*S, x+tw/2+8*S, y+rad+34*S], radius=6*S, fill=(255,255,255))
        draw.text((x-tw/2, y+rad+8*S), label, font=f_name, fill=(35,38,42))
    # 图例
    lx, ly = 60*S, h-92*S
    draw.text((lx, ly-34*S), "实体分类：", font=f_small, fill=(90,95,100))
    cur = lx + 105*S
    for cat, c in COLORS.items():
        draw.ellipse([cur,ly-6*S,cur+14*S,ly+8*S], fill=c)
        draw.text((cur+20*S, ly-10*S), cat, font=f_small, fill=(70,74,80))
        cur += (20+len(cat)*20+30)*S
    if show_rel:
        draw.text((lx, ly+20*S), "连线颜色＝关系类型（师承/影响·提出/阐释·著录/引证·演变/转化·批评/回应·组织/任职·时空关联）", font=f_small, fill=(120,124,130))
    img = img.resize((size[0], size[1]), Image.LANCZOS)
    path = os.path.join(OUT, filename)
    img.save(path, "PNG", optimize=True)
    print(f"已生成 {path}  ({len(nodes)} 节点 / {len(links)} 关系)")

# 图1：核心传播网络（人物+机构+关键概念）
core = ["PER01","PER02","PER03","PER04","PER05","PER06","PER07","PER08","PER09","PER10","PER12","PER13",
        "ORG01","ORG02","ORG03","ORG04","ORG05","ORG06","ORG07","ORG09",
        "CON01","CON02","CON03","CON04","CON05","CON06","CON07","CON09","CON11"]
render("图1  包豪斯在华接受史 · 核心传播网络",
       "节点＝实体（71个中的核心29个）；连线＝可核验的知识元。颜色区分实体类别。",
       core, lambda r: True, "01_core_network.png", seed=7)

# 图2：早期传播链（1929—1957）
early = ["PER01","PER02","PER03","PER04","PER05","PER12","PER17","PER18","PER13",
         "ORG01","ORG02","ORG03","ORG04","ORG10",
         "CON01","CON06","CON07","CON08","CON09",
         "EVT01","EVT02","EVT03","EVT04","EVT05","EVT06",
         "LOC01","LOC02","LOC05","LOC06"]
render("图2  早期接受与制度移植（1929—1957）",
       "从庞薰琹参观德绍，到圣约翰大学建筑系移植包豪斯教学，再到1952年院系调整的断裂。",
       early, lambda r: True, "02_early_transmission.png", seed=13)

# 图3：学术争议与知识发现
debate = ["PER01","PER04","PER06","PER07","PER08","PER09","PER10","PER11","PER14","PER16",
          "ORG01","ORG03","ORG05","ORG06","ORG09","ORG08",
          "CON02","CON03","CON04","CON05","CON10","CON11","CON12","CON13",
          "WORK06","WORK07","WORK08","WORK09","WORK03","WORK02",
          "EVT08","EVT09","EVT10","EVT11","EVT12","EVT13","EVT14"]
render("图3  误读、版本与争议 · 知识发现子图",
       "高亮学术争议节点：文远楼风格定论、陈之佛介绍说、误读与自觉误读、匿名化传播、多版本。",
       debate, lambda r: True, "03_disputes_discovery.png", seed=21)

print("完成")
