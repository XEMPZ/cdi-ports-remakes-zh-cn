import json,glob,os,re,collections
ROOT="work/src/zeldas-adventure-2.2.0/gbstudio"
LANGSFX=re.compile(r'(_fr|_de|_-_lang)(/|$)')
files=sorted(glob.glob(os.path.join(ROOT,"project","**","*.gbsres"),recursive=True))
en=[]; nonen_files=[]
def texts_in(node):
    out=[]
    if isinstance(node,dict):
        if node.get("command")=="EVENT_TEXT":
            t=node.get("args",{}).get("text","")
            for v in (t if isinstance(t,list) else [t]):
                if isinstance(v,str) and v.strip(): out.append(v)
        for v in node.values(): out+=texts_in(v)
    elif isinstance(node,list):
        for v in node: out+=texts_in(v)
    return out
def walk(node,path,lang):
    if isinstance(node,dict):
        if node.get("command")=="EVENT_SWITCH" and node.get("args",{}).get("variable")=="23":
            for k,b in (node.get("children") or {}).items():
                for t in texts_in(b):
                    if k=="false": en.append(t)
                    else: nonen.append((path,k,t))
            return
        for v in node.values(): walk(v,path,lang)
    elif isinstance(node,list):
        for v in node: walk(v,path,lang)
nonen=[]
for f in files:
    rel=os.path.relpath(f,ROOT)
    try: d=json.load(open(f,encoding="utf-8"))
    except: continue
    if LANGSFX.search(rel.replace("project/","")):   # 语言专用资源，跳过
        continue
    root=[]
    def collect(node):
        if isinstance(node,dict):
            if node.get("command")=="EVENT_SWITCH" and node.get("args",{}).get("variable")=="23":
                for k,b in (node.get("children") or {}).items():
                    ts=texts_in(b)
                    if k=="false": en.extend(ts)
                    else: nonen.extend((rel,k,x) for x in ts)
                return
            if node.get("command")=="EVENT_TEXT":
                t=node.get("args",{}).get("text","")
                for v in (t if isinstance(t,list) else [t]):
                    if isinstance(v,str) and v.strip(): en.append(v)
            for v in node.values(): collect(v)
        elif isinstance(node,list):
            for v in node: collect(v)
    collect(d.get("script",[]))
uniq=sorted(set(en))
print("英文唯一条数:",len(uniq),"总字符:",sum(len(s) for s in uniq))
acc=[s for s in uniq if any(ord(c)>126 for c in s)]
print("含非ASCII:",len(acc),acc)
json.dump(uniq,open("zh/out/en_unique.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
cnt=collections.Counter()
for s in uniq:
    for c in s: cnt[c]+=1
print("不同字符数:",len(cnt))
print("字母数字标点:", "".join(sorted(c for c in cnt if ord(c)<=126)))
