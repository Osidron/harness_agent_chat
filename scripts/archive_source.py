import json, hashlib, zipfile, io
from copy import deepcopy
from prepare_sources import ROOT, NS, get, save, ET

def main():
    m = json.loads((ROOT / 'source_manifest.json').read_text('utf-8'))
    current = m['sources'][0]
    version = 14
    url = f"https://dailymed.nlm.nih.gov/dailymed/getFile.cfm?setid={current['setid']}&type=zip&version={version}"
    rawzip = get(url)
    z = zipfile.ZipFile(io.BytesIO(rawzip))
    raw = z.read(next(n for n in z.namelist() if n.lower().endswith('.xml')))
    root = ET.fromstring(raw)
    actual = root.find('s:versionNumber', NS).get('value')
    if actual != str(version):
        raise ValueError(f'archive returned version {actual}')
    old = deepcopy(current)
    old.update(source_version=actual, status='retired', url=url, effective_date=root.find('s:effectiveTime', NS).get('value'), raw_path=f'corpus/originals/metformin-v{actual}.xml', sha256=hashlib.sha256(raw).hexdigest())
    save(old['raw_path'], raw)
    m['sources'] = [s for s in m['sources'] if s['status'] != 'retired'] + [old]
    save('source_manifest.json', json.dumps(m, ensure_ascii=False, indent=2).encode())
    print('Official archive saved:', actual, old['sha256'])

if __name__ == '__main__': main()
