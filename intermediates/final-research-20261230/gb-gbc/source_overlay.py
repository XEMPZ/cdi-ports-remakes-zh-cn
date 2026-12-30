from pathlib import Path
import json,re
p=Path(__file__).parent;r=Path(__import__("os").environ["GB_PROJECT"])
manifest=json.loads((p/'candidate/patch_manifest.json').read_text(encoding='utf8'))
for build in ['project','project_dmg']:
 for path in sorted(set(e['path'] for e in manifest['edits'])):
  source=r/build/'gbstudio/project'/path
  d=json.loads(source.read_text(encoding='utf8'))
  def nodes(n):
   if isinstance(n,dict):
    if n.get('command')=='EVENT_TEXT':yield n
    for x in n.values():yield from nodes(x)
   if isinstance(n,list):
    for x in n:yield from nodes(x)
  ns={x['id']:x for x in nodes(d)}
  for e in manifest['edits']:
   if e['path']!=path:continue
   t=ns[e['node']]['args']['text'];assert isinstance(t,list)
   old=''.join('\\x%02X'%b if b!=10 else '\n' for b in bytes.fromhex(e['old_hex']))
   new=''.join('\\x%02X'%b if b!=10 else '\n' for b in bytes.fromhex(e['new_hex']))
   assert t[e['page']].upper()==old.upper()
   t[e['page']]=new
  dest=p/'candidate/source_overlay'/build/'gbstudio/project'/path
  dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(build,'four isolated source resources')
