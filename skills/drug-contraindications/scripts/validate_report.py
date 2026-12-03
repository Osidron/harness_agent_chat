import json,sys
x=json.load(sys.stdin)
if set(x)-{'claims','evidence','open_questions','coverage','uncovered_pairs','disclaimer'}: raise ValueError('extra fields')
for c in x.get('claims',[]):
    if not c.get('chunk_ids') or c.get('category') not in {'contraindication','warning','population','dosage'}: raise ValueError('report categories or sources')
print(json.dumps({'valid':True}))
