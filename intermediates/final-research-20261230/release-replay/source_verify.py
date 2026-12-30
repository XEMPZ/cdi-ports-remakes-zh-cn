from pathlib import Path
import os,hashlib,json,subprocess,shutil
r=Path(os.environ['CDI_ROOT']); s=Path(os.environ['PC_RELEASE_QA']); e=s/'extracted'; repo=s/'repo'; p=repo/'patches/static-recomp'
h=lambda x:hashlib.file_digest(x.open('rb'),'sha256').hexdigest()
normalize=lambda x:x.read_bytes().replace(b'\r\n',b'\n')
proof=[]
for folder in p.iterdir():
 if not (folder/'changes.patch').exists():continue
 name=folder.name; local=r/name; fresh=s/'build-check'/name
 subprocess.run(['git','clone','--local','--no-hardlinks','--no-checkout',str(local),str(fresh)],check=True,stdout=subprocess.DEVNULL)
 commit=subprocess.check_output(['git','-C',str(local),'rev-parse','HEAD']).decode().strip()
 subprocess.run(['git','-C',str(fresh),'-c','core.autocrlf=false','checkout','--detach',commit],check=True,stdout=subprocess.DEVNULL)
 subprocess.run(['python',str(repo/'tools/apply_static_patches.py'),str(fresh),'--check'],check=True)
 subprocess.run(['python',str(repo/'tools/apply_static_patches.py'),str(fresh)],check=True)
 diff=subprocess.check_output(['git','-C',str(fresh),'diff','--name-only','HEAD']).decode().splitlines()
 comp=[]
 for item in diff:
  a=fresh/item;b=e/name/item
  assert b.exists(),b
  assert normalize(a)==normalize(b),item
  comp.append(item)
 for f in folder.rglob('*'):
  if f.is_file() and f.name!='changes.patch':
   rel=f.relative_to(folder);a=fresh/rel;b=e/name/rel;assert a.exists() and b.exists()
   assert normalize(a)==normalize(b) if f.suffix in ('.c','.h','.txt') else h(a)==h(b),rel
   comp.append(str(rel).replace('\\','/'))
 assert normalize(fresh/'runtime/gpu_preference.h')==normalize(e/name/'runtime/gpu_preference.h')
 comp.append('runtime/gpu_preference.h')
 row={'project':name,'upstream_commit':commit,'source_files_reconstructed':len(comp),'file_names':comp,'source_replay_verified':True,'formal_executable_sha256':{x.name:h(x) for x in (e/name).glob('*.exe')},'formal_disc_sha256':{x.name:h(x) for x in (e/name/'rom').glob('*.bin')},'formal_subtitles_sha256':h(e/name/'subtitles.txt')}
 proof.append(row);print(name,len(comp),'source files match formal runtime')
(repo/'docs/static-source-replay-20261230.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
