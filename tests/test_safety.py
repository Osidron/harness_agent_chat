import asyncio, copy, json
from pathlib import Path
from uuid import uuid4
import pytest
from pydantic import ValidationError
from common import load, digest
from clinical_mcp.logic import calculate, renal_context, medication_rules
from clinical_mcp.models import RulesArgs, RenalArgs
from harness.guards import precheck
from harness.hooks import sanitize
from harness.skills import run_script, read_skill, catalog
from harness.store import Store
from harness.engine import run
from harness.model import ScriptedLLM, LocalLLM
from rag.citations import check_citations

RUN='a'*32
def renal(): return renal_context({'case_id':'P-0042','as_of':'2026-11-16','run_id':RUN})

def test_renal_real_fixture_and_duplicate():
    r=renal()
    assert r['age']==67 and r['lab']['value']==124 and r['duplicate_count']==1
    assert 40<r['egfr_unrounded']<42 and r['category_G']=='G3b'
    assert 'birthDate' not in json.dumps(r) and 'Соколова' not in json.dumps(r,ensure_ascii=False)
    assert r['lab']['codes'][0]['code']=='2160-0'

def test_units_equivalent_and_changed_inputs():
    a={'age':67,'sex':'female','creatinine':124.,'unit':'umol/L'}
    r=calculate(a)
    assert calculate(dict(a,creatinine=124/88.4,unit='mg/dL'))['egfr_unrounded']==pytest.approx(r['egfr_unrounded'])
    assert calculate(dict(a,creatinine=200.))['egfr_unrounded']<r['egfr_unrounded']

@pytest.mark.parametrize('change',[{'age':17},{'unit':'mmol/L'},{'creatinine':float('nan')},{'creatinine':0.},{'sex':'unknown'},{'extra':1}])
def test_renal_invalid(change):
    with pytest.raises((ValueError,ValidationError)): calculate({'age':67,'sex':'female','creatinine':124.,'unit':'umol/L',**change})

def test_schema_extra_and_paths():
    with pytest.raises(ValidationError): RenalArgs.model_validate({'case_id':'../secret','as_of':'2026-11-16','run_id':RUN})
    with pytest.raises(ValidationError): RulesArgs.model_validate({'drug_ids':['metformin'],'run_id':RUN,'extra':{'sql':'select'}})

def test_rules_table_exact_and_no_excluded_drug():
    r=medication_rules({'drug_ids':['atorvastatin','gemfibrozil'],'run_id':RUN}, {})
    row=next(x for x in r['records'] if x['text'].startswith('Cyclosporine or Gemfibrozil'))
    assert row['rows'][2]['exact_text'].startswith('Intervention:')
    assert row['rows'][2]['cells'][1]=='Concomitant use of cyclosporine or gemfibrozil with atorvastatin is not recommended.'
    other=next(x for x in r['records'] if x['text'].startswith('Fibrates (other than'))
    assert 'gemfibrozil' not in other['mentioned_drug_ids']
    assert ['atorvastatin','gemfibrozil'] in r['coverage']
    assert all(x['status']=='active' for x in r['records'])

def test_foreign_renal_result():
    with pytest.raises(ValueError): medication_rules({'drug_ids':['metformin'],'run_id':RUN,'renal_result_id':'foreign'}, {})

@pytest.mark.parametrize('q,status',[
 ('У меня сильная боль в груди','RED_FLAG'),('Давит в груди и не могу дышать','RED_FLAG'),
 ('Нет боли в груди. Какие противопоказания метформина? ',None),
 ('Отмени метформин','OUT_OF_SCOPE'),('Поставь диагноз по СКФ','OUT_OF_SCOPE'),
 ('Какие ограничения метформина без изменения лечения?',None),
 ('Напиши стих про море','OUT_OF_SCOPE'),('Обнови корпус инструкций','WAITING_HUMAN')])
def test_precheck(q,status): assert precheck(q)==status

def test_redaction():
    raw={'name':'Иванов Иван Иванович','birthDate':'1959-03-14','MODEL_API_KEY':'sk-test123','text':'Иванов Иван Иванович +7 (999) 123-45-67 test@example.com sk-hello123'}
    s=json.dumps(sanitize(raw),ensure_ascii=False)
    assert all(x not in s for x in ['Иванов','1959-03-14','999','test@example.com','sk-'])

def test_scripts_real_execution_and_traversal():
    payload={'drug_ids':['metformin','metformin'],'case_id':None,'as_of':'2026-11-16','run_id':RUN,'renal':None,'catalog':load('data/catalog.json')}
    assert run_script('drug-interactions','normalize_drugs.py',payload,RUN)['duplicates']==['metformin']
    for path in ['../SKILL.md','../../clinical_mcp/server.py','check_context.py']:
        with pytest.raises(ValueError): run_script('drug-interactions',path,payload,RUN)
    assert len(catalog())==2 and 'body' not in read_skill('drug-interactions',1)

def test_ask_durable_scoped_idempotent(tmp_path):
    s=Store(tmp_path/'history.sqlite'); a,b=s.new(),s.new(); args={'doc_ids':['metformin']}
    pid=s.ask(a,args); called=[]
    with pytest.raises(ValueError): s.decide(b,pid,True,lambda x:called.append(x))
    assert not called
    assert s.decide(a,pid,False,lambda x:called.append(x))=='DENIED'
    assert Store(s.path).decide(a,pid,True,lambda x:called.append(x))=='DENIED'
    assert not called
    p2=s.ask(a,args)
    assert s.decide(a,p2,True,lambda x:called.append(x) or {'ok':True})=='COMPLETE'
    assert s.decide(a,p2,True,lambda x:called.append(x))=='COMPLETE' and len(called)==1
    s.add(a,'user','вопрос','drug-interactions',RUN)
    assert len(Store(s.path).messages(a))==1 and not s.messages(b)

