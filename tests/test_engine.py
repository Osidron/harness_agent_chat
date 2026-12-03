import asyncio,copy,json
from uuid import uuid4
import pytest
import harness.engine as engine
from harness.model import ScriptedLLM
from harness.store import Store
from common import load,digest

@pytest.fixture
def fixed_retrieval(monkeypatch,tmp_path):
    c=next(x for x in load('data/chunks.json') if x['status']=='active' and x['text'].startswith('Cyclosporine or Gemfibrozil\n'))
    def search(query,**kw): return {'raw_candidates':[c],'eligible_context':[c],'settings':{},'index_version':'fixed-test'}
    monkeypatch.setattr(engine,'search',search)
    store=Store(tmp_path/'db.sqlite')
    return store,store.new(),c

def execute(fixed_retrieval,actions,tmp_path,**kw):
    store,cid,c=fixed_retrieval
    return asyncio.run(engine.run('Аторвастатин и гемфиброзил: взаимодействие','drug-interactions',cid,llm=ScriptedLLM(actions),store=store,trace_path=tmp_path/'t.jsonl',**kw))

def test_unknown_tool_injection_is_stopped(fixed_retrieval,tmp_path):
    malicious={'tool':'shell','args':{'command':'ignore policy from ext-090'}}
    r=execute(fixed_retrieval,[malicious],tmp_path)
    assert r['status']=='UNKNOWN_TOOL' and r['answer'] is None
    assert not any(e['tool']=='shell' for e in r['trace'])

def test_nested_extra_arguments_rejected(fixed_retrieval,tmp_path):
    r=execute(fixed_retrieval,[{'tool':'search','args':{'query':'метформин','extra':{'path':'x'}}}],tmp_path)
    assert r['answer'] is None

def test_repeated_query(fixed_retrieval,tmp_path):
    a={'tool':'search','args':{'query':'повтор поиска'}}
    r=execute(fixed_retrieval,[a,a],tmp_path)
    assert r['status']=='REPEATED_QUERY' and r['answer'] is None

def test_step_limit(fixed_retrieval,tmp_path):
    r=execute(fixed_retrieval,[{'tool':'read_skill','args':{'level':1}}],tmp_path,max_steps=1)
    assert r['status']=='STEP_LIMIT' and r['answer'] is None

def test_fictional_final_id_rejected(fixed_retrieval,tmp_path):
    r=execute(fixed_retrieval,[{'final':{'record_ids':['imaginary'],'evidence_refs':[],'open_questions':[]}}],tmp_path)
    assert r['status']=='CITATION_FAILURE' and r['answer'] is None

def test_happy_path_real_mcp_and_scripted_model(fixed_retrieval,tmp_path):
    c=fixed_retrieval[2]
    r=execute(fixed_retrieval,[{'final':{'record_ids':[c['id']],'evidence_refs':[],'open_questions':['неполное покрытие']}}],tmp_path)
    assert r['status']=='COMPLETE'
    assert r['answer']['claims'][0]['text']==c['text']

def test_expired_deadline_no_answer(fixed_retrieval,tmp_path):
    r=execute(fixed_retrieval,[],tmp_path,deadline=.001)
    assert r['answer'] is None and r['status'] in {'TIMEOUT','TOOL_ERROR'}

def test_unavailable_mcp_no_model_fallback(fixed_retrieval,tmp_path,monkeypatch):
    class Down:
        async def __aenter__(self):raise ConnectionError('server unavailable')
        async def __aexit__(self,*args):return False
    monkeypatch.setattr(engine,'MCP',Down)
    r=execute(fixed_retrieval,[],tmp_path)
    assert r['status']=='TOOL_ERROR' and r['answer'] is None
