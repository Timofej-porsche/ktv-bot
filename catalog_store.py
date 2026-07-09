"""
Сборка каталога: копим прайсы разных поставщиков -> сливаем по min-цене -> дерево.
"""
import re
import catalog

# ---- нормализованный ключ товара для слияния дублей (min-цена) ----
def _norm_key(title: str):
    t = title.lower()
    t = re.sub(r"\(.*?\)", " ", t)                 # убрать (eSim+eSim) и пр.
    t = re.sub(r"[\U0001F1E6-\U0001F1FF]{2}", " ", t)  # убрать флаги
    t = t.replace("gb", "").replace("гб", "")
    t = re.sub(r"[^a-zа-я0-9 ]", " ", t)
    # вытащим модель+память+цвет как грубый ключ
    storage = ""
    m = re.search(r"\b(1tb|2tb|128|256|512|64)\b", t)
    if m: storage = m.group(1)
    colors = ["deep blue","cosmic orange","space black","pink gold","silver","orange","blue",
              "black","white","sage","lavender","teal","gold","natural","desert","green",
              "purple","red","yellow","starlight","midnight","gray","graphite","navy","mint"]
    color = next((c for c in colors if c in t), "")
    words = re.sub(r"\s+", " ", t).strip().split()
    model = " ".join(words[:3])
    return f"{model}|{storage}|{color}"


class CatalogBuilder:
    def __init__(self):
        self.baskets = {}     # supplier -> [rows]

    def add(self, supplier, rows):
        self.baskets[supplier] = rows

    def status(self):
        return {s: len(r) for s, r in self.baskets.items()}

    def clear(self):
        self.baskets = {}

    def build(self):
        """Сливает все корзины: по одинаковому ключу берём МИН цену + помним источник."""
        merged = {}   # key -> best row
        for supplier, rows in self.baskets.items():
            for r in rows:
                key = _norm_key(r["title"])
                cand = dict(r); cand["supplier"] = supplier
                if key not in merged or cand["buy"] < merged[key]["buy"]:
                    merged[key] = cand
        # раскидываем по дереву
        tree = {}     # section -> brand -> series -> [rows]
        for r in merged.values():
            sec, br, ser = catalog.classify(r["title"], r["category"])
            if sec == "_hidden":
                continue
            tree.setdefault(sec, {}).setdefault(br, {}).setdefault(ser, []).append(r)
        return tree, len(merged)

import json, os
_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_state.json")

def save_state(builder):
    try:
        with open(_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(builder.baskets, f, ensure_ascii=False)
    except Exception as e:
        print("save_state error:", e)

def load_state(builder):
    try:
        if os.path.exists(_STATE_FILE):
            with open(_STATE_FILE, encoding="utf-8") as f:
                builder.baskets = json.load(f)
            return True
    except Exception as e:
        print("load_state error:", e)
    return False
