import re
def parse(s):
    tok=re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+',s); i=0
    def rd():
        nonlocal i
        t=tok[i]; i+=1
        if t=='(':
            L=[]
            while tok[i]!=')': L.append(rd())
            i+=1; return L
        return t
    out=[]
    while i<len(tok): out.append(rd())
    return out
def dump(x):
    if isinstance(x,list): return '('+' '.join(dump(e) for e in x)+')'
    return x
def find(lst,key): return [e for e in lst if isinstance(e,list) and e and e[0]==key]
LIB='/usr/share/kicad/symbols/'
_cache={}
def libsyms(lib):
    if lib not in _cache:
        root=parse(open(LIB+lib+'.kicad_sym').read())[0]
        _cache[lib]={e[1].strip('"'):e for e in find(root,'symbol')}
    return _cache[lib]
def symbol(lib,name):
    d=libsyms(lib); s=d[name]
    ext=find(s,'extends')
    if ext:
        base=d[ext[0][1].strip('"')]
        # merge: take base graphics/pins, rename, keep derived properties
        import copy
        b=copy.deepcopy(base); b[1]='"%s"'%name
        props={p[1]:p for p in find(s,'property')}
        b=[e if not(isinstance(e,list) and e and e[0]=='property' and e[1] in props) else props[e[1]] for e in b]
        bn=base[1].strip('"')
        def ren(x):
            if isinstance(x,list):
                if x and x[0]=='symbol' and isinstance(x[1],str) and x[1].strip('"').startswith(bn+'_'):
                    x=[x[0],'"%s"'%(name+x[1].strip('"')[len(bn):])]+x[2:]
                return [ren(e) for e in x]
            return x
        s=ren(b)
    return s
def pins(sym):
    out=[]
    def walk(x):
        if isinstance(x,list):
            if x and x[0]=='pin':
                at=find(x,'at')[0]; num=find(x,'number')[0][1].strip('"'); nm=find(x,'name')[0][1].strip('"'); ln=float(find(x,'length')[0][1])
                out.append(dict(num=num,name=nm,x=float(at[1]),y=float(at[2]),a=float(at[3]) if len(at)>3 else 0,len=ln,etype=x[1]))
            for e in x: walk(e)
    walk(sym); return out
