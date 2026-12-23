import json,glob,os,collections,sys
ROOT="work/src/zeldas-adventure-2.2.0/gbstudio"
files=glob.glob(os.path.join(ROOT,"project","scenes","**","*.gbsres"),recursive=True)
res=collections.defaultdict(list)

def texts_in(node):
    out=[]
    if isinstance(node,dict):
        if node.get("command")=="EVENT_TEXT":
            t=node.get("args",{}).get("text","")
            vals=t if isinstance(t,list) else [t]
            for v in vals:
                if isinstance(v,str) and v.strip(): out.append(v)
        for v in node.values(): out+=texts_in(v)
    elif isinstance(node,list):
        for v in node: out+=texts_in(v)
    return out

def walk(node, lang, path):
    if isinstance(node,dict):
        if node.get("command")=="EVENT_SWITCH" and node.get("args",{}).get("variable")=="23":
            ch=node.get("children") or {}
            for key,branch in ch.items():
                for t in texts_in(branch): res[lang+'/'+str(key)].append((path,t))
            return
        if node.get("command")=="EVENT_TEXT":
            for t in texts_in(node): res[lang].append((path,t))
        for v in node.values(): walk(v,lang,path)
    elif isinstance(node,list):
        for v in node: walk(v,lang,path)

for f in files:
    try: d=json.load(open(f,encoding="utf-8"))
    except: continue
    walk(d.get("script",[]), "(root)", f)

tot=0
for k,v in sorted(res.items()):
    print(f"{k:12s} {len(v):6d} 条  样例: {json.dumps(v[0][1][:50],ensure_ascii=False)}")
    tot+=len(v)
print("合计",tot)
json.dump({k:[x[1] for x in v] for k,v in res.items()}, open("zh/out/lang_split.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
