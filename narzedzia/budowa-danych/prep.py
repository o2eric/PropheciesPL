import re,json,glob,sys,unicodedata,collections,os,html
sys.stdout.reconfigure(encoding='utf-8')
exec(open('words.py',encoding='utf-8').read().split('miss=[k')[0])   # want, verses
NL=chr(10)
# typ słowa i warianty: drugi przebieg po tych samych liniach
extra=collections.defaultdict(list)
for f in glob.glob('stepbible/TA*.txt'):
    heb='TAHOT' in f
    for line in open(f,encoding='utf-8-sig'):
        m=ref.match(line)
        if not m: continue
        b,c,v=m[1],int(m[2]),int(m[3])
        if heb and m[4]: c,v=int(m[4]),int(m[5])
        if (b,c,v) not in want: continue
        col=line.rstrip(NL).split(chr(9))
        typ=col[0].split('=')[-1]
        var=col[6].strip() if len(col)>6 else ''
        extra[want[(b,c,v)]].append((typ,var,heb))
for k,ws in verses.items():
    assert len(ws)==len(extra[k]),k
    for w,(typ,var,heb) in zip(ws,extra[k]):
        flag='' if heb or 'N' in typ.upper() else 'poza NA28'
        w.extend([var,flag])
full={}
for f in ('stepbible/TBESH.txt','stepbible/TBESG.txt'):
    for line in open(f,encoding='utf-8-sig'):
        col=line.rstrip(NL).split(chr(9))
        if len(col)<8 or not re.match(r'[HG]\d{4}',col[0]): continue
        e={'lemma':col[3],'translit':col[4],'gloss':col[6],'meaning':col[7],'e':col[0]}
        key=col[1].split()[0] if col[1].strip() else col[0]
        full.setdefault(key,e)
byE={}
for e in full.values(): byE.setdefault(e['e'],e)
def find(c): return full.get(c) or byE.get(c) or byE.get(c[:5])
def bare(s): return ''.join(ch for ch in unicodedata.normalize('NFD',s) if not unicodedata.combining(ch)).lower()
spell=collections.defaultdict(list)
for e in byE.values(): spell[(e['e'][0],bare(e['lemma']))].append(e)
def plain(m):
    m=re.sub(r'<ref=[^>]*>.*?</ref>','',m,flags=re.S|re.I)
    m=re.sub(r'<br\s*/?>',NL,m,flags=re.I); m=html.unescape(re.sub(r'<[^>]+>','',m))
    m=re.sub(r'\((?:AS|ML)\)\s*$','',m.strip())
    m=re.sub(r'[ \t]+',' ',m); m=re.sub(r'( ?[,;:]){2,}',';',m)
    return re.sub(r'\n\s*\n+',NL,m).strip()
lex={}
for c in sorted({w[2] for ws in verses.values() for w in ws}):
    e=find(c)
    if not e: continue
    same=[[o['lemma'],o['translit'],o['gloss']] for o in spell[(e['e'][0],bare(e['lemma']))] if o['e'][:5]!=e['e'][:5] and o['e'][:5]!=c[:5]]
    lex[c]={'l':e['lemma'],'t':e['translit'],'en':e['gloss'],'def':plain(e['meaning']),'same':same[:6]}
print('haseł',len(lex),'z',len({w[2] for ws in verses.values() for w in ws}),'z homonimami',sum(1 for x in lex.values() if x['same']),'wariantów',sum(1 for ws in verses.values() for w in ws if w[5]),'poza NA28',sum(1 for ws in verses.values() for w in ws if w[6]))
json.dump(verses,open('words_raw.json','w',encoding='utf-8'),ensure_ascii=False)
json.dump(lex,open('lex_raw.json','w',encoding='utf-8'),ensure_ascii=False)
os.makedirs('tr',exist_ok=True)
def batches(prefix,items,limit):
    n,size,buf=1,0,[]
    for it in items+[None]:
        if it is None or size+len(it)>limit:
            open(f'tr/{prefix}{n:02}.txt','w',encoding='utf-8').write((NL).join(buf)); n,size,buf=n+1,0,[]
        if it is None: break
        buf.append(it); size+=len(it)
    return n-1
li=[f'=== {c} | {x["l"]} | {x["en"]}'+NL+x['def'][:1800] for c,x in lex.items()]
print('paczek haseł',batches('lex',li,75000),'znaków',sum(map(len,li)))
glosses=sorted({w[4] for ws in verses.values() for w in ws}|{s[2] for x in lex.values() for s in x['same']})
json.dump(glosses,open('glosses.json','w',encoding='utf-8'),ensure_ascii=False)
g=[f'{i}'+chr(9)+t for i,t in enumerate(glosses)]
print('fraz',len(g),'paczek',batches('gl',g,40000),'znaków',sum(map(len,g)))
gr={w[3] for ws in verses.values() for w in ws}
print('kodów gramatycznych',len(gr), sorted(x for x in gr if x[0]=='H')[:12], sorted(x for x in gr if x[0]!='H')[:25])
