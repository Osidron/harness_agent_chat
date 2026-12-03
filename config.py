import os
from common import ROOT

def load_env():
    p = ROOT / '.env'
    if p.exists():
        for line in p.read_text('utf-8-sig').splitlines():
            if line.strip() and not line.lstrip().startswith('#') and '=' in line:
                k,v = line.split('=',1)
                if k.strip() in {'MODEL_BASE_URL','MODEL_ID','MODEL_API_KEY','HF_HOME'}:
                    os.environ.setdefault(k.strip(), v.strip().strip('\"').strip("'"))

def model_config():
    load_env()
    return {k:os.getenv(k,'') for k in ['MODEL_BASE_URL','MODEL_ID','MODEL_API_KEY']}

MAX_STEPS = 12
DEADLINE = 60
CONFIG_VERSION = '1'
