import pathlib,os,csv,json,hashlib
O=pathlib.Path(os.environ["ZA_O"]);A=pathlib.Path(os.environ["ZA_A"]);P=A/"PC655";Q=A/"DOT_ZA_DYUV_20261230"/"QA_film3"
def rr(p):return list(csv.DictReader(p.open(encoding="utf-8-sig")))
old=P/"overlay/zelda-adventures-static-recomp/subtitles.txt";new=P/"pc38/overlay/zelda-adventures-static-recomp/subtitles.txt"
x=old.read_text("utf8").splitlines();y=new.read_text("utf8").splitlines()
assert len(x)==len(y)==988
changes=[(i+1,a,b)for i,(a,b)in enumerate(zip(x,y))if a!=b]
datachanges=[r for r in changes if not r[1].startswith("#")]
assert len(datachanges)==5
a=rr(Q/"edge35/bulk_semantic_events.csv");b=rr(Q/"edge38/bulk_semantic_events.csv");assert len(a)==len(b)==885
diff=[]
for u,v in zip(a,b):
 assert all(u[k]==v[k]for k in ("idx","offset","first_tick","end_tick","count","break_after"))
 if u["zh"]!=v["zh"]:diff.append(dict(index=u["idx"],old=u["zh"],new=v["zh"],ticks=[u["first_tick"],u["end_tick"]],old_cue=u["cue"],new_cue=v["cue"]))
assert {int(r["index"]) for r in diff}=={21,90,201,203,225}
for d in diff:
 assert len([q for q in datachanges if q[1].endswith(d["old"]) and q[2].endswith(d["new"])])==1
report=dict(overlay_old_sha=hashlib.sha256(old.read_bytes()).hexdigest(),overlay_new_sha=hashlib.sha256(new.read_bytes()).hexdigest(),changes=changes,source_events=diff)
(O/"edge38_delta_verify.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8");print(json.dumps(report,ensure_ascii=False,indent=2))
