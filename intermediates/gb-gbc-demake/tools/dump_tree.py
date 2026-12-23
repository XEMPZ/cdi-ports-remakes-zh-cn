import json, sys
f=sys.argv[1]
d=json.load(open(f,encoding='utf-8'))
def walk(n,depth=0):
    ind='  '*depth
    if isinstance(n,dict):
        cmd=n.get('command')
        if cmd:
            a=n.get('args',{})
            brief=''
            if cmd=='EVENT_TEXT':
                t=a.get('text','')
                brief=' TEXT='+json.dumps(t,ensure_ascii=False)[:60]
            elif 'variable' in a or 'value' in a:
                brief=' '+json.dumps({k:a[k] for k in a if k in ('variable','operator','value','true','false')},ensure_ascii=False)[:80]
            elif cmd in ('EVENT_SET_VALUE','EVENT_SWITCH_SCENE','EVENT_CALL_CUSTOM_EVENT'):
                brief=' '+json.dumps(a,ensure_ascii=False)[:80]
            print(ind+cmd+brief)
        for k,v in n.items():
            if k in ('children','script','true','false') or isinstance(v,(dict,list)):
                if k in ('id','args','__collapseElse','__collapse','args','__comment'): pass
                if k in ('children','true','false'):
                    print(ind+'  ['+k+']')
                    walk(v,depth+2)
                elif k=='script':
                    pass
    elif isinstance(n,list):
        for e in n: walk(e,depth)
script=d.get('script',[])
walk(script)
