"""
Настройки бизнес-логики KTV Store. Меняй тут — код трогать не надо.
"""

# ---- НАЦЕНКА по категориям, % ----
# Проверяется по порядку, первое совпадение выигрывает. Ключ ищется в названии категории.
MARKUP_RULES = [
    # Samsung A-серия и FE — повышенная маржа (рынок даёт +8-10%)
    (("samsung a", "galaxy a", " a5", " a3", " a1", " fe", "s25 fe", "s25fe"), 7),
    # Аксессуары / мелочь
    (("аксессуар", "кабел", "стекл", "стёкл", "провод", "адаптер", "зарядк", "adapter",
      "чехол", "power bank", "powerbank", "картхолдер", "пакет", "коробк", "муляж"), 18),
    # MacBook / iPad — дорогая техника
    (("macbook", "ipad", "mac mini", "imac"), 5),
    # Apple Watch / AirPods / наушники
    (("watch", "airpods", "buds", "наушник", "jbl", "marshall", "beats", "bose"), 5),
    # Dyson / приставки
    (("dyson", "playstation", "ps5", "приставк", "xbox", "nintendo", "steam deck"), 4),
    # iPhone и Samsung флагманы
    (("iphone", "samsung", "galaxy s", "galaxy z", "z fold", "z flip", "s26", "s25", "s24"), 3),
]
MARKUP_DEFAULT = 15        # всё, что не попало в правила
ROUND_TO = 100             # округление итоговой цены до, ₽
MIN_MARKUP_RUB = 300       # минимальная наценка в рублях (перебивает %, если % дал меньше)


def markup_pct(category: str) -> int:
    cat = (category or "").lower()
    for keys, pct in MARKUP_RULES:
        if any(k in cat for k in keys):
            return pct
    return MARKUP_DEFAULT


def apply_markup(category: str, buy: int) -> int:
    pct = markup_pct(category)
    sell = buy * (1 + pct / 100)
    if sell - buy < MIN_MARKUP_RUB:
        sell = buy + MIN_MARKUP_RUB
    return int(round(sell / ROUND_TO) * ROUND_TO)


# ---- РЕГИОНЫ ----
# iPhone: код Apple -> (флаг, заметка). Заполняется по гайду поставщика.
REGION_CODE = {
    "J/A":  ("🇯🇵", "Япония"),
    "ZA/A": ("🇦🇪", "ОАЭ"),
    "LL/A": ("🇺🇸", "США"),
    "HN/A": ("🇮🇳", "Индия"),
    "ZP/A": ("🇭🇰", "Гонконг"),
    "CH/A": ("🇨🇳", "Китай"),
}
# Samsung: последняя буква SM-кода -> (флаг, регион). Ты просил обязательно.
SAMSUNG_REGION = {
    "N": ("🇰🇷", "Корея"),
    "B": ("🌍", "Глобал"),
    "U": ("🇺🇸", "США"),
    "0": ("🇨🇳", "Китай"),
    "W": ("🇨🇦", "Канада"),
}


def region_label(text: str) -> str:
    """Определяет регион по коду Apple (J/A) или SM-коду Samsung (SM-S931N)."""
    if not text:
        return ""
    # Apple
    m = __import__("re").search(r"\b([A-Z]{1,3}/[A-Z])\b", text)
    if m and m.group(1) in REGION_CODE:
        flag, name = REGION_CODE[m.group(1)]
        return f"{flag} {name}"
    # Samsung SM-код: буква/цифра после SM-Xxxx
    m = __import__("re").search(r"SM-[A-Z]\d{3}([A-Z0-9])", text.upper())
    if m and m.group(1) in SAMSUNG_REGION:
        flag, name = SAMSUNG_REGION[m.group(1)]
        return f"{flag} {name}"
    # уже готовый флаг-эмодзи в тексте — вернём как есть
    flags = "".join(__import__("re").findall(r"[\U0001F1E6-\U0001F1FF]{2}", text))
    return flags
