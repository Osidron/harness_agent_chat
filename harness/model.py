"""Local-only OpenAI-compatible adapter. Never falls back to a paid cloud API."""
import asyncio, json, time
from urllib.parse import urlsplit
import requests
from config import model_config

class LocalLLM:
    def __init__(self):
        self.config = model_config(); self.usage = []
        url = urlsplit(self.config['MODEL_BASE_URL'])
        if url.scheme != 'http' or url.hostname not in {'localhost','127.0.0.1','::1'}:
            raise ValueError('Разрешен только локальный API модели.')
        if not self.config['MODEL_ID']: raise ValueError('Не задан MODEL_ID')
    async def __call__(self,messages,timeout):
        observations=[]
        for m in messages:
            try:
                parsed=json.loads(m['content'])
                if isinstance(parsed,dict) and 'data' in parsed: observations.append(parsed['data'])
            except (ValueError,TypeError): pass
        current=observations[-1] if observations else {}
        ids=[r['rule_id'] for r in current.get('records',[])]
        renal=next((x.get('renal') for x in reversed(observations) if x.get('renal')),None)
        def obj(props,req):return {'type':'object','properties':props,'required':req,'additionalProperties':False}
        refs=obj({'result_id':{'type':'string','enum':[renal['result_id']] if renal else ['not_available']},'field':{'type':'string','enum':['egfr_display','category_G','limitations']}},['result_id','field'])
        final=obj({'record_ids':{'type':'array','items':{'type':'string','enum':ids or ['not_available']},'maxItems':3 if ids else 0},'evidence_refs':{'type':'array','items':refs,'maxItems':3 if renal else 0},'open_questions':{'type':'array','items':{'type':'string','enum':['неполное покрытие','нет клинического контекста','нет креатинина','неоднозначное название','требуется проверка специалистом']},'maxItems':2}},['record_ids','evidence_refs','open_questions'])
        # A verified pair/constraint record already supplies the evidence. Rewriting
        # then adds no evidence; allow selection or abstention, not repeated search.
        final_schema=obj({'final':final},['final'])
        schema=final_schema if ids else {'oneOf':[final_schema,obj({'tool':{'const':'search'},'args':obj({'query':{'type':'string','maxLength':180}},['query'])},['tool','args'])]}
        def request():
            r = requests.post(self.config['MODEL_BASE_URL'].rstrip('/') + '/chat/completions', json={'model':self.config['MODEL_ID'],'messages':messages,'stream':False,'temperature':0,'max_tokens':500,'response_format':{'type':'json_schema','json_schema':{'name':'action','strict':True,'schema':schema}}},timeout=max(.1,timeout))
            r.raise_for_status(); result = r.json()
            self.usage.append(result.get('usage', {}))
            return result['choices'][0]['message']['content']
        return await asyncio.wait_for(asyncio.to_thread(request),timeout=timeout)

class ScriptedLLM:
    """Only deterministic tests. UI never selects this adapter."""
    def __init__(self,actions): self.actions=iter(actions); self.usage=[]
    async def __call__(self,messages,timeout):
        a = next(self.actions)
        return json.dumps(a(messages) if callable(a) else a,ensure_ascii=False)
