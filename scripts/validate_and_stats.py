# -*- coding: utf-8 -*-
"""校验知识库完整性并输出统计数据。"""
import json, os, sys
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")

def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)

sources = load("sources.json")["sources"]
entities = load("entities.json")["entities"]
relations = load("relations.json")["relations"]

sid = {s["id"] for s in sources}
eid = {e["id"] for e in entities}
errors = []

for s in sources:
    for k in ("id", "author", "title", "verification"):
        if not s.get(k):
            errors.append(f"[SOURCE] {s.get('id')} 缺字段 {k}")
    if s["verification"] not in ("A", "B", "C"):
        errors.append(f"[SOURCE] {s['id']} verification 非法")

for e in entities:
    for k in ("id", "name", "category", "sources"):
        if not e.get(k):
            errors.append(f"[ENTITY] {e.get('id')} 缺字段 {k}")
    for s in e.get("sources", []):
        if s not in sid:
            errors.append(f"[ENTITY] {e['id']} 引用了不存在的文献 {s}")

for r in relations:
    for k in ("id", "subject", "predicate", "evidence"):
        if not r.get(k):
            errors.append(f"[RELATION] {r.get('id')} 缺字段 {k}")
    if r["subject"] not in eid:
        errors.append(f"[RELATION] {r['id']} subject 非法: {r['subject']}")
    if r.get("object") and r["object"] not in eid and r["object"] not in sid:
        errors.append(f"[RELATION] {r['id']} object 非法: {r['object']}")
    for s in r.get("evidence", []):
        if s not in sid:
            errors.append(f"[RELATION] {r['id']} 引用了不存在的文献 {s}")

print("=== 校验结果 ===")
if errors:
    for e in errors:
        print(e)
    print(f"共 {len(errors)} 项错误")
    sys.exit(1)
print("全部校验通过，无断裂引用。")

cat_counter = Counter(e["category"] for e in entities)
pred_counter = Counter(r["predicate"] for r in relations)
ver_counter = Counter(s["verification"] for s in sources)

print("\n=== 统计数据 ===")
print(f"文献（sources）: {len(sources)}")
print(f"实体（entities）: {len(entities)}")
print(f"知识元/关系（relations）: {len(relations)}")
print("\n实体分类分布:")
for k, v in cat_counter.most_common():
    print(f"  {k}: {v}")
print("\n关系类型分布:")
for k, v in pred_counter.most_common():
    print(f"  {k}: {v}")
print("\n文献可信度分布:")
for k, v in ver_counter.most_common():
    print(f"  {k}: {v}")

connected = set()
for r in relations:
    connected.add(r["subject"])
    if r.get("object") in eid:
        connected.add(r["object"])
print(f"\n被关系连接的实体: {len(connected)} / {len(entities)}")
print(f"孤立实体: {sorted(eid - connected)}")

stats = {
    "sources": len(sources), "entities": len(entities), "relations": len(relations),
    "entity_categories": dict(cat_counter), "relation_types": dict(pred_counter),
    "verification": dict(ver_counter), "connected_entities": len(connected),
}
with open(os.path.join(DATA, "stats.json"), "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)
print("\n统计已写入 data/stats.json")
