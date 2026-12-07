// node test.js — sprawdza dane i budowanie linków, bez sieci
const assert = require('assert');
const fs = require('fs');
const read = f => fs.readFileSync(`${__dirname}/${f}`, 'utf8');
const src = read('index.html').split('<script>')[1].split('</script>')[0];
const app = new Function('document', src +
    '; return { parseReference, getDeonLink, passage, toVulgate, toEnglish, setMap: m => bibliaMap = m };')({ addEventListener() {} });
app.setMap(JSON.parse(read('biblia_map.json')));
const data = JSON.parse(read('proroctwa1.json'));

assert.strictEqual(new Set(data.map(p => p.id)).size, data.length, 'powtórzone id');
for (const p of data) {
    for (const ref of [`${p.book} ${p.chapter},${p.verses}`, p.nt]) {
        const r = app.parseReference(ref);
        assert(r, `#${p.id}: nierozpoznane "${ref}"`);
        assert(app.getDeonLink(r.bookCode, r.chapter, r.verse), `#${p.id}: brak linku Deon "${ref}"`);
    }
}

for (const [code, ch, v, vulgate, english] of [
    ['Ps', 22, '17', 'Psalm 21:17', 'Psalm 22:16'],
    ['Ps', 51, '3', 'Psalm 50:3', 'Psalm 51:1'],
    ['Ps', 16, '10', 'Psalm 15:10', 'Psalm 16:10'],
    ['Ps', 116, '10', 'Psalm 115:1', 'Psalm 116:10'],
    ['Mi', 5, '1', 'Micah 5:2', 'Micah 5:2'],
    ['Iz', 9, '5–6', 'Isaiah 9:6-7', 'Isaiah 9:6-7'],
    ['Jl', 3, '1–2', 'Joel 2:28-29', 'Joel 2:28-29'],
    ['Rdz', 3, '15', 'Genesis 3:15', 'Genesis 3:15'],
]) {
    assert.strictEqual(app.passage(app.toVulgate, code, ch, v), vulgate);
    assert.strictEqual(app.passage(app.toEnglish, code, ch, v), english);
}
console.log(`OK: ${data.length} wpisów`);
