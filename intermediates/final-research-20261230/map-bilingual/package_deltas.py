from pathlib import Path
import subprocess,hashlib,json,shutil
d=Path(__file__).parent;p=d.parent;release=p/'CDI发布/PC八作地图双语_20261230';out=release/'补丁与源码更新';out.mkdir(exist_ok=True)
s=Path(__import__("os").environ["MAP_QA"])
def shaf(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
pairs=[]
for g,n in [('link','link-faces-of-evil-static-recomp'),('wand','zelda-wand-of-gamelon-static-recomp')]:
 a=next((p/n/'rom').glob('*.bin'));b=next((s/g/'rom').glob('*.bin'));pairs.append((g,a,b))
 # locally derived source manifest from original team's source patch
 q=p/'原版汉化研究_20261227/DOT_FOE_WOG_STYLE_MAP_20261230'
 shutil.copyfile(q/f'{g}_map_bilingual_payload.json',out/f'{g}_map_bilingual_payload.json')
 shutil.copyfile(d/f'{g}-recomp-proof.json',out/f'{g}-recomp-proof.json')
for g in ['FOER','WOGR']:
 a=p/'DOT_PC8_FOE_WOG_FINAL_AUDIT_20261230/FINAL_PC_REMAKES'/g/(g+'.exe');b=d/'candidate'/g/(g+'.exe');pairs.append((g,a,b));shutil.copyfile(d/'candidate'/g/'map_patch.json',out/f'{g}-map_patch.json')
q=p/'原版汉化研究_20261227/DOT_FOE_WOG_STYLE_MAP_20261230'
shutil.copyfile(q/'bilingual_maps.py',out/'bilingual_maps.py')
manifest=[]
for g,a,b in pairs:
 for typ,f,t in [('apply',a,b),('undo',b,a)]:
  delta=out/f'{g}-map-{typ}.xdelta'
  subprocess.run(['xdelta3','-e','-1','-A','-s',str(f),str(t),str(delta)],check=True)
  q=subprocess.Popen(['xdelta3','-d','-c','-s',str(f),str(delta)],stdout=subprocess.PIPE)
  h=hashlib.sha256()
  while (buf:=q.stdout.read(1024*1024)):h.update(buf)
  assert q.wait()==0 and h.hexdigest()==shaf(t)
  manifest.append({'game':g,'direction':typ,'source_sha256':shaf(f),'target_sha256':shaf(t),'patch_sha256':shaf(delta),'patch_size':delta.stat().st_size})
 print(g,'apply/undo pass',flush=True)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
