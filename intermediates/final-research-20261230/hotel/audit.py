import pathlib, csv, json, collections
q=pathlib.Path(__import__("os").environ["HOTEL_QA"])
h=q/'hotel-mario-static-recomp'; f=q/'fixture'
p=pathlib.Path(__import__("os").environ["ORIGINAL_AUDIT"])
src=json.loads((p/'hotel_lines.json').read_text(encoding='utf-8-sig'))
old=[]
for l in (h/'subtitles.txt').read_text(encoding='utf-8-sig').splitlines():
 if l.strip() and not l.startswith('#'):
  a,b,c,d=l.split(maxsplit=3);old.append((a,float(b),float(c),d))
assert len(src)==len(old)==68
for row,line in zip(src,old):
 assert (row['key'],row['pc_in'],row['pc_out'],row['zh'])==line,(row,line)
output=[]
for label in ['virtual0','virtual130ms']:
 rows=list(csv.DictReader((f/(label+'.tsv')).open(encoding='utf-8'),delimiter='\t'))
 print(label,len(rows),'caption frames',sum(bool(r['caption']) for r in rows),'native voice tag frames',sum(int(r['vid'])>0 for r in rows))
 for row,(file,a,b,caption) in zip(src,old):
  samples=[float(r['vt']) for r in rows if r['file']==file and r['caption']==caption and int(r['vid'])>0 and a-0.001<=float(r['vt'])<b+0.001]
  expected=(b-a)*60
  result=dict(mode=label,id=row['id'],file=file,start=a,end=b,zh=caption,reachable=not (63<=int(row['id'][5:])<=67),shown_frames=len(samples),first=min(samples) if samples else None,last=max(samples) if samples else None,nominal_frames=round(expected,2),ratio=round(len(samples)/expected,3))
  output.append(result)
  if len(samples) < expected-3: print(result)
 print('missing',sum(not x['shown_frames'] for x in output if x['mode']==label))
 print('records w/ audio tags',len({r['record'] for r in rows if int(r['vid'])>0}))
with (q/'voice_trigger_coverage.csv').open('w',encoding='utf-8-sig',newline='') as o:
 w=csv.DictWriter(o,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
