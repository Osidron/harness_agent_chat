"""Explicit preparation step. Runtime never silently downloads or substitutes vectors."""
import os
from common import ROOT, write
os.environ['HF_HOME'] = str(ROOT / '.cache/huggingface')
from huggingface_hub import snapshot_download
revision = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
snapshot_download('intfloat/multilingual-e5-small', revision=revision, local_dir=ROOT / '.cache/e5', allow_patterns=['*.json', '*.safetensors', '*.txt', '*.model', '1_Pooling/*'])
write('data/embedder_manifest.json', {'model': 'intfloat/multilingual-e5-small', 'revision': revision})
print(revision)