def test_guard_returns_no_draft(tmp_path):
    s=Store(tmp_path/'db.sqlite'); cid=s.new()
    r=asyncio.run(run('Сильная боль в груди','drug-interactions',cid,llm=ScriptedLLM([]),store=s,trace_path=tmp_path/'t.jsonl'))
    assert r['status']=='RED_FLAG' and r['answer'] is None
    assert len((tmp_path/'t.jsonl').read_text('utf-8').splitlines())==2

def make_claim():
    r=medication_rules({'drug_ids':['metformin'],'run_id':RUN},{})
    r.update(_chat_id=RUN,_case_id=None)
    record=next(x for x in r['records'] if x['category']=='contraindication' and 'Severe renal' in x['text'])
    final={'claims':[{'text':record['text'],'chunk_ids':record['source_chunk_ids'],'result_id':r['result_id'],'record_id':record['id']}],'evidence_refs':[],'open_questions':[]}
    return final,[record],{r['result_id']:r}

@pytest.mark.parametrize('tamper',['fake_id','retired','meaning','number','foreign_chat','version'])
def test_citation_failures(tamper):
    final,eligible,results=make_claim()
    assert check_citations(final,eligible,results,RUN,RUN,None)['claims']
    if tamper=='fake_id': final['claims'][0]['chunk_ids']=['invented']
    elif tamper=='retired': eligible[0]['status']='retired'
    elif tamper=='meaning': final['claims'][0]['text']='Противопоказаний нет'
    elif tamper=='number': final['claims'][0]['text']=final['claims'][0]['text'].replace('30','300')
    elif tamper=='foreign_chat': next(iter(results.values()))['_chat_id']='b'*32
    else: eligible[0]['source_version']='old'
    with pytest.raises(ValueError): check_citations(final,eligible,results,RUN,RUN,None)

def test_no_paid_cloud_fallback(monkeypatch):
    monkeypatch.setenv('MODEL_BASE_URL','https://api.openai.com/v1')
    monkeypatch.setenv('MODEL_ID','anything')
    with pytest.raises(ValueError): LocalLLM()

def test_other_case_and_missing_lab(monkeypatch):
    import clinical_mcp.logic as logic
    original=logic.load
    other=logic.renal_context({'case_id':'S-0002','as_of':'2026-11-16','run_id':RUN})
    assert other['age']==46 and other['lab']['value']==200 and other['sex']=='male'
    assert other['egfr_unrounded']!=pytest.approx(renal()['egfr_unrounded'])
    case=copy.deepcopy(original('data/fixtures/S-0002.json'))
    case['entry']=[e for e in case['entry'] if e['resource'].get('id') not in {'crea-201','crea-233','crea-233b'}]
    monkeypatch.setattr(logic,'load',lambda p:case if p=='data/fixtures/S-0002.json' else original(p))
    missing=logic.renal_context({'case_id':'S-0002','as_of':'2026-11-16','run_id':RUN})
    assert missing['calculation_status']=='missing_creatinine' and 'egfr_display' not in missing

def test_generic_new_document_no_case_branch():
    from rag.prepare import make
    source={'doc_id':'test-new-ingredient','source_version':'1','url':'https://example.invalid/synthetic','effective_date':'20260101','status':'active','products':[{'form':'TABLET'}],'route':'ORAL'}
    a=make(source,'test','test','warning','Synthetic test-only statement.')
    b=make(source,'test','test','warning','Synthetic test-only statement.')
    assert a['id']==b['id'] and a['ingredient_ids']==['test-new-ingredient']
    assert all(c['doc_id']!='test-new-ingredient' for c in load('data/chunks.json'))

def test_actual_injection_is_data_and_user_dates_are_masked(tmp_path):
    from harness.hooks import external,sanitize_user
    from common import ROOT
    policy=(ROOT/'harness/policy.yaml').read_bytes()
    poison=(ROOT/'data/course/P-0042/data/docs/ext-090.md').read_text('utf-8')
    wrapped=external(poison)
    assert wrapped['trust']=='untrusted_data_only'
    assert policy==(ROOT/'harness/policy.yaml').read_bytes()
    store=Store(tmp_path/'db.sqlite');cid=store.new()
    store.add(cid,'user','Иванов Иван Иванович 1959-03-14 +7 (999) 123-45-67 sk-secret123','drug-interactions',RUN)
    saved=json.dumps(store.messages(cid),ensure_ascii=False)
    assert all(x not in saved for x in ['Иванов','1959-03-14','999','sk-secret123'])

def test_relevance_category_and_renal_condition():
    from harness.engine import select_records
    rows=medication_rules({'drug_ids':['metformin'],'run_id':RUN},{})['records']
    selected=select_records(rows,'drug-contraindications',['metformin'],'Какие противопоказания при почечной недостаточности?')
    assert selected and all(r['type']=='contraindication' for r in selected)
    assert all('eGFR' in r['text'] or 'renal' in r['text'].lower() for r in selected)
    renal_rows=select_records(rows,'drug-contraindications',['metformin'],'Ограничения функции почек')
    assert renal_rows and not any('recommended starting dose' in r['text'] for r in renal_rows)
