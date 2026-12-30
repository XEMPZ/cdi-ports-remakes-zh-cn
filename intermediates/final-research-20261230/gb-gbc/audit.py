from pathlib import Path
import json,re,collections,hashlib,sys,csv,importlib.util
root=Path(__import__("os").environ["GB_PROJECT"])
out=Path(__file__).parent
base=root/'zh'
charset=json.loads((base/'out/cjk_charset.json').read_text(encoding='utf8'))['charset']
trans={}
for name in ['zh_all.json','zh_extra.json']:
 trans.update(json.loads((base/'translation'/name).read_text(encoding='utf8')))
labels=json.loads((base/'translation/ui_labels.json').read_text(encoding='utf8'))
def dec(raw):
 if not isinstance(raw,str): return ''
 b=bytearray()
 for m in re.finditer(r'\\x([0-9a-fA-F]{2})|.',raw,re.S):
  if m.group(1):b.append(int(m.group(1),16))
  else:b.extend(m.group(0).encode())
 t=[];j=0
 while j<len(b):
  if b[j]==12 and j+2<len(b):
   k=lambda v:v-sum(x<v for x in (0,10,36,37,92))
   n=k(b[j+1])*32+k(b[j+2]);t.append(charset[n] if 0<=n<len(charset) else '<INVALID>');j+=3
  else:t.append(chr(b[j]));j+=1
 return ''.join(t)
def walk(n,path,branch=None,active=True):
 if isinstance(n,list):
  for c in n:yield from walk(c,path,branch,active)
 if isinstance(n,dict):
  a=n.get('args',{}) or {}; active=active and not a.get('__comment',False);cmd=n.get('command')
  if cmd:
   yield (path,branch,active,n)
  if cmd=='EVENT_SWITCH' and str(a.get('variable'))=='23':
   for k,v in (n.get('children') or {}).items():
    if isinstance(v,list):yield from walk(v,path,k,active)
  else:
   for k,v in n.items():
    if k!='args':yield from walk(v,path,branch,active)
def payload(n):
 a=n.get('args') or {};c=n.get('command')
 if c=='EVENT_TEXT':return a.get('text',[])
 if c=='EVENT_CHOICE':return [a.get('trueText',''),a.get('falseText','')]
 if c=='EVENT_MENU':return [v for k,v in a.items() if re.match(r'option\d+$',k) and isinstance(v,str)]
 return []
def strs(p):return [p] if isinstance(p,str) else p
def normalized(s):return re.sub(r'\s+','',s)
def scan(folder):
 r=folder/'gbstudio/project'; c=collections.Counter();snd=collections.Counter(); rows=[]; switches=[]; pairs=[]; outside=[]
 for f in sorted(r.rglob('*.gbsres')):
  path=f.relative_to(r).as_posix();d=json.loads(f.read_text(encoding='utf-8'));c['resources']+=1
  for path,b,active,n in walk(d,path):
   if not active:continue
   cmd=n.get('command'); a=n.get('args') or {}
   if ('SOUND' in cmd or 'MUSIC' in cmd or 'AUDIO' in cmd):
    snd[cmd]+=1
   if cmd=='EVENT_SWITCH' and str(a.get('variable'))=='23':
    br=n.get('children') or {};sw={k:[(v['command'],strs(payload(v))) for _,_,act,v in walk(x,path) if act and v['command'] in ('EVENT_TEXT','EVENT_CHOICE','EVENT_MENU')] for k,x in br.items() if isinstance(x,list)}
    switches.append({'path':path,'id':n['id'],'branches':{k:len(v) for k,v in sw.items()},'values':a})
    en,cn=sw.get('false',[]),sw.get('true2',[])
    if en or cn:
     pairs.append({'path':path,'id':n['id'],'en':en,'cn':[(cmd,[dec(x) for x in pay]) for cmd,pay in cn]})
   if cmd in ('EVENT_TEXT','EVENT_CHOICE','EVENT_MENU'):
    p=strs(payload(n));raw=[x for x in p if isinstance(x,str)];decoded=[dec(x) if '\\x' in x else x for x in raw]
    c[f'{b}:{cmd}']+=1
    row={'path':path,'branch':b,'id':n.get('id'),'cmd':cmd,'raw':raw,'decoded':decoded}
    rows.append(row)
    if b is None:outside.append(row)
 return {'counts':c,'sound_commands':snd,'switches':switches,'rows':rows,'pairs':pairs,'outside':outside}
for which in ['project','project_dmg','test_en']:
 data=scan(root/which)
 (out/(which+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 print(which, json.dumps(data['counts'],ensure_ascii=False),data['sound_commands'],len(data['switches']),len(data['pairs']))
 for p in data['pairs']:
  if len(p['en'])!=len(p['cn']):print('PAIR COUNT',p['path'],p['id'],len(p['en']),len(p['cn']))
 print('Outside',len(data['outside']))
 for v in data['outside']:
  if which!='test_en': print('OUT',v['path'],v['cmd'],str(v['decoded'])[:130])
