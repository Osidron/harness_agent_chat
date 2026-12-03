import json,sys,datetime
x=json.load(sys.stdin)
if set(x)-{'drug_ids','case_id','as_of','run_id','renal','catalog'}: raise ValueError('extra fields')
datetime.date.fromisoformat(x['as_of'])
r=x.get('renal')
if r and any(r.get(k)!=x.get(k) for k in ['case_id','as_of','run_id']): raise ValueError('foreign context')
print(json.dumps({'context_valid':True,'context_present':bool(r),'missing':r.get('missing',[]) if r else ['синтетический случай не подключен']},ensure_ascii=True))
