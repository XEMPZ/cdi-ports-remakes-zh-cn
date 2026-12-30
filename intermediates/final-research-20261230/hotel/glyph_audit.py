import pathlib,re,collections,csv,json,hashlib
q=pathlib.Path(__import__("os").environ["HOTEL_QA"]);h=q/'hotel-mario-static-recomp'
glyphs={int(cp,16):tuple(map(int,(x,y,w,hh,adv))) for cp,x,y,w,hh,adv in re.findall(r'\{0x([0-9A-Fa-f]+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\}',(h/'font_atlas.h').read_text())}
atlas=(h/'font_atlas.rgba').read_bytes(); assert len(atlas)==512*1024*4
records=[]
for l in (h/'subtitles.txt').read_text(encoding='utf-8').splitlines():
 if not l or l.startswith('#'):continue
 a,b,c,t=l.split(maxsplit=3)
 chars=set(t); missing=''.join(sorted(ch for ch in chars if ord(ch) not in glyphs))
 blank=[]
 for ch in chars:
  if ch.isspace() or ord(ch) not in glyphs:continue
  x,y,w,hh,adv=glyphs[ord(ch)]
  if not any(atlas[(512*(y+j)+x)*4+1:(512*(y+j)+x+w)*4:4] for j in range(hh)):blank.append(ch)
  # channel red/green both checked below
  p=[atlas[(512*(y+j)+x)*4:(512*(y+j)+x+w)*4] for j in range(hh)]
  if not any(any(row[0::4]) or any(row[1::4]) for row in p):blank.append(ch)
 width=sum(glyphs.get(ord(ch),(0,0,0,0,12))[-1] for ch in t)
 dur=float(c)-float(b)
 records.append(dict(file=a,start=float(b),end=float(c),text=t,chars=len(t),cps=round(len(t)/dur,2),width_at_1x=width,missing=missing,blank=''.join(blank),wrap_at_384=width>320,wrap_at_320=width>256))
print('glyphs',len(glyphs),'subtitle charset',len(set(''.join(r['text'] for r in records))),'missing',[(r['text'],r['missing'],r['blank']) for r in records if r['missing'] or r['blank']])
print('max glyph width',max(r['width_at_1x'] for r in records),'max cps',max(r['cps'] for r in records),'wrapped',sum(r['wrap_at_384'] for r in records))
with (q/'font_audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=records[0]);w.writeheader();w.writerows(records)
for r in sorted(records,key=lambda r:r['cps'],reverse=True)[:6]:print(r)
