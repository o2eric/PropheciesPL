import re,json,glob,sys,html,collections
sys.stdout.reconfigure(encoding='utf-8')
OT={'Rdz':'Gen','Wj':'Exo','Kpł':'Lev','Lb':'Num','Pwt':'Deu','Joz':'Jos','Rt':'Rut','1 Sm':'1Sa','2 Sm':'2Sa','2 Krl':'2Ki','1 Krn':'1Ch','Hi':'Job','Ps':'Psa','Prz':'Pro','Pnp':'Sng','Iz':'Isa','Jr':'Jer','Ez':'Ezk','Dn':'Dan','Oz':'Hos','Jl':'Jol','Jon':'Jon','Mi':'Mic','Ag':'Hag','Za':'Zec','Ml':'Mal'}
NT={'Mt':'Mat','Mk':'Mrk','Łk':'Luk','J':'Jhn','Dz':'Act','Rz':'Rom','1 Kor':'1Co','2 Kor':'2Co','Ga':'Gal','Ef':'Eph','Flp':'Php','Kol':'Col','1 Tm':'1Ti','Tt':'Tit','Hbr':'Heb','1 P':'1Pe','2 P':'2Pe','1 J':'1Jn','Ap':'Rev'}
cited=json.load(open('verses.json',encoding='utf-8'))
want={}
for code,ch,v in cited: want[((OT|NT)[code],ch,v)]=f'{code} {ch},{v}'
ref=re.compile(r'^(\w{3})\.(\d+)\.(\d+)(?:\((\d+)\.(\d+)\))?(?:\{[^}]*\}|\[[^\]]*\])?#\d+')
verses=collections.defaultdict(list)
for f in glob.glob('stepbible/TA*.txt'):
    heb='TAHOT' in f
    for line in open(f,encoding='utf-8-sig'):
        m=ref.match(line)
        if not m: continue
        b,c,v=m[1],int(m[2]),int(m[3])
        if heb and m[4]: c,v=int(m[4]),int(m[5])   # numeracja hebrajska, jak w BT
        if (b,c,v) not in want: continue
        col=line.rstrip('\n').split('\t')
        if heb:
            surface=col[1].replace('/','').replace(chr(92),''); translit=col[2].replace('/','').replace('.','')
            tags=re.findall(r'\{(H\d{4}[A-Za-z]?)',col[4]); code=tags[0] if tags else re.findall(r'H\d{4}[A-Za-z]?',col[4])[0]
            gram=col[5]; here=col[3].replace('/','').strip()
        else:
            g=re.match(r'(.*?)\s*\((.*)\)\s*$',col[1]); surface,translit=g[1],g[2]
            code,gram=col[3].split(' + ')[0].split('=',1); here=col[2]
        verses[want[(b,c,v)]].append([surface,translit,code.strip(),gram.strip(),here.strip()])
miss=[k for k in want.values() if k not in verses]
print('wersetów',len(want),'z tekstem',len(verses),'brak',len(miss),miss[:30])
codes={w[2] for ws in verses.values() for w in ws}
lex={}
for f in ('stepbible/TBESH.txt','stepbible/TBESG.txt'):
    for line in open(f,encoding='utf-8-sig'):
        col=line.rstrip('\n').split('\t')
        if len(col)<8 or not re.match(r'[HG]\d{4}',col[0]): continue
        key=col[1].split()[0] if col[1].strip() else col[0]
        e={'lemma':col[3],'translit':col[4],'gloss':col[6],'meaning':col[7],'e':col[0]}
        lex.setdefault(key,e); lex.setdefault(col[0],e)
nolex=[c for c in codes if c not in lex]
print('słów',sum(map(len,verses.values())),'haseł',len(codes),'bez hasła',len(nolex),nolex[:15])
def plain(m):
    m=re.sub(r'<ref=[^>]*>.*?</ref>','',m,flags=re.S)
    m=re.sub(r'<br\s*/?>','\n',m,flags=re.I); m=re.sub(r'<[^>]+>','',m)
    return html.unescape(m)
for lang in 'HG':
    L=[len(plain(lex[c]['meaning'])) for c in codes if c in lex and c[0]==lang]
    print(lang,'haseł',len(L),'znaków',sum(L),'mediana',sorted(L)[len(L)//2],'max',max(L))
json.dump(verses,open('words_raw.json','w',encoding='utf-8'),ensure_ascii=False)
json.dump({c:lex[c] for c in codes if c in lex},open('lex_raw.json','w',encoding='utf-8'),ensure_ascii=False)
for k in ('Rdz 3,15',): print(verses[k][:3])
print(plain(lex['H7218A' if 'H7218A' in lex else 'H7218G']['meaning'])[:600])
