exec(open('lxxmap.py',encoding='utf-8').read())
import html,os
POS={'N-':'rzeczownik','NP':'nazwa własna','V-':'czasownik','A-':'przymiotnik','RA':'rodzajnik','C-':'spójnik','D-':'przysłówek','P-':'przyimek','RP':'zaimek osobowy','RR':'zaimek względny','RD':'zaimek wskazujący','RI':'zaimek pytajny lub nieokreślony','X-':'partykuła','I-':'wykrzyknik','M-':'liczebnik'}
P=[{'1':'1. os.','2':'2. os.','3':'3. os.'},{'P':'czas teraźniejszy','I':'imperfectum','F':'czas przyszły','A':'aoryst','X':'perfectum','Y':'plusquamperfectum'},{'A':'strona czynna','M':'strona medialna','P':'strona bierna'},{'I':'tryb oznajmujący','D':'tryb rozkazujący','S':'tryb łączący','O':'tryb życzący','N':'bezokolicznik','P':'imiesłów'},{'N':'mianownik','G':'dopełniacz','D':'celownik','A':'biernik','V':'wołacz'},{'S':'l. poj.','P':'l. mn.'},{'M':'r. męski','F':'r. żeński','N':'r. nijaki'},{'C':'stopień wyższy','S':'stopień najwyższy'}]
def gram(pos,parse):
    out=[POS.get(pos,pos)]+[P[i][c] for i,c in enumerate(parse[:8]) if c in P[i]]
    if parse[1:2]!='-' and parse[:1] in '123': out.sort(key=lambda x: x.endswith('os.'))
    return ', '.join(out)
slowa=json.load(open(ROOT+'slowa.json',encoding='utf-8'))
hw=slowa['v']
out={}; g={}; codes=set(); total=nolex=0; incomplete=[]
sup=re.compile(r'[⁰¹²³⁴⁵⁶⁷⁸⁹0-9\[\]]+')
for key in hw:
    m=re.match(r'(.+) (\d+),(\d+)$',key); code=m[1]
    if code not in BOOK: continue
    r=rule(code,int(m[2]),int(m[3])); ws=text.get(r,[]) if r else []
    row=[]
    for surf,pos,parse,lemma in ws:
        c=bylemma.get(norm(lemma),''); total+=1
        if not c: nolex+=1
        else: codes.add(c)
        gk=pos+parse; g.setdefault(gk,gram(pos,parse))
        row.append([sup.sub('',surf),'',c,gk,'','', '', '', lemma])
    if len(ws)<0.5*len(hw[key]) or key=='Kpł 1,4': incomplete.append(key)
    out[key]={'ref':f'{r[1]},{r[2]}' if r else '','w':row}
newcodes=sorted(codes-set(lexold))
print('wersetów',len(out),'słów',total,'bez hasła',nolex,f'({nolex/total:.1%})','| haseł',len(codes),'nowych',len(newcodes),'| niepełne',incomplete)
json.dump({'g':g,'v':out,'incomplete':incomplete},open('lxx_data.json','w',encoding='utf-8'),ensure_ascii=False)
# paczki greckie: wszystkie hasła NT i Septuaginty, z polem o budowie wyrazu
def plain(m):
    m=re.sub(r'<ref=[^>]*>.*?</ref>','',m,flags=re.S|re.I)
    m=re.sub(r'<br\s*/?>',chr(10),m,flags=re.I); m=html.unescape(re.sub(r'<[^>]+>','',m))
    m=re.sub(r'[ \t]+',' ',m); m=re.sub(r'( ?[,;:]){2,}',';',m)
    return re.sub(r'\n\s*\n+',chr(10),m).strip()
gcodes=sorted(codes|{c for c in lexold if c[0]=='G'})
for c in newcodes:
    e=gen[c]; lexold[c]={'l':e['lemma'],'t':e['translit'],'en':e['gloss'],'def':plain(e['meaning']),'same':[]}
json.dump(lexold,open('lex_raw.json','w',encoding='utf-8'),ensure_ascii=False)
items=[f'=== {c} | {lexold[c]["l"]} | {lexold[c]["en"]}'+chr(10)+lexold[c]['def'][:2200] for c in gcodes]
n,size,buf=1,0,[]
for it in items+[None]:
    if it is None or size+len(it)>85000:
        open(f'tr/grx{n:02}.txt','w',encoding='utf-8').write(chr(10).join(buf)); n,size,buf=n+1,0,[]
    if it is None: break
    buf.append(it); size+=len(it)
print('haseł greckich',len(gcodes),'paczek',n-1)
