from common import load

def check_citations(final, eligible, results, run_id, chat_id, case_id):
    """Only exact approved source quotes. Semantic drift is rejected by construction."""
    if set(final) != {'claims','evidence_refs','open_questions'}: raise ValueError('final schema')
    if not isinstance(final['claims'],list) or not isinstance(final['evidence_refs'],list): raise ValueError('final schema')
    allowed_questions = {'неполное покрытие','нет клинического контекста','нет креатинина','неоднозначное название','требуется проверка специалистом'}
    if not isinstance(final['open_questions'],list) or any(x not in allowed_questions for x in final['open_questions']): raise ValueError('unverified free text')
    context = {c['id']:c for c in eligible}
    source = {r['id']:r for r in load('data/rules.json')}
    rendered = []
    for claim in final['claims']:
        if set(claim) != {'text','chunk_ids','result_id','record_id'}: raise ValueError('claim schema')
        if not claim['chunk_ids'] or not all(i in context and context[i]['status']=='active' for i in claim['chunk_ids']): raise ValueError('foreign/retired citation')
        result = results.get(claim['result_id'])
        if not result or result['run_id']!=run_id or result.get('_chat_id')!=chat_id or result.get('_case_id')!=case_id: raise ValueError('foreign result')
        record = next((r for r in result.get('records',[]) if r['rule_id']==claim['record_id']),None)
        if not record or record['source_chunk_ids'] != claim['chunk_ids'] or record['id'] not in source: raise ValueError('record binding')
        canonical = source[record['id']]
        if any(record.get(k)!=canonical.get(k) for k in ['text','source_version','source_url','type','category','drug_ids','rows','translation_ru']): raise ValueError('record tampered')
        if claim['text'] != canonical['text']: raise ValueError('unsupported paraphrase/numeric fact')
        if any(context[i]['source_version'] != record['source_version'] for i in claim['chunk_ids']): raise ValueError('version mismatch')
        rendered.append({'category': record['type'], 'text':record['text'], 'translation_ru':record.get('translation_ru'), 'chunk_ids':claim['chunk_ids'],'source_url':record['source_url'],'source_version':record['source_version'],'table_id':record.get('table_id'),'rows':record.get('rows',[]),'result_id':result['result_id']})
    refs=[]
    for ref in final['evidence_refs']:
        if set(ref) != {'result_id','field'}: raise ValueError('evidence schema')
        r=results.get(ref['result_id'])
        if not r or r['run_id']!=run_id or r.get('_chat_id')!=chat_id or r.get('_case_id')!=case_id: raise ValueError('foreign evidence')
        if ref['field'] not in {'egfr_display','category_G','age','lab','medications','input_refs','limitations'} or ref['field'] not in r: raise ValueError('unknown evidence field')
        refs.append({'result_id':ref['result_id'],'field':ref['field'],'value':r[ref['field']],'unit':r.get('unit') if ref['field']=='egfr_display' else None})
    if not rendered and not refs: raise ValueError('empty final')
    return {'claims':rendered,'evidence':refs,'open_questions':final['open_questions']}
