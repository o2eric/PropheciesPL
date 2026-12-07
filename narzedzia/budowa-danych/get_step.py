import json,subprocess,hashlib,os,re
S='5de0a47f35f0fc13dfe1430d104e5db8a4285f9c'
tree=json.loads(subprocess.check_output(['gh','api',f'repos/STEPBible/STEPBible-Data/git/trees/{S}?recursive=1']))['tree']
want=[x for x in tree if x['type']=='blob' and (re.match(r'Translators Amalgamated OT\+NT/(TAHOT|TAGNT) ',x['path']) or re.match(r'Lexicons/(TBESH|TBESG) ',x['path']))]
assert len(want)==8,[x['path'] for x in want]
for x in want:
    name=os.path.basename(x['path']).split(' - ')[0].replace(' ','_')+'.txt'
    data=subprocess.check_output(['gh','api',f'repos/STEPBible/STEPBible-Data/git/blobs/{x["sha"]}','-H','Accept: application/vnd.github.raw'])
    assert hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()==x['sha'],name
    open('stepbible/'+name,'wb').write(data); print(name,len(data))
