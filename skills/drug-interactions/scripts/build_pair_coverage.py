import json,sys,itertools
x=json.load(sys.stdin)
if set(x)-{'drug_ids','case_id','as_of','run_id','renal','catalog'}: raise ValueError('extra fields')
print(json.dumps({'pairs':list(itertools.combinations(sorted(set(x['drug_ids'])),2)),'clinical_conclusions':False}))
