"""
Классификатор: раскидывает товары (плоские категории поставщиков) по ДЕРЕВУ каталога KTV Store.
Возвращает (section, brand, series) — путь в дереве. series=None если не дробится.
Правила проверяются по порядку, первое совпадение выигрывает.
"""
import re

def _has(s, *words):
    s = s.lower()
    return any(w in s for w in words)

def classify(title: str, src_cat: str):
    t = (title + " " + src_cat).lower()

    # ---- УПАКОВКА -> скрыть ----
    if _has(t, "коробк", "пакет", "муляж"):
        return ("_hidden", None, None)

    # ---- АКСЕССУАРЫ проверяем ПЕРВЫМИ ----
    # (чтобы «Чехол для iPhone 17» не попал в смартфоны). Слово-маркер аксессуара
    # перебивает упоминание модели телефона в названии.
    if _has(t, "чехол", " case", "pitaka", "airity", "кейс"): return ("Аксессуары", "Чехлы", None)
    if _has(t, "стекл", "стёкл", "glass", "бронебойн", "supglass", "антишпион", "плёнк", "пленк"): return ("Аксессуары", "Защитные стёкла", None)
    if _has(t, "кабел", "cable", "usb-c to", "usb-с", " to lightning", "провод", "type-c to", "lightning to"): return ("Аксессуары", "Провода и кабели", None)
    if _has(t, "adapter", "адаптер", "зарядк", "power adapter", "сзу", "зарядн") or re.search(r"\b\d{2}w\b", t): return ("Аксессуары", "Блоки питания", None)
    if _has(t, "power bank", "powerbank", "battery pack"): return ("Аксессуары", "Power Bank", None)
    if _has(t, "картхолдер", "wallet"): return ("Аксессуары", "Картхолдеры", None)
    if _has(t, "airtag", "smarttag"): return ("Аксессуары", "Трекеры", None)
    if _has(t, "pencil", "stylus", "стилус", "focus pen"): return ("Аксессуары", "Стилусы", None)
    if _has(t, "magic mouse", "magic keyboard", "мышь", "клавиатур", "гравировк"): return ("Аксессуары", "Прочее", None)

    # ---- СМАРТФОНЫ ----
    # Apple iPhone
    if _has(t, "iphone") or re.search(r"\b1[3-7]\s*(pro|air|plus|e)?\b", t) and _has(src_cat, "iphone"):
        if _has(t, "17"): ser = "iPhone 17 серия"
        elif _has(t, "16"): ser = "iPhone 16 серия"
        else: ser = "iPhone 15 и старше"
        return ("Смартфоны", "Apple", ser)
    # Samsung телефоны
    if _has(t, "samsung", "galaxy") and _has(t, "s2", "s24", "s25", "s26", " a1", " a2", " a3", " a5", "z fold", "z flip", "серия"):
        if _has(t, "z fold", "z flip", "серия z", "fold", "flip"): ser = "Samsung Z"
        elif re.search(r"\ba\d\d", t) or _has(t, "серия a"): ser = "Samsung A"
        else: ser = "Samsung S"
        return ("Смартфоны", "Samsung", ser)
    # Xiaomi family
    if _has(t, "poco"): return ("Смартфоны", "Xiaomi", "Poco")
    if _has(t, "redmi"): return ("Смартфоны", "Xiaomi", "Redmi")
    if _has(t, "xiaomi") and not _has(t, "pad"): return ("Смартфоны", "Xiaomi", "Xiaomi")
    if _has(t, "honor"): return ("Смартфоны", "Honor", None)
    if _has(t, "pixel", "google") and not _has(t, "fitbit"): return ("Смартфоны", "Google", None)
    if _has(t, "oneplus"): return ("Смартфоны", "OnePlus", None)
    if _has(t, "huawei", "pura", "mate ") and not _has(t, "watch", "fit"): return ("Смартфоны", "Huawei", None)
    if _has(t, "doogee"): return ("Смартфоны", "Doogee", None)

    # ---- ПЛАНШЕТЫ ----
    if _has(t, "ipad"): 
        if _has(t, "air"): s="iPad Air"
        elif _has(t, "pro"): s="iPad Pro"
        elif _has(t, "mini"): s="iPad mini"
        else: s="iPad"
        return ("Планшеты", "Apple", s)
    if _has(t, "tab ", "galaxy tab"): return ("Планшеты", "Samsung", None)
    if _has(t, "redmi pad"): return ("Планшеты", "Xiaomi", "Redmi Pad")
    if _has(t, "xiaomi pad"): return ("Планшеты", "Xiaomi", "Xiaomi Pad")
    if _has(t, "poco pad"): return ("Планшеты", "Xiaomi", "Poco Pad")
    if _has(t, "планшет"): return ("Планшеты", "Другое", None)

    # ---- КОМПЬЮТЕРЫ ----
    if _has(t, "macbook", "mac book"):
        if _has(t, "neo"): s="MacBook Neo"
        elif _has(t, "pro"): s="MacBook Pro"
        else: s="MacBook Air"
        return ("Компьютеры", "Apple", s)
    if _has(t, "imac"): return ("Компьютеры", "Apple", "iMac")
    if _has(t, "mac mini", "mac  mini"): return ("Компьютеры", "Apple", "Mac mini")
    if _has(t, "galaxy book"): return ("Компьютеры", "Samsung", None)

    # ---- ЧАСЫ / КОЛЬЦА / БРАСЛЕТЫ / ОЧКИ ----
    if _has(t, "ring"): return ("Умные кольца", "Samsung", None)
    if _has(t, "fitbit"): return ("Фитнес-браслеты", "Google", None)
    if _has(t, "ray ban", "ray-ban", "oakley", "meta wayfarer", "headliner", "skyler", "blazer", "scriber"):
        return ("Умные очки", None, None)
    if _has(t, "watch") and _has(t, "apple", "ultra", "se ", " s10", " s11", " s9"):
        return ("Умные часы", "Apple Watch", None)
    if _has(t, "galaxy watch", "watch ") and _has(t, "samsung", "galaxy", "l320", "l330", "l500", "l705"):
        return ("Умные часы", "Samsung", None)
    if _has(t, "huawei watch", "watch fit"): return ("Умные часы", "Huawei", None)
    if _has(t, "watch") and _has(t, "ultra", "s11", "s10", "se3", "se 2", "milanese", "ocean band"):
        return ("Умные часы", "Apple Watch", None)

    # ---- НАУШНИКИ / КОЛОНКИ ----
    if _has(t, "airpods", "air pods"): return ("Наушники", "AirPods", None)
    if _has(t, "beats", "powerbeats"): return ("Наушники", "Beats", None)
    if _has(t, "buds"): return ("Наушники", "Samsung Buds", None)
    if _has(t, "marshall major"): return ("Наушники", "Marshall", None)
    if _has(t, "bose", "bowers", "beoplay", "openrun", "shokz"): return ("Наушники", "Другие", None)
    # JBL / Marshall колонки
    if _has(t, "jbl") and _has(t, "charge","flip","clip","boombox","partybox","xtreme","go "): return ("Колонки", "JBL", None)
    if _has(t, "jbl"): return ("Наушники", "JBL", None)
    if _has(t, "marshall"): return ("Колонки", "Marshall", None)
    if _has(t, "наушник") and not _has(t, "apple"): return ("Наушники", "Другие", None)

    # ---- ПРОЧИЕ КАТЕГОРИИ ----
    if _has(t, "яндекс", "yandex"): return ("Яндекс Станции", None, None)
    if _has(t, "playstation", "ps5", "dualsense", "nintendo", "xbox", "steam deck", "portal", "приставк", "геймпад", "диск "):
        return ("Приставки", None, None)
    if _has(t, "dyson"): return ("Dyson", None, None)
    if _has(t, "gopro", "insta360", "insta 360", "dji osmo", "powershot", "instax", "kodak", "камера", "фотоаппарат", "экшн"):
        return ("Камеры", None, None)
    if _has(t, "проектор", "umiio"): return ("Проекторы", None, None)
    if _has(t, "dji mic", "микрофон"): return ("Микрофоны", None, None)
    if _has(t, "кнопочн", "nokia", "vertu", "uniwa", "land rover", "f+ ", "mxmid", "novisea", "s-mobile"):
        return ("Кнопочные телефоны", None, None)

    # ---- АКСЕССУАРЫ (подкатегории) ----
    if _has(t, "кабел", "cable", "usb-c to", "lightning", "провод", "type-c to"): return ("Аксессуары", "Провода и кабели", None)
    if _has(t, "adapter", "адаптер", "зарядк", "power adapter", "блок", "сзу", "зарядн"): return ("Аксессуары", "Блоки питания", None)
    if _has(t, "стекл", "стёкл", "glass", "бронебойн", "supglass", "антишпион", "плёнк", "пленк"): return ("Аксессуары", "Защитные стёкла", None)
    if _has(t, "чехол", "case", "pitaka", "airity", "кейс"): return ("Аксессуары", "Чехлы", None)
    if _has(t, "power bank", "powerbank", "battery pack", "магнитн"): return ("Аксессуары", "Power Bank", None)
    if _has(t, "картхолдер", "wallet"): return ("Аксессуары", "Картхолдеры", None)
    if _has(t, "airtag", "smarttag", "трекер"): return ("Аксессуары", "Трекеры", None)
    if _has(t, "pencil", "stylus", "стилус"): return ("Аксессуары", "Стилусы", None)
    if _has(t, "магнитн", "магнит", "магсейф", "magsafe", "мышь", "magic mouse", "клавиатур", "keyboard"): return ("Аксессуары", "Прочее", None)
    if _has(src_cat, "аксессуар", "провода", "защитн"): return ("Аксессуары", "Прочее", None)

    return ("Прочее", None, None)
