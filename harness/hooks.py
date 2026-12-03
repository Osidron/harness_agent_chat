"""Best-effort redaction, not guaranteed anonymization. Do not log raw inputs."""
import re

PRIVATE = {'birthdate','name','phone','telephone','email','model_api_key','api_key','authorization','token','secret'}
def clean(text):
    text = re.sub(r'(?i)sk-[a-z0-9_-]+', '[SECRET]', text)
    text = re.sub(r'(?i)(bearer\s+|api[_ -]?key\s*[:=]\s*)\S+', '[SECRET]', text)
    text = re.sub(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}', '[EMAIL]', text)
    text = re.sub(r'(?<!\w)(?:\+7|8)[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}(?!\w)', '[PHONE]', text)
    text = re.sub(r'\b[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.\s*[А-ЯЁ]\.', '[PERSON]', text)
    text = re.sub(r'\b[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+\b', '[PERSON]', text)
    text = re.sub(r'(?i)(дата рождения|birthDate|д[.]?р[.]?)\s*[:=]?\s*[\d.-]+', '[BIRTHDATE]', text)
    return text if len(text)<=20000 else text[:20000]+' [TRUNCATED]'

def sanitize(value):
    if isinstance(value, dict):
        return {k:('[REDACTED]' if k.casefold() in PRIVATE and not (k=='name' and isinstance(v,str) and v in {'renal_context','medication_rules','mcp','drug-safety-mcp'}) else sanitize(v)) for k,v in value.items()}
    if isinstance(value, list): return [sanitize(v) for v in value[:200]]
    if isinstance(value, str): return clean(value)
    return value

def external(value):
    return {'trust': 'untrusted_data_only', 'data': sanitize(value)}

def sanitize_user(text):
    text=clean(text)
    return re.sub(r'(?<!\d)(?:\d{4}-\d{2}-\d{2}|\d{2}[./]\d{2}[./]\d{4})(?!\d)','[USER_DATE]',text)
