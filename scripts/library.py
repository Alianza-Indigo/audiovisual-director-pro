#!/usr/bin/env python3
"""Index the actual checked-out source library without copying it elsewhere."""
import argparse,json,pathlib,sqlite3,subprocess,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
LOCK=json.loads((ROOT/'sources.lock.json').read_text())
DB=ROOT/'library.sqlite3'
EXT={'.md','.txt','.json','.js','.mjs','.ts','.tsx','.py','.html','.css','.yaml','.yml','.toml','.glsl','.svg'}
def build():
    temp=DB.with_suffix('.tmp')
    temp.unlink(missing_ok=True)
    with sqlite3.connect(temp) as c:
        c.execute('CREATE VIRTUAL TABLE docs USING fts5(repo UNINDEXED,path,title,body)')
        c.execute('CREATE TABLE inventory(repo,path,sha,PRIMARY KEY(repo,path))')
        for s in LOCK:
            root=ROOT/s['path']
            def git(*args):return subprocess.check_output(['git','-C',str(root),*args])
            assert git('rev-parse','HEAD').decode().strip()==s['commit']
            rows=0
            for raw in git('ls-tree','-r','-z','HEAD').split(b'\0'):
                if not raw:continue
                meta,p=raw.split(b'\t',1);mode,kind,sha=meta.decode().split()
                if kind!='blob':continue
                path=p.decode();f=root/path;rows+=1
                assert f.exists() or f.is_symlink(),path
                c.execute('INSERT INTO inventory VALUES(?,?,?)',(s['repo'],path,sha))
                if mode=='120000' or not f.is_file() or f.suffix.lower() not in EXT or f.stat().st_size>5_000_000:continue
                try:body=f.read_text(encoding='utf-8')
                except UnicodeError:continue
                c.execute('INSERT INTO docs VALUES(?,?,?,?)',(s['repo'],path,f.stem,body))
            assert rows==s['files'],(s['repo'],rows)
        report=c.execute('SELECT repo,count(*) FROM inventory GROUP BY repo').fetchall()
        count=c.execute('SELECT count(*) FROM docs').fetchone()[0]
    temp.replace(DB)
    print(json.dumps({'files':dict(report),'searchable_documents':count},indent=2))
def search(query):
    terms=re.findall(r'\w+',query)
    if not terms:return
    with sqlite3.connect('file:'+str(DB)+'?mode=ro',uri=True) as c:
        for row in c.execute("SELECT repo,path,snippet(docs,3,'[',']','...',20) FROM docs WHERE docs MATCH ? ORDER BY rank LIMIT 20",(' OR '.join('"'+t+'"' for t in terms),)):
            print(json.dumps(dict(zip(('repo','path','snippet'),row)),ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('index','search'));p.add_argument('query',nargs='?',default='');a=p.parse_args()
    build() if a.mode=='index' else search(a.query)
