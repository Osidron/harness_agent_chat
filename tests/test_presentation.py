import json,sqlite3
import pytest
from harness.store import Store
from ui.presentation import source_html,notices,technical_export,SAFETY,answer_text

def test_display_keeps_medical_negation_and_centralizes_boilerplate():
    text=answer_text({'translation_ru':'Начинать применение не рекомендуется. Это справочное положение инструкции.'})
    assert text=='Начинать применение не рекомендуется.'
    assert 'не является диагнозом' in notices({'answer':{'evidence':[{'field':'category_G','value':'G3b'}]}})

def test_source_escapes_text_and_rejects_unsafe_link():
    source=source_html({'text':'<script>alert(1)</script>','source_url':'javascript:alert(1)','source_version':'1','chunk_ids':['x']})
    assert '<details' in source and '<summary>Источник</summary>' in source
    assert '<script>' not in source and 'javascript:' not in source
    assert '&lt;script&gt;' in source

def test_export_is_complete_and_redacted_and_notices_unified():
    result={'status':'COMPLETE','run_id':'run','api_key':'secret','answer':{'open_questions':['нет клинического контекста'],'uncovered_pairs':[],'claims':[],'evidence':[]},'retrieval':{'raw_candidates':[{'id':'x'}]},'mcp_exchange':[{'method':'tools/call'}],'usage':[{'total_tokens':25}]}
    payload=technical_export(result,'chat',1,'drug-interactions','вопрос')
    assert json.loads(json.dumps(payload))['result']['retrieval']==result['retrieval']
    assert payload['result']['api_key']=='[REDACTED]'
    assert notices(result).count(SAFETY)==1

def test_legacy_db_migration_rename_delete_restore_and_pending(tmp_path):
    path=tmp_path/'old.sqlite'
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE chats(id TEXT PRIMARY KEY,title TEXT,created REAL)')
        c.execute('INSERT INTO chats VALUES(?,?,?)',('old','Старый чат',1))
    s=Store(path);other=s.new()
    s.add('old','user','синтетический вопрос','drug-interactions','run')
    pid=s.ask('old',{'doc_ids':['metformin']})
    s.rename('old','Переименованный чат')
    assert dict(Store(path).chats())['old']=='Переименованный чат'
    s.delete('old')
    assert 'old' not in dict(Store(path).chats()) and other in dict(s.chats())
    assert s.pending('old')[0]['state']=='DENIED'
    s.restore('old')
    assert len(s.messages('old'))==1 and s.pending('old')[0]['state']=='DENIED'
    for bad in ['   ','x'*121]:
        with pytest.raises(ValueError):s.rename('old',bad)
    assert s.decide('old',pid,True,lambda args:pytest.fail('Denied action executed'))=='DENIED'
