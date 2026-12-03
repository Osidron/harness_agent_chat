from common import load,write,ROOT
from defusedxml import ElementTree as ET
import hashlib
def main():
    m=load('source_manifest.json');checks=[];ns={'s':'urn:hl7-org:v3'}
    for s in m['sources']:
        raw=(ROOT/s['raw_path']).read_bytes();root=ET.fromstring(raw)
        assert hashlib.sha256(raw).hexdigest()==s['sha256']
        assert root.find('s:setId',ns).get('root')==s['setid']
        assert root.find('s:versionNumber',ns).get('value')==s['source_version']
        routes=sorted({n.get('displayName','').upper() for n in root.findall('.//s:routeCode',ns) if n.get('displayName')})
        assert routes==[s['route']]
        forms={p['form'] for p in s['products']}
        assert forms<={'TABLET','TABLET, FILM COATED'}
        assert all(any(s['doc_id'].upper() in ingredient.upper() for ingredient in p['ingredients']) for p in s['products'])
        checks.append({'doc_id':s['doc_id'],'version':s['source_version'],'routes_from_xml':routes,'forms':sorted(forms),'hash_setid_version_ingredient_check':'pass'})
    write('eval/source-audit.json',{'status':'pass','checks':checks})
    print('Four fixed SPL versions: checksum, setid, version, ingredients, tablet form and route PASS')
if __name__=='__main__':main()
