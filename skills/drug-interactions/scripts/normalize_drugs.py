import json,sys
x=json.load(sys.stdin)
if set(x)-{'drug_ids','case_id','as_of','run_id','renal','catalog'}: raise ValueError('extra fields')
drugs=x['drug_ids']
if not isinstance(drugs,list) or any(d not in x['catalog'] for d in drugs): raise ValueError('unknown drug')
print(json.dumps({'drug_ids':sorted(set(drugs)),'duplicates':[d for d in set(drugs) if drugs.count(d)>1]}))
