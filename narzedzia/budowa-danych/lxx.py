import json,re,glob,sys,unicodedata,collections
sys.stdout.reconfigure(encoding='utf-8')
ROOT='C:/AI/PropheciesPL/'
BOOK={'Rdz':'Gen','Wj':'Exod','Kpł':'Lev','Lb':'Num','Pwt':'Deut','Joz':'Josh','Rt':'Ruth','1 Sm':'1Kgdms','2 Sm':'2Kgdms','2 Krl':'4Kgdms','1 Krn':'1Chr','Hi':'Job','Ps':'Ps','Prz':'Prov','Pnp':'Song','Iz':'Isa','Jr':'Jer','Ez':'Ezek','Dn':'DanTh','Oz':'Hos','Jl':'Joel','Jon':'Jonah','Mi':'Mic','Ag':'Hag','Za':'Zech','Ml':'Mal'}
def norm(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if c.isalpha()).lower().replace('ς','σ')
text={}
for code,abbr in BOOK.items():
    f=glob.glob(f'lxx/*-{abbr}.txt'); assert len(f)==1,(abbr,f)
    for line in open(f[0],encoding='utf-8'):
        p=line.split()
        if len(p)<7: continue
        text.setdefault((code,int(p[0][3:6]),int(p[0][6:9])),[]).append((p[3],p[1],p[2],p[6]))
# słownik grecki: hasło po lemacie
lexold=json.load(open('lex_raw.json',encoding='utf-8'))
bylemma={}; gen={}
for line in open('stepbible/TBESG.txt',encoding='utf-8-sig'):
    col=line.rstrip(chr(10)).split(chr(9))
    if len(col)<8 or not re.match(r'G\d{4}',col[0]): continue
    key=col[1].split()[0] if col[1].strip() else col[0]
    gen[key]={'lemma':col[3],'translit':col[4],'gloss':col[6],'meaning':col[7]}
    for part in col[3].split(','):
        n=norm(part)
        if n and (n not in bylemma or (key in lexold and bylemma[n] not in lexold)): bylemma[n]=key
words=json.load(open(ROOT+'slowa.json',encoding='utf-8'))['v']
STOP=set('the and of to in a an is was be will he she it they you i his her my your their them him me we us our that this which who with for on at by from as not shall have has had let are were been upon unto into out all so'.split())
def stems(s): return {w[:5] for w in re.findall(r'[a-z]+',s.lower()) if w not in STOP and len(w)>1}
def lxxstems(ref): 
    out=set()
    for surf,pos,parse,lemma in text.get(ref,[]):
        k=bylemma.get(norm(lemma))
        if k: out|=stems(gen[k]['gloss'])
    return out
def psalm(ch,v):
    if ch<=8 or ch>=148: return ch
    if ch in (9,10): return 9
    if 11<=ch<=113: return ch-1
    if ch in (114,115): return 113
    if ch==116: return 114 if v<=9 else 115
    if 117<=ch<=146: return ch-1
    return 146 if v<=11 else 147
JER={30:37,31:38,32:39,33:40}
chosen={}; report=[]
for key,hw in words.items():
    m=re.match(r'(.+) (\d+),(\d+)$',key); code,ch,v=m[1],int(m[2]),int(m[3])
    if code not in BOOK: continue
    lch=psalm(ch,v) if code=='Ps' else JER.get(ch,ch) if code=='Jr' else ch
    base=set()
    for w in hw: base|=stems(w[5])
    cands=[]
    for dc in (0,-1,1):
        if dc and code=='Ps': continue
        for dv in range(-4,5):
            nv=v+dv; c=lch+dc
            if dc==1: nv=dv+5
            if dc==-1: nv=max((x for (b,cc,x) in text if b==code and cc==c),default=0)+dv
            ref=(code,c,nv)
            if ref not in text: continue
            s=lxxstems(ref)
            score=len(base&s)/max(1,min(len(base),len(s)))
            prior=0.12 if (dc==0 and dv==0) else 0.04 if (dc==0 and abs(dv)==1) else 0
            cands.append((score+prior,score,ref,dc,dv))
    if not cands: report.append((key,'BRAK',0)); continue
    best=max(cands)
    chosen[key]=best[2]
    if best[3] or best[4] or best[1]<0.25: report.append((key,f'{best[2][1]},{best[2][2]}',round(best[1],2)))
print('wersetów ST',sum(1 for k in words if re.match(r'(.+) ',k)[1] in BOOK),'dopasowanych',len(chosen),'do przejrzenia',len(report))
print(' | '.join(f'{a} -> {b} ({c})' for a,b,c in report))
json.dump({k:list(v) for k,v in chosen.items()},open('lxx_map.json','w',encoding='utf-8'),ensure_ascii=False)
