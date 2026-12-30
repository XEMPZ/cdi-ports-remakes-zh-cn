import json,hashlib,shutil
from pathlib import Path
p=Path(__file__).parent.parent
D=Path(__file__).parent
S=Path(__import__("os").environ["MAP_QA"])
Q=p/'原版汉化研究_20261227/DOT_FOE_WOG_STYLE_MAP_20261230'
def sha(b):return hashlib.sha256(b).hexdigest()
def shaf(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
for g,dirname,exe in [('link','link-faces-of-evil-static-recomp','linkfoe.exe'),('wand','zelda-wand-of-gamelon-static-recomp','wand_of_gamelon.exe')]:
 src=p/dirname;dest=S/g;dest.mkdir(parents=True,exist_ok=True);(dest/'rom').mkdir(exist_ok=True)
 j=json.loads((Q/f'{g}_map_bilingual_payload.json').read_text(encoding='utf8'))
 original=next((src/'rom').glob('*.bin')); assert shaf(original)==j['source_original_sha']
 target=dest/'rom'/original.name
 shutil.copyfile(original,target)
 allowed=set(j['allowed_LSN']); edits={}
 with target.open('r+b') as f:
  for e in j['payload_sectors']:
   n=e['lsn'];assert n in allowed
   f.seek(n*2352);b=f.read(2352);a=bytes.fromhex(e['payload_hex'])
   assert b[18]&0x20 and not b[18]&4 and b[2348:]==b'\0'*4
   assert sha(b[24:2348])==e['orig_payload_sha'] and sha(a)==e['new_payload_sha'] and len(a)==2324
   f.seek(n*2352+24);f.write(a)
   edits[n]=a
 count=0;h=hashlib.sha256();rev=hashlib.sha256();changed=0
 with original.open('rb') as old,target.open('rb') as new:
  for i in range(original.stat().st_size//2352):
   a=old.read(2352);b=new.read(2352);h.update(b)
   if a!=b: 
    assert i in edits and a[:24]==b[:24] and a[2348:]==b[2348:] and b[24:2348]==edits[i];count+=1;changed+=sum(x!=y for x,y in zip(a,b))
   rev.update(a if i in edits else b)
 assert rev.hexdigest()==j['source_original_sha'] and count==114
 for f in (src/exe, src/(exe[:-4]+'_hd.exe'),src/'subtitles.txt',src/'ui_strings.txt',src/'voice_map.bin',src/'font_atlas.rgba',next((src/'rom').glob('*.cue'))):
  out=dest/('rom' if f.suffix=='.cue' else '')/f.name
  shutil.copyfile(f,out);assert shaf(f)==shaf(out)
 proof={'source_sha256':j['source_original_sha'],'target_sha256':h.hexdigest(),'changed_sectors':count,'changed_bytes':changed,'allowed_lsns':sorted(allowed),'voice_subtitles_exe_unchanged':True,'files':{f.name:shaf(f) for f in dest.glob('*') if f.is_file()}}
 (D/f'{g}-recomp-proof.json').write_text(json.dumps(proof,indent=2),encoding='utf8')
 print(g,proof['target_sha256'],count,changed,flush=True)
