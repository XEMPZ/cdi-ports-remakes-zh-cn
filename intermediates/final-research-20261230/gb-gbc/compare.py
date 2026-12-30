from pathlib import Path
import json,re,collections,hashlib,csv
p=Path(__file__).parent
root=Path(__import__("os").environ["GB_PROJECT"])
trans={}
for name in ['zh_all.json','zh_extra.json']:trans.update(json.loads((root/'zh/translation'/name).read_text(encoding='utf8')))
labels=json.loads((root/'zh/translation/ui_labels.json').read_text(encoding='utf8'))
a,b,c=[json.loads((p/(x+'.json')).read_text(encoding='utf8')) for x in ['project','project_dmg','test_en']]
print('GBC/DMG textual inventory identical',a['rows']==b['rows'],a['pairs']==b['pairs'])
def norm(s):return re.sub(r'\s+','',s)
def flat(node):return norm(''.join(node[1]))
diff=[];miss=[];total=0
for pair in a['pairs']:
 for (cmd,en),(cncmd,cn) in zip(pair['en'],pair['cn']):
  total+=1
  m=trans if cmd=='EVENT_TEXT' else labels
  expected=''.join(m.get(x,x) for x in en)
  actual=''.join(cn)
  if norm(expected)!=norm(actual):
   diff.append([pair['path'],cmd,en,cn,expected])
  if any(x not in m for x in en if x.strip()):miss.append([pair['path'],cmd,[x for x in en if x not in m and x.strip()]])
print('paired nodes',total,'mismatch',len(diff),'missing dictionary',len(miss))
for x in diff:print('DIFF',str(x)[:450])
for x in miss:print('MISS',str(x)[:350])
for build,romname in [('GBC','Zeldas_Adventure_DX_v2.2.0_CN_fixed.gbc'),('DMG','Zeldas_Adventure_DX_v2.2.0_CN_DMG_fixed.gb')]:
 rom=(root/'build'/romname).read_bytes()
 pages=[]
 for x in a['rows']:
  if x['branch']=='true2':
   for raw,decoded in zip(x['raw'],x['decoded']):
    if not decoded or not re.search(r'[\u3400-\u9fff]',decoded): continue
    arr=bytes.fromhex(''.join(re.findall(r'\\x([0-9A-Fa-f]{2})',raw)))
    spans=raw.split('\n')
    # source bytes excluding inserted runtime line controls
    encs=[bytes.fromhex(''.join(re.findall(r'\\x([0-9A-Fa-f]{2})',z))) for z in spans]
    pages.append((x['path'],decoded,all(s in rom for s in encs)))
 print(build,'pages Chinese',len(pages),'all line bytes in ROM',sum(v[2] for v in pages))
 (p/(build+'-compiled-lines.json')).write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding='utf8')
(p/'dictionary_differences.json').write_text(json.dumps({'differences':diff,'missing':miss},ensure_ascii=False,indent=2),encoding='utf8')
