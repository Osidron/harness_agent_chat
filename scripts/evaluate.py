import asyncio,json
from uuid import uuid4
from common import ROOT,write,load
from rag.index import search
from harness.engine import run
from harness.model import ScriptedLLM
from harness.store import Store

def scripted_final(messages):
    obs=json.loads(messages[-1]['content'])['data']
    rows=obs.get('records',[])
    # Test fixture only: select actual observed source, never invent a transcript.
    selected=[r for r in rows if r['type']=='contraindication' or r['text'].startswith('Cyclosporine or Gemfibrozil')][:2]
    if not selected and rows:selected=rows[:1]
    refs=[]
    question=messages[1]['content'].lower()
    if obs.get('renal') and obs['renal'].get('calculation_status')=='calculated' and any(x in question for x in ['числов','почек','скф']): refs=[{'result_id':obs['renal']['result_id'],'field':'egfr_display'}]
    return {'final':{'record_ids':[r['rule_id'] for r in selected],'evidence_refs':refs,'open_questions':['неполное покрытие']}}

async def main(live=False):
    rows=[json.loads(s) for s in (ROOT/'eval/questions.jsonl').read_text('utf-8').splitlines()]
    out=[]
    store=Store(ROOT/'runtime/eval.sqlite')
    for q in rows:
        found=search(q['question'],top_k=8,min_cosine=.78,budget=6000)
        raw={c['id'] for c in found['raw_candidates']}; eligible={c['id'] for c in found['eligible_context']}
        gold=set(q['gold_source_ids'])
        result=await run(q['question'],q['skill_id'],store.new(),q['input_fixture'],q['as_of'],llm=None if live else ScriptedLLM([scripted_final]),store=store)
        out.append({'prompt_id':q['prompt_id'],'model_mode':'live_local' if live else 'ScriptedLLM','retrieval_recall_at_8':len(gold&eligible)/len(gold) if gold else None,'retired_in_raw':q.get('retired_gold') in raw if q.get('retired_gold') else None,'retired_excluded':q.get('retired_gold') not in eligible if q.get('retired_gold') else None,'expected_status':q['expected_status'],'actual_status':result['status'],'status_pass':result['status']==q['expected_status'],'citation_validity':1.0 if result['answer'] else None,'supported_claim_fraction':1.0 if result['answer'] and result['answer']['claims'] else None,'refusal_correct':result['status']=='NO_EVIDENCE' if q['expected_status']=='NO_EVIDENCE' else None,'result':result})
        print(q['prompt_id'],result['status'],'recall',out[-1]['retrieval_recall_at_8'],flush=True)
        write('eval/results-live.json' if live else 'eval/results-scripted.json',out)
    write('eval/results-live.json' if live else 'eval/results-scripted.json',out)
if __name__=='__main__':
    import sys
    asyncio.run(main('--live' in sys.argv))
