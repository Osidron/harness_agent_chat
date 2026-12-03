import json, os, re, subprocess, sys
from common import ROOT, digest, load
from .hooks import sanitize
import yaml

def scan():
    out = {}
    for p in (ROOT / 'skills').glob('*/SKILL.md'):
        _, front, body = p.read_text('utf-8').split('---',2)
        meta = yaml.safe_load(front)
        if meta['name'] != p.parent.name: raise ValueError('skill name mismatch')
        out[meta['name']] = {'name':meta['name'],'description':meta['description'],'body':body,'dir':p.parent}
    return out
def catalog(): return [{k:s[k] for k in ['name','description']} for s in scan().values()]
def read_skill(skill,level=2):
    s = scan()[skill]
    return sanitize({k:s[k] for k in (['name','description'] if level == 1 else ['name','description','body'])})
def run_script(skill,script,payload,chat_id):
    s = scan()[skill]
    if not re.fullmatch('[a-f0-9]{32}', chat_id): raise ValueError('invalid sandbox')
    allowed = {'drug-interactions':{'normalize_drugs.py','build_pair_coverage.py'},'drug-contraindications':{'check_context.py','validate_report.py'}}
    if script not in allowed[skill]: raise ValueError('script not allowed')
    base = (s['dir'] / 'scripts').resolve()
    if not base.is_relative_to((ROOT/'skills').resolve()) or not s['dir'].resolve().is_relative_to((ROOT/'skills').resolve()): raise ValueError('junction escaped skills')
    p = (base / script).resolve()
    if not p.is_relative_to(base) or p.parent != base: raise ValueError('script escaped')
    approved = load('data/approved_scripts.json')
    if approved.get(skill + '/' + script) != digest(p.read_text('utf-8')): raise ValueError('script changed')
    sandbox = ROOT / 'runtime/sandbox' / chat_id
    sandbox.mkdir(parents=True,exist_ok=True)
    env = {k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','TEMP','TMP'}}
    result = subprocess.run([sys.executable,'-I',str(p)], input=json.dumps(payload,ensure_ascii=True), text=True, capture_output=True, timeout=5,cwd=sandbox,env=env,encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    if result.returncode or len(result.stdout)>20000: raise ValueError('script failed/output limit')
    return sanitize(json.loads(result.stdout))
