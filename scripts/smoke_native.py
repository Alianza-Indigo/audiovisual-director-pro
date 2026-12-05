#!/usr/bin/env python3
"""Exercise original rendering entrypoints in isolated working copies; no original audio."""
import json, os, pathlib, shutil, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=ROOT/'sources'
engine=sys.argv[1]
OUTPUT=ROOT/'qa'/engine
OUTPUT.mkdir(parents=True,exist_ok=True)
VIDEO=OUTPUT/'video.mp4'
chrome=shutil.which('google-chrome') or shutil.which('chromium')
if not chrome: raise SystemExit('Chrome not found')
env=dict(os.environ,CHROME_PATH=chrome,MG_CHROME=chrome,MG_GPU_ARGS='--use-angle=swiftshader --enable-unsafe-swiftshader --no-sandbox',PLAYWRIGHT_CHROME=chrome,LEMO_ANGLE='swiftshader')
def run(*args,cwd=None):
    print('+',*map(str,args),flush=True)
    subprocess.run(list(map(str,args)),cwd=cwd,env=env,check=True)
names={'lemo':'lemomo-ai/lemo-opuscar','mg':'Vincentwei1021/mg-styles-15','character':'JohnHeibel/ClaudeAnimationBase','pdoom':'mexicat/pdoom-video','painted':'JohnHeibel/PDoomVideo'}
work=ROOT/'work'/engine
shutil.copytree(SOURCE/names[engine],work,ignore=shutil.ignore_patterns('.git','node_modules'),dirs_exist_ok=False)
if engine in ('character','painted'):
    # Keep external font requests out of headless CI; use installed font fallbacks.
    import re
    html=work/'studio.html'
    html.write_text(re.sub(r'<link[^>]+href="https://fonts\.googleapis\.com/[^"]+"[^>]*>','',html.read_text()))
    renderer=work/'render.mjs'
    code=renderer.read_text()
    assert "waitUntil: 'networkidle0'" in code
    renderer.write_text(code.replace("waitUntil: 'networkidle0'","waitUntil: 'domcontentloaded', timeout: 120000").replace("timeout: 60000","timeout: 180000"))
if engine in ('lemo','mg'):
    run('npm','install','--ignore-scripts','--no-audit','--no-fund',cwd=work)
    page=work/'director-test'
    page.mkdir()
    (page/'index.html').write_text("""<!doctype html><html><body style="margin:0;background:#182c46;overflow:hidden"><canvas width="1920" height="1080" id="c"></canvas><script>
const ctx=c.getContext('2d');window.DUR=1;window.DEMO={width:1920,height:1080,fps:24,duration:1};window.render=window.renderAt=t=>{ctx.fillStyle='#182c46';ctx.fillRect(0,0,1920,1080);ctx.fillStyle='#b4ded0';ctx.beginPath();ctx.arc(960+200*Math.sin(t*Math.PI),540,120,0,Math.PI*2);ctx.fill();ctx.fillStyle='white';ctx.font='60px sans-serif';ctx.fillText('Alianza Indigo',100,150)};window.render(0);window.READY=window.__ready=true;</script></body></html>""")
    if engine=='lemo':
        run('node','core/render/video.mjs','director-test','--size','1920x1080','--fps','24','--workers','1','--out',VIDEO,cwd=work)
    else:
        run('node','harness/render.mjs','director-test','--fps','24','--duration','1','--workers','1','--noaudio','--out',VIDEO,cwd=work)
elif engine=='character':
    run('npm','ci','--ignore-scripts','--no-audit','--no-fund',cwd=work)
    run('node','render.mjs','--clip','--range=0:0.5','--fps=24','--soft-gl','--chrome='+chrome,'--out='+str(VIDEO),cwd=work)
elif engine=='pdoom':
    app=work/'app'
    run('bun','install','--ignore-scripts',cwd=app)
    script=app/'scripts/render.ts'
    s=script.read_text()
    assert "'--use-angle=metal'" in s
    script.write_text(s.replace("'--use-angle=metal'","'--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'"))
    run('bun','scripts/render.ts','video','--from','0','--to','0.5','--fps','24','--workers','1','--samples','1','--noaudio','--out',VIDEO,cwd=app)
elif engine=='painted':
    run('npm','ci','--ignore-scripts','--no-audit','--no-fund',cwd=work)
    script=work/'render.mjs';s=script.read_text()
    assert "'--use-angle=d3d11'" in s
    script.write_text(s.replace("'--use-angle=d3d11'","'--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'"))
    run('node','render.mjs','--frames=0:0.5','--workers=1','--fps=24','--chrome='+chrome,cwd=work)
    run('ffmpeg','-nostdin','-y','-framerate','24','-i','out/frames/f%05d.jpg','-an','-c:v','libx264','-pix_fmt','yuv420p',VIDEO,cwd=work)
run('ffmpeg','-nostdin','-v','error','-xerror','-i',VIDEO,'-f','null','-')
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(VIDEO)]))
v=next(s for s in probe['streams'] if s['codec_type']=='video')
assert int(v['width'])>0 and int(v['height'])>0 and float(probe['format']['duration'])>0
assert not any(s['codec_type']=='audio' for s in probe['streams'])
(OUTPUT/'report.json').write_text(json.dumps({'engine':engine,'source':names[engine],'decoded':True,'width':v['width'],'height':v['height'],'duration':probe['format']['duration'],'visual_review':'not performed by CI'},indent=2))
print((OUTPUT/'report.json').read_text())
