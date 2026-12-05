#!/usr/bin/env python3
import hashlib,json,pathlib,subprocess,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'source-artifacts';OUT.mkdir(exist_ok=True)
# Preserve original byte content of source, documentation, configuration, and
# vector/structured assets. Do not export typefaces or example audio/video.
EXT={'.md','.txt','.json','.jsonc','.js','.mjs','.cjs','.ts','.tsx','.jsx','.py','.html','.htm','.css','.scss','.yaml','.yml','.toml','.glsl','.frag','.vert','.svg','.xml','.csv','.srt','.vtt','.sh','.ps1','.bat','.rst','.ini','.cfg','.sql','.lock','.wgsl','.vue','.svelte','.ipynb','.rs','.go','.c','.h','.cpp','.hpp','.java','.kt','.rb','.lua','.wasm','.obj','.gltf','.glb','.png','.jpg','.jpeg','.webp','.hdr','.exr'}
for item in json.loads((ROOT/'sources.lock.json').read_text()):
    name=item['repo']; source=ROOT/item['path']; dest=OUT/(name.replace('/','--')+'.zip')
    def git(*args):return subprocess.check_output(['git','-C',str(source),*args])
    assert git('rev-parse','HEAD').decode().strip()==item['commit']
    kept=[];omitted=[]
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for raw in git('ls-tree','-r','-z','HEAD').split(b'\0'):
            if not raw:continue
            meta,path=raw.split(b'\t',1);mode,kind,sha=meta.decode().split();p=path.decode()
            f=source/p
            if kind!='blob' or mode=='120000' or not f.is_file():
                omitted.append({'path':p,'reason':'nonregular'});continue
            ext=f.suffix.lower()
            # Avoid embedded example media, fonts, and large binary demo assets.
            # Small images/models may be required by renderer source.
            if ext not in EXT and not f.name.upper().startswith(('LICENSE','NOTICE','COPYING','CREDITS','README')) and f.name not in ('.gitignore','.gitattributes','.gitmodules','Makefile','Dockerfile'):
                omitted.append({'path':p,'reason':'not source or supported asset'});continue
            if ext in {'.png','.jpg','.jpeg','.webp','.hdr','.exr','.glb'} and f.stat().st_size>1_000_000:
                omitted.append({'path':p,'reason':'large media asset'});continue
            if f.stat().st_size>12_000_000:
                omitted.append({'path':p,'reason':'large file'});continue
            data=f.read_bytes()
            if data.startswith(b'version https://git-lfs.github.com/spec/v1') or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=sha:
                omitted.append({'path':p,'reason':'working bytes differ from Git blob'});continue
            if ext in {'.svg','.xml'} and (b'<font-face' in data or b'data:font/' in data):
                omitted.append({'path':p,'reason':'embedded typeface'});continue
            z.writestr(p,data);kept.append({'path':p,'sha':sha,'bytes':len(data)})
        z.writestr('_director_snapshot.json',json.dumps({'repo':name,'commit':item['commit'],'original_count':item['files'],'included':kept,'omitted':omitted},ensure_ascii=False))
    assert len(kept)+len(omitted)==item['files']
    print(name,len(kept),len(omitted),dest.stat().st_size,flush=True)
