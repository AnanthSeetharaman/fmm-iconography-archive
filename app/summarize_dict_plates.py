import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

data = json.load(open('backend/data/dict_raw_plates.json', encoding='utf-8'))
for d in data:
    snip = ' '.join(d['ocr'].split())[:80]
    print(f"P{d['slide_number']:02d} | {d['id']} | Title: {d['title']}")
    print(f"   OCR: {snip}")
