from pathlib import Path
import subprocess,json,hashlib
d=Path(__file__).parent;p=d.parent;release=p/'CDI发布/PC八作地图双语_20261230'
def list7z(path):
 t=subprocess.check_output(['7z','l','-slt','-sccUTF-8',str(path)]).decode('utf8','replace').replace('\r\n','\n');t=t.split('----------',1)[1]
 a={}
 for block in t.split('\n\n'):
  row={}
  for l in block.splitlines():
   if ' = ' in l:k,v=l.split(' = ',1);row[k]=v
  if row.get('Path') and row.get('CRC'):a[row['Path']]=(row['Size'],row['CRC'])
 return a
def shaf(path):return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
rows=[]
for g,n in [('link','link-faces-of-evil-static-recomp'),('wand','zelda-wand-of-gamelon-static-recomp'),('FOER','FOER v1.4.2 (zh-CN)'),('WOGR','WOGR v1.4.2 (zh-CN)')]:
 if g in ('link','wand'):
  old=p/'CDI发布/CD-i 四作社区重编译'/f'{n}.rar';new=release/f'{n}_地图双语.rar';want=json.loads((d/f'{g}-recomp-proof.json').read_text())['target_sha256']
 else:
  old=p/'CDI发布/PC八作终审_20261230'/f'{n}_语音终审.rar';new=release/f'{n}_语音终审_地图双语.rar';want=json.loads((d/'candidate'/g/'map_patch.json').read_text())['candidate_sha']
 a,b=list7z(old),list7z(new); assert set(a)==set(b),(g,set(a)^set(b))
 diff=[k for k in a if a[k]!=b[k]];assert len(diff)==1,(g,diff)
 k=diff[0];assert k.endswith('.bin' if g in ('link','wand') else g+'.exe')
 h=hashlib.sha256(); q=subprocess.Popen(['7z','x','-so',str(new),k],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 while (buf:=q.stdout.read(1024*1024)):h.update(buf)
 assert q.wait()==0 and h.hexdigest()==want,(g,h.hexdigest(),want)
 t=subprocess.run(['7z','t','-bd',str(new)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert t.returncode==0
 rows.append({'game':g,'archive':new.name,'archive_sha256':shaf(new),'old_member_count':len(a),'new_member_count':len(b),'changed_member':k,'old_crc':a[k],'new_crc':b[k],'actual_extracted_sha256':h.hexdigest(),'test_exit':t.returncode})
 print(g,new.name,rows[-1]['archive_sha256'],flush=True)
(release/'RAR独立验证.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')

