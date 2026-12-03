"""Only a human-approved staging download; active corpus is not overwritten."""
import urllib.request
from uuid import uuid4
from common import load, ROOT, digest
from harness.hooks import sanitize

def prepare_update(args):
    if set(args)!={'doc_ids'} or not isinstance(args['doc_ids'],list): raise ValueError('invalid update')
    allowed={s['doc_id']:s for s in load('source_manifest.json')['sources'] if s['status']=='active'}
    if any(d not in allowed for d in args['doc_ids']): raise ValueError('source not allowed')
    staging=ROOT/'runtime/staging'/uuid4().hex; staging.mkdir(parents=True)
    result=[]
    for doc in args['doc_ids']:
        s=allowed[doc]
        url=f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{s['setid']}.xml"
        with urllib.request.urlopen(url,timeout=10) as r: raw=r.read(20_000_001)
        if len(raw)>20_000_000: raise ValueError('size')
        from defusedxml import ElementTree as ET
        root=ET.fromstring(raw)
        if root.find('{urn:hl7-org:v3}setId').get('root')!=s['setid']: raise ValueError('product mismatch')
        # Sanitize before any possible preview; the original is quarantined, not displayed.
        preview=sanitize(' '.join(root.itertext()))
        (staging/f'{doc}.xml').write_bytes(raw)
        result.append({'doc_id':doc,'status':'staged_for_review','preview_hash':digest(preview)})
    return {'staged':result,'active_index_changed':False}
