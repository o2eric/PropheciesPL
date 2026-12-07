import fs from 'node:fs';
const R='C:/AI/PropheciesPL/';
const app=new Function('document',fs.readFileSync(R+'index.html','utf8').split('<script>')[1].split('</script>')[0]+';return {parseReference,toEnglish}')({addEventListener(){}});
const out={};
for (const p of JSON.parse(fs.readFileSync(R+'proroctwa1.json','utf8'))) for (const t of [`${p.book} ${p.chapter},${p.verses}`,...p.nt.split('; ')]) {
  const r=app.parseReference(t); const [a,b=a]=r.verse.split(/[–-]/).map(v=>parseInt(v));
  for(let n=a;n<=b;n++) out[`${r.bookCode} ${r.chapter},${n}`]=[r.bookCode,+r.chapter,n];
}
fs.writeFileSync('verses.json',JSON.stringify(Object.values(out)));
console.log(Object.keys(out).length,[...new Set(Object.values(out).map(v=>v[0]))].join(' '));
