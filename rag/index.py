import os
os.environ.setdefault('HF_HOME', str(__import__('pathlib').Path(__file__).resolve().parents[1] / '.cache/huggingface'))
import re
import uuid
from functools import lru_cache
from common import ROOT, load, write, digest

MODEL = 'intfloat/multilingual-e5-small'
def tokens(s): return re.findall(r'\w+', s.lower())
def passage(c):
    aliases=load('data/catalog.json').get(c['doc_id'],[c['doc_id']])
    category={'contraindication':'противопоказания','warning':'предупреждения ограничения','interaction':'взаимодействия препаратов','population':'специальные группы пациентов','dosage':'применение ограничения функции почек'}[c['category']]
    return ' '.join(aliases)+' '+category+' '+c['title']+' '+c['text']

@lru_cache(maxsize=1)
def embedder():
    import torch
    torch.set_num_threads(2)
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(str(ROOT / '.cache/e5') if (ROOT / '.cache/e5').exists() else MODEL, local_files_only=True)

def build_index(chunks=None, path=None, manifest_path=None):
    from qdrant_client import QdrantClient, models
    chunks = load('data/chunks.json') if chunks is None else chunks
    model = embedder()
    usable, excluded = [], []
    for c in chunks:
        n = len(model.tokenizer.encode('passage: ' + passage(c)))
        if n > 512:
            excluded.append({'id': c['id'], 'reason': 'embedding_token_limit', 'tokens': n})
        else: usable.append(c)
    vectors = model.encode(['passage: ' + passage(c) for c in usable], normalize_embeddings=True, show_progress_bar=True)
    db = QdrantClient(path=str(path or ROOT / 'runtime/qdrant'))
    try:
        if db.collection_exists('labels'): db.delete_collection('labels')
        db.create_collection('labels', vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE))
        db.upsert('labels', [models.PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, c['id'])), vector=v.tolist(), payload=c) for c, v in zip(usable, vectors)])
    finally: db.close()
    write(manifest_path or 'data/index_manifest.json', {'version': digest(usable), 'corpus_version': load('release.yaml')['corpus_version'] if path is None else digest(chunks), 'embedder': MODEL, 'revision': load('data/embedder_manifest.json'), 'chunks': len(usable), 'excluded': excluded})
    print('Indexed', len(usable), 'excluded', len(excluded))

def search(query, top_k=8, min_cosine=0.78, budget=6000, mode='hybrid', ingredients=None):
    from qdrant_client import QdrantClient, models
    from rank_bm25 import BM25Okapi
    if not 1 <= top_k <= 30 or not 0 <= min_cosine <= 1 or not 500 <= budget <= 20000 or mode not in {'hybrid', 'dense'}:
        raise ValueError('invalid search settings')
    meta = load('data/index_manifest.json')
    if meta['corpus_version'] != load('release.yaml')['corpus_version']: raise ValueError('stale index')
    from clinical_mcp.logic import normalize
    detected=normalize(query)
    ingredients=ingredients or detected or None
    query=query+' '+' '.join(detected)
    vector = embedder().encode(['query: ' + query], normalize_embeddings=True)[0].tolist()
    db = QdrantClient(path=str(ROOT / 'runtime/qdrant'))
    try:
        all_points, _ = db.scroll('labels', limit=10000, with_payload=True, with_vectors=True)
        filt=models.Filter(must=[models.FieldCondition(key='ingredient_ids',match=models.MatchAny(any=ingredients))]) if ingredients else None
        scored=db.query_points('labels',query=vector,query_filter=filt,limit=10000,with_payload=False).points
    finally: db.close()
    items = [p for p in all_points if not ingredients or set(p.payload['ingredient_ids']) & set(ingredients)]
    if not items: return {'raw_candidates': [], 'eligible_context': [], 'settings': locals_settings(top_k, min_cosine, budget, mode)}
    score_map={str(p.id):p.score for p in scored}
    cosine = [score_map[str(p.id)] for p in items]
    dense = sorted(range(len(items)), key=lambda i: cosine[i], reverse=True)
    lexical_scores = BM25Okapi([tokens(passage(p.payload)) for p in items]).get_scores(tokens(query))
    lexical = sorted(range(len(items)), key=lambda i: lexical_scores[i], reverse=True)
    rrf = {i: 1 / (60 + rank) for rank, i in enumerate(dense, 1)}
    if mode == 'hybrid':
        for rank, i in enumerate(lexical, 1): rrf[i] += 1 / (60 + rank)
    order = sorted(rrf, key=rrf.get, reverse=True)
    raw, eligible, used = [], [], 0
    for i in order[:max(top_k * 4, 30)]:
        c = dict(items[i].payload, cosine=cosine[i], rrf=rrf[i])
        reason = 'retired' if c['status'] != 'active' else 'below_cosine' if cosine[i] < min_cosine else 'top_k' if len(eligible) >= top_k else 'budget' if used + len(c['text']) > budget else None
        c['excluded_reason'] = reason
        raw.append(c)
        if reason is None: eligible.append(c); used += len(c['text'])
    return {'raw_candidates': raw, 'eligible_context': eligible, 'settings': locals_settings(top_k, min_cosine, budget, mode), 'index_version': meta['version']}

def locals_settings(top_k, min_cosine, budget, mode): return dict(top_k=top_k, min_cosine=min_cosine, budget=budget, mode=mode)

if __name__ == '__main__':
    import argparse, json
    p = argparse.ArgumentParser(); p.add_argument('command', choices=['build_index', 'search']); p.add_argument('query', nargs='?', default=''); p.add_argument('--top-k', type=int, default=8); p.add_argument('--min-cosine', type=float, default=.78)
    a = p.parse_args()
    if a.command == 'build_index': build_index()
    else: print(json.dumps(search(a.query, a.top_k, a.min_cosine), ensure_ascii=False, indent=2))
