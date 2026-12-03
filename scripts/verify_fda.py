"""Cross-reference SPL application IDs against official Drugs@FDA API."""
import json,urllib.parse,urllib.request
from defusedxml import ElementTree as ET
from common import load,write,ROOT
def main():
    m=load('source_manifest.json')
    for s in m['sources']:
        if s['status']!='active':continue
        root=ET.parse(ROOT/s['raw_path']).getroot()
        ids=sorted({n.get('extension') for n in root.findall('.//{urn:hl7-org:v3}approval/{urn:hl7-org:v3}id') if n.get('root')=='2.16.840.1.113883.3.150'})
        checks=[]
        for app in ids:
            url='https://api.fda.gov/drug/drugsfda.json?'+urllib.parse.urlencode({'search':f'application_number:"{app}"'})
            try:
                with urllib.request.urlopen(url,timeout=20) as r:data=json.load(r)
                write(f'corpus/originals/{app}-drugsfda.json',data)
                exact=[a for a in data.get('results',[]) if a['application_number']==app]
                checks.append({'application':app,'url':url,'status':'application_found' if exact else 'no_exact_match','products':[{k:p.get(k) for k in ['brand_name','dosage_form','route','active_ingredients','marketing_status']} for a in exact for p in a.get('products',[])]})
            except Exception as e:checks.append({'application':app,'url':url,'status':'unavailable','error_type':type(e).__name__})
        s['fda_cross_reference']=checks
        s['fda_approval']='application_found_product_match_requires_review' if any(c['status']=='application_found' for c in checks) else 'not_independently_verified'
    write('source_manifest.json',m)
    print([(s['doc_id'],s.get('fda_approval')) for s in m['sources']])
if __name__=='__main__':main()
