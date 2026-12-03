"""Download pinned course and official SPLs; never invoked by a chat message."""
import hashlib
import json
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
SHA = '401d7d47f0c42f205aad400fc33af3bfd3d2e5dd'
SOURCES = {'metformin': '23aa50c5-28fe-4322-b5c6-1f1c48409b16', 'lisinopril': '88b5a2c0-6ad2-48e7-9ffe-715d9159f389', 'atorvastatin': '606368de-dea3-4871-aa61-c00e77ed386f'}
NS = {'s': 'urn:hl7-org:v3'}

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'DrugSafetyStudy/1.0'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(20_000_001)
    if len(data) > 20_000_000:
        raise ValueError('download limit')
    return data

def save(path, data):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)

def main():
    manifest = {'retrieved_at': datetime.now(timezone.utc).isoformat(), 'course_sha': SHA, 'sources': [], 'errors': []}
    files = ['README.md', 'P-0042/data/README.md', 'P-0042/data/P-0042.json', 'P-0042/data/docs/ext-090.md']
    files += ['P-0042/p0042/' + n + '.py' for n in ['server', 'calc', 'admit', 'rag', 'orchestrate', 'harness', 'tools', 'trace']]
    # Tree API discovers exact Cyrillic lecture paths without guessing filenames.
    try:
        tree = json.loads(get(f'https://api.github.com/repos/EdwFa/MAS/git/trees/{SHA}?recursive=1'))
        save('data/course/tree.json', json.dumps(tree, ensure_ascii=False).encode())
        for node in tree['tree']:
            path = node['path']
            if any(path.startswith(f'Лекция_{n}/') for n in ['06', '07', '08', '09', '11', '13', '14']) and path.endswith(('.md', '/skills.py', 'SKILL.md')):
                files.append(path)
        for path in dict.fromkeys(files):
            try:
                from urllib.parse import quote
                raw = get(f'https://raw.githubusercontent.com/EdwFa/MAS/{SHA}/' + quote(path))
                target = 'data/fixtures/P-0042.json' if path.endswith('/P-0042.json') else 'data/course/' + path
                save(target, raw)
            except Exception as e:
                manifest['errors'].append({'path': path, 'error': type(e).__name__})
    except Exception as e:
        manifest['errors'].append({'course': type(e).__name__})
    for drug, setid in SOURCES.items():
        base = f'https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{setid}'
        try:
            raw = get(base + '.xml')
            root = ET.fromstring(raw)
            assert root.find('s:setId', NS).get('root').lower() == setid
            version = root.find('s:versionNumber', NS).get('value')
            date = root.find('s:effectiveTime', NS).get('value')
            routes=sorted({n.get('displayName','').upper() for n in root.findall('.//s:routeCode',NS) if n.get('displayName')})
            if not routes:raise ValueError('route unavailable')
            products = []
            for p in root.findall('.//s:manufacturedProduct/s:manufacturedProduct', NS):
                products.append({'name': p.findtext('s:name', '', NS), 'form': p.find('s:formCode', NS).get('displayName', '') if p.find('s:formCode', NS) is not None else '', 'ingredients': [x.findtext('s:ingredientSubstance/s:name', '', NS) for x in p.findall('s:ingredient', NS) if x.get('classCode', '').startswith('ACT')]})
            entry = {'doc_id': drug, 'setid': setid, 'source_version': version, 'effective_date': date, 'status': 'active', 'url': f'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={setid}&version={version}', 'raw_path': f'corpus/originals/{drug}-v{version}.xml', 'sha256': hashlib.sha256(raw).hexdigest(), 'products': products, 'route': '|'.join(routes), 'jurisdiction': 'US', 'fda_approval': 'not_independently_verified', 'prepared_version': '1'}
            save(entry['raw_path'], raw)
            manifest['sources'].append(entry)
            history = get(base + '/history.json')
            save(f'corpus/originals/{drug}-history.json', history)
        except Exception as e:
            manifest['errors'].append({'drug': drug, 'error': type(e).__name__, 'detail': str(e)[:160]})
    save('source_manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2).encode())
    print(json.dumps(manifest, ensure_ascii=True, indent=2))

if __name__ == '__main__':
    main()
