import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def load(path):
    return json.loads((ROOT / path).read_text('utf-8'))
def write(path, obj):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
