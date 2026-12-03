"""Fallback from unavailable openFDA to official Drugs@FDA application pages."""
import urllib.request,re,hashlib
from html.parser import HTMLParser
from common import load,write,ROOT

class Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[]
    def handle_data(self,data):self.parts.append(data)

def main():
    m=load('source_manifest.json')
    for s in m['sources']:
        if s['status']!='active':continue
        app=s.get('fda_cross_reference',[{}])[0].get('application')
        if not app:continue
        url=f'https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo={app[-6:]}'
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'DrugSafetyStudy/1.0'})
            with urllib.request.urlopen(req,timeout=20) as r:raw=r.read(8_000_000)
            p=ROOT/f'corpus/originals/{app}-drugsfda.html';p.write_bytes(raw)
            parser=Text();parser.feed(raw.decode('utf-8',errors='replace'))
            text=' '.join(' '.join(parser.parts).split())
            product=s['products'][0]
            expected=product['ingredients'][0].replace(' TRIHYDRATE','')
            normalized=text.upper()
            matched=app[-6:] in normalized and expected in normalized and 'TABLET;ORAL' in normalized.replace(' ','') and 'Approval' in text
            s['fda_page_cross_reference']={'url':url,'raw_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'application':app,'ingredient':expected,'dosage_form_route':'TABLET;ORAL','status':'application_ingredient_form_route_matched' if matched else 'requires_review','scope':'Сопоставление базового продукта по ANDA, веществу, таблеткам и пероральному пути; не подтверждает идентичность конкретной переупакованной редакции FDA label.'}
            if matched:s['fda_approval']='application_ingredient_form_route_matched'
        except Exception as e:s['fda_page_cross_reference']={'url':url,'status':'unavailable','error_type':type(e).__name__,'http_code':getattr(e,'code',None)}
    write('source_manifest.json',m)
    print([(s['doc_id'],s.get('fda_page_cross_reference',{}).get('status')) for s in m['sources']])
if __name__=='__main__':main()
