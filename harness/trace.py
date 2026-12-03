from datetime import datetime,timezone
import json,time
from pathlib import Path
from common import ROOT,load
from .hooks import sanitize

class Trace:
    def __init__(self,run,chat,skill,case,path=None):
        self.run,self.chat,self.skill,self.case=run,chat,skill,case
        self.events=[]; self.start=time.monotonic(); self.path=path or ROOT/'runtime/traces'/f'{run}.jsonl'
        self.last=self.start
    def event(self,step,status,tool=None,args=None,result=None,reason=None,component=None,event_type='turn'):
        from config import model_config
        now=time.monotonic()
        e=sanitize({'run_id':self.run,'chat_id':self.chat,'turn_id':f'{self.run}:{step}','timestamp':datetime.now(timezone.utc).isoformat(),'step':step,'skill_id':self.skill,'tool':tool,'sanitized_args':args,'sanitized_result':result,'duration_ms':round((now-self.last)*1000),'elapsed_ms':round((now-self.start)*1000),'status':status,'stop_reason':reason,'stopped_by':component,'event_type':event_type,'config_version':'1','prompt_version':'extractive-1','index_version':load('data/index_manifest.json')['version'] if (ROOT/'data/index_manifest.json').exists() else None,'model_version':model_config()['MODEL_ID']})
        self.last=now
        self.events.append(e); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.path.open('a',encoding='utf-8') as f: f.write(json.dumps(e,ensure_ascii=False)+'\n')
        return e
