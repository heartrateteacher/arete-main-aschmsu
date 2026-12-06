import os
import json
import re

def load_tooltips():
    filepath = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'tooltips.json')
    if not os.path.exists(filepath):
        print("File does not exist!")
        return {}
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data
    except Exception as e:
        print(f"Error reading tooltips: {e}")
        return {}

def normalize_keyword(kw):
    if not kw:
        return ''
    return ' '.join(kw.strip().split()).lower()

def normalize_keywords(keywords):
    if not keywords:
        return []
    parts = keywords.split(',')
    normalized = []
    for part in parts:
        kw = normalize_keyword(part)
        if kw:
            normalized.append(kw)
    return normalized


# === ДЕТЕКТОР ТИПОВ ЗАДАНИЙ ===
# Универсален для любых нумерованных заданий: ЕГЭ/ОГЭ профиль/база, 
# вступительные экзамены, контрольные работы и т.д.
# Возвращает список пар (count, type_num), где count может быть None.

def detect_task_types(user_text):
    """
    Извлекает из запроса пары (count, type_num).
    Возвращает [] если ничего не найдено — тогда работает старая логика RAG.
    
    Примеры:
      "10 задач типа 2 и 10 задач типа 5" → [(10, "2"), (10, "5")]
      "задание 4"                         → [(None, "4")]
      "задания 2 и 5"                     → [(None, "2"), (None, "5")]
      "сделай 15 задач на производную"    → []
      "№3 и №7"                           → [(None, "3"), (None, "7")]
      "5 штук №1 и 10 штук №8"            → [(5, "1"), (10, "8")]
    """
    if not user_text:
        return []
    
    text = user_text.lower()
    results = []
    seen = set()

    def add(count, type_num):
        if type_num and type_num not in seen:
            results.append((count, type_num))
            seen.add(type_num)

    # Pattern 1: "N задач/заданий/примеров/вариантов/штук [типа/задания/№] M"
    # "10 задач типа 2", "10 заданий №5", "5 штук задания 3"
    p1 = r'(\d+)\s*(?:задач|задани|пример|экземпляр|вариант|штук|упражнени)[а-я]*\s*(?:тип[а-я]*\s*|задани[а-я]*\s*|№\s*)?(\d+)'
    for m in re.finditer(p1, text):
        add(int(m.group(1)), m.group(2))

    # Pattern 2: "задание/задача/тип/номер/№ N" (без количества)
    # "задание 4", "тип 5", "№3", "номер 7"
    p2 = r'(?:задани[а-я]*|задач[а-я]*|тип[а-я]*|номер|№)\s*(\d+)'
    for m in re.finditer(p2, text):
        add(None, m.group(1))

    # Pattern 3: "задания/задачи/типа N и M" (два номера через "и")
    # "задания 2 и 5", "задачи 3 и 7", "типа 1 и 4"
    p3 = r'(?:задани[а-я]*|задач[а-я]*|тип[а-я]*)\s*(\d+)\s*и\s*(\d+)'
    for m in re.finditer(p3, text):
        add(None, m.group(1))
        add(None, m.group(2))

    # Pattern 4: "№N и №M" (два номера через "и" с символом №)
    p4 = r'№\s*(\d+)\s*и\s*№\s*(\d+)'
    for m in re.finditer(p4, text):
        add(None, m.group(1))
        add(None, m.group(2))

    return results
