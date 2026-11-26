"""将联网核实结果补进 sources.json。仅修改已确证的字段，保留存疑两说。"""
import json

path = "data/sources.json"
data = json.load(open(path, encoding="utf-8"))
items = data if isinstance(data, list) else data["sources"]

updates = {
    "S09": {
        "year": "2021",
        "isbn": "978-7-5330-6732-8",
        "verification": "A",
        "note": "2017年国家出版基金项目。整编郑可个人文字48篇/册及34则辅助篇章。ISBN经图书馆MARC与中图网核实为978-7-5330-6732-8。出版时间各书目著录不一：图书馆MARC与中图网作2021年6月，读书网作2022年4月；页数有484页（图书馆MARC）与494页（中图网/读书网）两说，引用时请核对手边原书。",
    },
    "S10": {
        "title": "包豪斯",
        "pages": "1981年第8期，61-64页",
        "verification": "A",
        "note": "刊于《美术》1981年第8期第61—64页（栏目“美术教育问题研究”）。经国家哲学社会科学文献中心与《美术》期刊官网核实为中国最早系统介绍包豪斯与现代设计教育的文章，附包豪斯宣言与教学大纲译文。此前所记《美术教育问题研究：“包豪斯”》系将栏目名误作篇名，已据原刊目录更正。",
    },
    "S11": {
        "author": "刘丛",
        "pages": "2007年第5期（总第129期），91-95页",
        "verification": "A",
        "note": "经《建筑师》期刊官网与维普数据库核实：作者刘丛（同济大学建筑与城市规划学院），2007年第5期总第129期第91—95页。从建造背景、设计者知识背景、现代主义在教学与设计中的体现四维比对，认为文远楼“包豪斯风格”的定论有失偏颇。该结论与杭间访谈相互印证。",
    },
    "S12": {
        "year": "2011",
        "pages": "2011年第2期，76-80页",
        "verification": "A",
        "note": "据2010年9月27日汕头大学“中国与包豪斯国际研讨会”发言整理，作者2011年2月改定。经维普与人人文库核实刊于《艺术设计研究》2011年第2期第76—80页；另收《中国制造与创新设计国际学术会议论文集》2011年第61—65页。提出“误读”与“自觉误读”框架。",
    },
    "S13": {
        "year": "2019",
        "pages": "网络文章，无页码",
        "verification": "B",
        "note": "CIID室内设计网，https://www.ciid.com.cn/news/news_info?article_id=2783。记录1982年作者见到批判包豪斯文章的经过，并对1980年代以包豪斯为旗帜的改革作当事人回顾。属当事人回忆，引用时宜注明网络来源与访问日期。",
    },
    "S16": {
        "author": "汤姆·沃尔夫 著；关肇邺 译",
        "pages": "127",
        "verification": "A",
        "note": "经百度百科与北京大学医学图书馆OPAC核实：汤姆·沃尔夫著、关肇邺译，清华大学出版社1984年7月版，127页，统一书号15235·118。为我国改革开放后出版的第一本关于包豪斯的译著。",
    },
    "S24": {
        "verification": "C",
        "note": "超星学习通慕课文本。含柴常珮文章、1978—1988译介书目、1989广州巡展、郑可留法与1933巴黎包豪斯展等叙述。教学材料，课程名与年份未获图书馆编目证实，宜与一手文献互证后方可作为依据。",
    },
}

for s in items:
    if s["id"] in updates:
        s.update(updates[s["id"]])

if isinstance(data, list):
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
else:
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

print("已更新条目:", ", ".join(sorted(updates)))
print("更新数量:", len(updates))
