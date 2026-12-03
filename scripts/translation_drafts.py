"""Local free NMT preparation. Drafts never enter RAG, MCP or displayed answers."""
import json,os,re,sys
from common import ROOT,load,write,digest
os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')

def main():
    import torch
    torch.set_num_threads(4)
    from huggingface_hub import HfApi,snapshot_download
    repo='Helsinki-NLP/opus-mt-en-ru'
    manifest_path=ROOT/'data/translation_model_manifest.json'
    revision=load('data/translation_model_manifest.json')['revision'] if manifest_path.exists() else HfApi().model_info(repo).sha
    path=ROOT/'.cache/translation-en-ru'
    if not (path/'pytorch_model.bin').exists():
        snapshot_download(repo,revision=revision,local_dir=path,allow_patterns=['*.json','*.spm','pytorch_model.bin','*.txt'])
    write('data/translation_model_manifest.json',{'model':repo,'revision':revision,'license':'Apache-2.0','execution':'local_cpu','status':'machine_draft_not_clinically_reviewed'})
    if '--download-only' in sys.argv:return
    from transformers import MarianTokenizer,AutoModelForSeq2SeqLM
    # SentencePiece's native Windows file loader mishandles some Cyrillic paths.
    # Load verified local model bytes instead of copying assets outside workspace.
    import sentencepiece
    import transformers.models.marian.tokenization_marian as marian
    from pathlib import Path
    def load_spm_bytes(filename,kwargs):
        return sentencepiece.SentencePieceProcessor(model_proto=Path(filename).read_bytes(),**kwargs)
    marian.load_spm=load_spm_bytes
    tokenizer=MarianTokenizer.from_pretrained(path,local_files_only=True)
    model=AutoModelForSeq2SeqLM.from_pretrained(path,local_files_only=True).eval()
    chunks=load('data/chunks.json');out=[]
    split=lambda s:list(filter(None,re.split(r'(?<=[.!?])\s+(?=[A-Z])|\n',s)))
    parts_by_chunk={c['id']:split(c['text']) for c in chunks}
    cache=load('runtime/translation-cache.json') if (ROOT/'runtime/translation-cache.json').exists() else {}
    pending=sorted({p for parts in parts_by_chunk.values() for p in parts if digest(p) not in cache},key=lambda p:len(tokenizer.encode(p)))
    if any(len(tokenizer.encode(p))>500 for p in pending):raise ValueError('Translation input too long; preserve full original for review')
    for i in range(0,len(pending),8):
        batch=pending[i:i+8]
        encoded=tokenizer(batch,return_tensors='pt',padding=True)
        with torch.inference_mode():ids=model.generate(**encoded,max_length=512,num_beams=1)
        for original,translated in zip(batch,tokenizer.batch_decode(ids,skip_special_tokens=True)):cache[digest(original)]=translated
        write('runtime/translation-cache.json',cache)
        print('Translated sentences',min(i+8,len(pending)),'/',len(pending),flush=True)
    for i,c in enumerate(chunks):
        ru=' '.join(cache[digest(p)] for p in parts_by_chunk[c['id']])
        numbers=lambda s:re.findall(r'(?<!\w)\d+(?:[.,]\d+)?',s)
        out.append({'chunk_id':c['id'],'original_en':c['text'],'translation_ru':ru,'status':'machine_draft_not_clinically_reviewed','numeric_literals_preserved':numbers(c['text'])==[x.replace(',','.') for x in numbers(ru)],'source_version':c['source_version'],'source_url':c['source_url'],'translation_model_revision':revision})
        if i%20==0:print('Translation drafts',i+1,'/',len(chunks),flush=True)
    for s in load('source_manifest.json')['sources']:
        prefix=s['doc_id']+'-v'+s['source_version']+'-'
        write(f"corpus/translations/{s['doc_id']}-v{s['source_version']}.ru.json",[r for r in out if r['chunk_id'].startswith(prefix)])
    write('eval/translation-preparation.json',{'status':'drafts_prepared','chunks':len(out),'numeric_literal_check_pass':sum(r['numeric_literals_preserved'] for r in out),'drafts_used_in_answers':False,'reviewed_translations':len(load('data/translations.json'))})
    print('All drafts stored separately; no active index, rules or answer changed.',flush=True)
if __name__=='__main__':main()
