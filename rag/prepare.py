"""SPL structural extraction; original XML remains authoritative."""
import re
from functools import lru_cache
from defusedxml import ElementTree as ET
from common import ROOT, load, write, digest

NS = {'s': 'urn:hl7-org:v3'}
@lru_cache(maxsize=1)
def translations():
    return load('data/translations.json') if (ROOT/'data/translations.json').exists() else {}
CATEGORIES = {'34070-3': 'contraindication', '43685-7': 'warning', '34073-7': 'interaction', '42228-7': 'population', '34068-7': 'dosage'}
def text(node):
    return ' '.join(' '.join(node.itertext()).split())

def prepare():
    chunks = []
    for source in load('source_manifest.json')['sources']:
        raw = (ROOT / source['raw_path']).read_bytes()
        import hashlib
        if hashlib.sha256(raw).hexdigest() != source['sha256']:
            raise ValueError('source checksum mismatch')
        root = ET.fromstring(raw)
        doc_chunks = []
        for sec in root.findall('.//s:section', NS):
            code = sec.find('s:code', NS)
            if code is None or code.get('code') not in CATEGORIES:
                continue
            category = CATEGORIES[code.get('code')]
            title = text(sec.find('s:title', NS)) if sec.find('s:title', NS) is not None else category
            # Include nested subsections, carrying their own heading and parent section.
            for sub in [sec] + sec.findall('.//s:section', NS):
                heading = text(sub.find('s:title', NS)) if sub.find('s:title', NS) is not None else title
                for body in sub.findall('s:text', NS):
                    blocks = []
                    for child in body:
                        if child.tag.rsplit('}',1)[-1]=='list':
                            blocks.extend(child.findall('s:item',NS))
                        else: blocks.append(child)
                    if not blocks:
                        blocks = [body]
                    for block in blocks:
                        if block.tag.rsplit('}', 1)[-1] == 'table':
                            tables = [block]
                        else:
                            tables = block.findall('.//s:table', NS)
                        if tables:
                            for table in tables:
                                table_id = f"{source['doc_id']}-v{source['source_version']}-table-" + digest(text(table))[:12]
                                headers = [text(x) for x in table.findall('.//s:th', NS)]
                                groups, group = [], []
                                for ri, row in enumerate(table.findall('.//s:tr', NS)):
                                    cells = [text(x) for x in row if x.tag.rsplit('}', 1)[-1] in {'td', 'th'}]
                                    if not cells: continue
                                    if len(cells)==1 and group:
                                        groups.append(group); group=[]
                                    group.append({'row_id':f'{table_id}-r{ri}','cells':cells,'exact_text':' | '.join(cells)})
                                if group: groups.append(group)
                                for group in groups:
                                    doc_chunks.append(make(source,title,heading,category,'\n'.join(r['exact_text'] for r in group),table_id=table_id,rows=group,headers=headers,parent_id=table_id))
                        elif text(block):
                            doc_chunks.append(make(source, title, heading, category, text(block)))
        # Stable content IDs prevent duplicates caused by repeated SPL sections.
        unique = {c['id']: c for c in doc_chunks}
        write(f"corpus/prepared/{source['doc_id']}-v{source['source_version']}.json", list(unique.values()))
        chunks.extend(unique.values())
    write('data/chunks.json', chunks)
    write('data/rules.json', [{**c, 'rule_id': c['id'], 'source_chunk_ids': [c['id']], 'drug_ids': [c['doc_id']], 'type': c['category']} for c in chunks if c['status'] == 'active'])
    write('release.yaml', {'corpus_version': digest(chunks), 'prepared_version': '1', 'prompt_version': 'extractive-1', 'embedder': 'intfloat/multilingual-e5-small'})
    print(f'{len(chunks)} structural chunks; {sum(c["status"] == "retired" for c in chunks)} archived')

def make(source, title, heading, category, body, **extra):
    key = digest([source['doc_id'], source['source_version'], heading, body, extra])[:20]
    cid=f"{source['doc_id']}-v{source['source_version']}-{key}"
    ru=translations().get(cid)
    return {'id': cid, 'doc_id': source['doc_id'], 'source_url': source['url'], 'source_section': title, 'source_version': source['source_version'], 'date': source['effective_date'], 'status': source['status'], 'title': heading, 'text': body, 'original_en': body, 'translation_ru': ru, 'translation_status': 'editorial_translation' if ru else 'pending_review', 'content_hash': digest(body), 'ingredient_ids': [source['doc_id']], 'form': source['products'][0]['form'], 'route': source['route'], 'jurisdiction': 'US', 'category': category, **extra}

if __name__ == '__main__': prepare()
