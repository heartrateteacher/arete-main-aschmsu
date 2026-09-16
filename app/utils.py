import os
import json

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