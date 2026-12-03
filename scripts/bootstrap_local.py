"""Portable CPU llama.cpp and pinned official Qwen GGUF; all files project-local."""
import json,os,subprocess,time,urllib.request,zipfile,hashlib
from common import ROOT,write

def get(url):
    with urllib.request.urlopen(url,timeout=30) as r: return json.load(r)
def main():
    base=ROOT/'.cache/llama';base.mkdir(parents=True,exist_ok=True)
    exe=base/'llama-server.exe'
    if not exe.exists():
        release=get('https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b12957')
        a=next(a for a in release['assets'] if 'bin-win-cpu-x64.zip' in a['name'])
        archive=base/'llama.zip'
        print('Downloading llama.cpp',release['tag_name'],a['size'],flush=True)
        urllib.request.urlretrieve(a['browser_download_url'],archive)
        with archive.open('rb') as f: checksum=hashlib.file_digest(f,'sha256').hexdigest()
        expected=a.get('digest','').removeprefix('sha256:')
        if expected and checksum!=expected: raise ValueError('release digest')
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if not (base/name).resolve().is_relative_to(base.resolve()): raise ValueError('zip path escape')
            z.extractall(base)
        write('data/local_runtime_manifest.json',{'version':release['tag_name'],'sha256':checksum,'url':a['browser_download_url']})
    repo='Qwen/Qwen2.5-1.5B-Instruct-GGUF'; revision='91cad51170dc346986eccefdc2dd33a9da36ead9'
    from huggingface_hub import hf_hub_download
    print('Downloading pinned Qwen GGUF',flush=True)
    model=hf_hub_download(repo,'qwen2.5-1.5b-instruct-q4_k_m.gguf',revision=revision,local_dir=ROOT/'.cache/local-model')
    with open(model,'rb') as f:model_hash=hashlib.file_digest(f,'sha256').hexdigest()
    write('data/local_model_manifest.json',{'repo':repo,'revision':revision,'file':'qwen2.5-1.5b-instruct-q4_k_m.gguf','sha256':model_hash,'license':'Apache-2.0','runtime':'llama.cpp CPU','model_id':'qwen2.5-1.5b-instruct'})
    start_server(exe,model)

def start_server(exe=None,model=None):
    exe=exe or ROOT/'.cache/llama/llama-server.exe'
    model=model or ROOT/'.cache/local-model/qwen2.5-1.5b-instruct-q4_k_m.gguf'
    try:
        get('http://127.0.0.1:11434/health'); print('Local server already ready'); return
    except Exception: pass
    logpath=ROOT/'runtime/model-server.log';logpath.parent.mkdir(parents=True,exist_ok=True)
    with logpath.open('ab') as log:
        p=subprocess.Popen([str(exe),'-m',str(model),'--alias','qwen2.5-1.5b-instruct','--host','127.0.0.1','--port','11434','-c','8192','-t','4','--parallel','1','--no-webui'],stdout=log,stderr=log,cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    write('runtime/model_process.json',{'pid':p.pid})
    for _ in range(60):
        try:
            get('http://127.0.0.1:11434/health'); print('Local CPU model ready',flush=True);return
        except Exception:
            if p.poll() is not None: raise RuntimeError('model server exited; see runtime/model-server.log')
            time.sleep(1)
    raise TimeoutError('model load')
if __name__=='__main__': main()
