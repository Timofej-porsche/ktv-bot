"""
Адаптеры поставщиков -> единая схема:
    {"category": str, "title": str, "buy": int, "region": str, "condition": str}
Новый поставщик = функция adapter_xxx + строка в REGISTRY. Ядро не меняется.
"""
import re
import pdfplumber

PRICE = re.compile(r'(\d{1,3}(?:[\s\u00a0]\d{3})+|\d{3,6})\s*₽')
BANDS = [(0, 200), (200, 400), (400, 595)]


# ---------- Поставщик 1: THLS (PDF в 3 колонки) ----------
def adapter_thls(pdf_path: str):
    rows, cat = [], ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words()
            # карта кодов региона (J/A, ZA/A): top -> [(x0, code)]
            regmap = {}
            for w in words:
                if re.fullmatch(r"[A-Z]{1,3}/[A-Z]", w["text"]):
                    regmap.setdefault(round(w["top"] / 3) * 3, []).append((w["x0"], w["text"]))
            for (a, b) in BANDS:
                ws = [w for w in words if a <= w["x0"] < b]
                lines = {}
                for w in ws:
                    lines.setdefault(round(w["top"] / 3) * 3, []).append(w)
                for top in sorted(lines):
                    ln = " ".join(w["text"] for w in sorted(lines[top], key=lambda x: x["x0"])).strip()
                    if not ln:
                        continue
                    if re.match(r"^[—\-–]\s", ln) and not PRICE.search(ln):
                        cat = ln.strip("—-– ").strip()
                        continue
                    ms = list(PRICE.finditer(ln))
                    if not ms or not cat:
                        continue
                    mp = ms[-1]
                    buy = int(re.sub(r"\D", "", mp.group(1)))
                    name = ln[:mp.start()].strip()
                    name = re.sub(r"^[A-Z]{1,3}/[A-Z]\\s+", "", name).strip()
                    if not name:
                        continue
                    # регион: код в начале следующей колонки на том же top = хвост нашего товара
                    region = ""
                    for (rx, code) in regmap.get(top, []):
                        if b <= rx < b + 25:
                            region = code
                            break
                    if not region:
                        rm = re.match(r"([A-Z]{1,3}/[A-Z])", ln[mp.end():].strip())
                        if rm:
                            region = rm.group(1)
                    rows.append({"category": cat, "title": name, "buy": buy,
                                 "region": region, "condition": "new"})
    return rows


# ---------- Поставщик 2: Apple-опт (свободный текст с флагами) ----------
def adapter_appleopt(text: str):
    rows, cat = [], ""
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ("↙️" in ln or "⬇️" in ln) and "-" not in ln:
            cat = re.sub(r"[^\w /+]", " ", ln).strip()
            continue
        m = re.match(r"(.+?)-\s*(\d[\d\s]{2,7}\d|\d{3,6})\s*(.*)", ln)
        if not m or not cat:
            continue
        title = m.group(1).strip()
        buy = int(re.sub(r"\D", "", m.group(2)))
        extra = m.group(3)
        flags = "".join(re.findall(r"[\U0001F1E6-\U0001F1FF]{2}", extra))
        rows.append({"category": cat, "title": (title + " " + extra).strip(), "buy": buy,
                     "region": flags, "condition": "распак" if "распак" in ln.lower() else "new"})
    return rows


def adapter_generic_llm(raw_text: str):
    raise NotImplementedError("ИИ-парсер добавим на этапе 2")


REGISTRY = {
    "THLS":      lambda payload: adapter_thls(payload),
    "Apple-опт": lambda payload: adapter_appleopt(payload),
}
