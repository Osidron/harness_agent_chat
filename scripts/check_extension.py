"""An actual isolated Qdrant build with a synthetic document, never production data."""
import tempfile
from pathlib import Path
from qdrant_client import QdrantClient
from common import ROOT,load,write,digest
from rag.prepare import make
from rag.index import build_index,embedder,passage
from harness.engine import SYSTEM
def main():
    before=(ROOT/'data/index_manifest.json').read_bytes()
    system_before=digest(SYSTEM)
    source={'doc_id':'test-new-ingredient','source_version':'1','url':'https://example.invalid/synthetic','effective_date':'20260101','status':'active','products':[{'form':'TABLET'}],'route':'ORAL'}
    c=make(source,'Synthetic fixture','Synthetic fixture','warning','Synthetic test-only statement for a new ingredient. This is not medical information.')
    with tempfile.TemporaryDirectory(prefix='extension-',dir=ROOT/'runtime') as temp:
        path=Path(temp)
        build_index([c],path=path/'qdrant',manifest_path=path/'manifest.json')
        db=QdrantClient(path=str(path/'qdrant'))
        try:
            vector=embedder().encode(['query: synthetic test new ingredient'],normalize_embeddings=True)[0].tolist()
            found=db.query_points('labels',query=vector,limit=1).points
            assert found[0].payload['id']==c['id']
        finally:db.close()
    assert before==(ROOT/'data/index_manifest.json').read_bytes()
    assert digest(SYSTEM)==system_before
    assert not any(x['doc_id']==c['doc_id'] for x in load('data/chunks.json'))
    write('eval/extension-check.json',{'status':'pass','real_embeddings':True,'real_isolated_qdrant':True,'production_manifest_unchanged':True,'system_prompt_unchanged':True,'synthetic_only':True})
    print('Isolated new-document build/search without changing system prompt or production index: PASS')
if __name__=='__main__':main()
