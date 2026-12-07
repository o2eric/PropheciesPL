import json,subprocess,hashlib,re,os
S='46258f8bde173998ef0633d79eff3067b9041575'; R='repos/QuantForgeSoftware/lxx'
tree=json.loads(subprocess.check_output(['gh','api',f'{R}/git/trees/{S}?recursive=1']))['tree']
want=set('Gen Exod Lev Num Deut Josh Ruth 1Kgdms 2Kgdms 4Kgdms 1Chr Job Ps Prov Song Hos Joel Jonah Mic Hag Zech Mal Isa Jer Ezek Dan DanTh'.split())
files=[x for x in tree if x['type']=='blob' and (x['path'] in ('LICENSE','data/books.tsv') or (m:=re.match(r'data/morph-morpheus/\d+-(.+)\.txt$',x['path'])) and m[1] in want)]
assert len(files)==29,[x['path'] for x in files]
total=0
for x in files:
    data=subprocess.check_output(['gh','api',f'{R}/git/blobs/{x["sha"]}','-H','Accept: application/vnd.github.raw'])
    assert hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()==x['sha'],x['path']
    open('lxx/'+os.path.basename(x['path']),'wb').write(data); total+=len(data)
print(len(files),'plików,',total,'bajtów, sumy zgodne')
