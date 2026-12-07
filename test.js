// node test.js — sprawdza dane i budowanie linków, bez sieci
const assert = require('assert');
const fs = require('fs');
const read = f => fs.readFileSync(`${__dirname}/${f}`, 'utf8');
const src = read('index.html').split('<script>')[1].split('</script>')[0];
const app = new Function('document', src +
    '; return { parseReference, getDeonLink, passage, toVulgate, toEnglish, recordingPath, grammarText, voiceFor, canSpeak, setMap: m => bibliaMap = m };')({ addEventListener() {} });
app.setMap(JSON.parse(read('biblia_map.json')));
const data = JSON.parse(read('proroctwa1.json'));

assert.strictEqual(new Set(data.map(p => p.id)).size, data.length, 'powtórzone id');
assert.strictEqual(data.length, 351);
for (const p of data) {
    for (const ref of [`${p.book} ${p.chapter},${p.verses}`, ...p.nt.split('; ')]) {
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
    ['Jon', 2, '1', 'Jonah 2:1', 'Jonah 1:17'],
    ['Ml', 3, '23', 'Malachi 4:5', 'Malachi 4:5'],
    ['Rdz', 3, '15', 'Genesis 3:15', 'Genesis 3:15'],
]) {
    assert.strictEqual(app.passage(app.toVulgate, code, ch, v), vulgate);
    assert.strictEqual(app.passage(app.toEnglish, code, ch, v), english);
}
const { g, v: words } = JSON.parse(read('slowa.json'));
const lex = JSON.parse(read('slownik.json'));
for (const p of data) {
    for (const ref of [`${p.book} ${p.chapter},${p.verses}`, ...p.nt.split('; ')]) {
        const r = app.parseReference(ref);
        const [from, to = from] = r.verse.split(/\D+/).filter(Boolean).map(Number);
        for (let n = from; n <= to; n++) assert(words[`${r.bookCode} ${r.chapter},${n}`], `#${p.id}: brak słów ${ref} (${n})`);
    }
}
for (const list of Object.values(words)) {
    for (const w of list) assert(lex[w[2]] && g[w[3]], `brak hasła lub gramatyki: ${w[2]} ${w[3]}`);
}
const lxx = JSON.parse(read('septuaginta.json'));
for (const [ref, { w }] of Object.entries(lxx.v)) {
    assert(words[ref], `Septuaginta: nieznany werset ${ref}`);
    for (const word of w) assert(lxx.g[word[3]] && (!word[2] || lex[word[2]]), `Septuaginta ${ref}: ${word[0]}`);
}
assert(lxx.v['Ps 22,17'].ref === '21,17' && lxx.v['Mi 5,1'].ref === '5,2' && lxx.v['Ml 3,23'].ref === '4,4');
assert.strictEqual(app.recordingPath('vul', { bookCode: '1 J', chapter: 3 }, 8), 'vul/1_J_3_8.mp3');
// lista dozwolonych zapytań pośrednika musi odpowiadać danym
const generated = require('child_process').execFileSync(process.execPath, ['reader/build.mjs'], { cwd: __dirname, encoding: 'utf8' });
assert(generated.includes('dist/ gotowy'));
const cloud = require('child_process').execFileSync(process.execPath, ['reader/tts.test.mjs'], { cwd: __dirname, encoding: 'utf8' });
assert(cloud.includes('lektor w chmurze OK'));
const gram = { g: { x: 'liczebnik główny, r. męski' } };
assert.strictEqual(app.grammarText(gram, 'H0996G', 'x'), 'przyimek lub przysłówek, r. męski');
assert.strictEqual(app.grammarText(gram, 'H8147', 'x'), 'liczebnik główny, r. męski');
// wybór głosu: zwykły przed „żartobliwym”, lepsza jakość przed zwykłym; pusta lista nie ukrywa przycisków
let voices = [
    { lang: 'en-US', name: 'Albert', voiceURI: 'com.apple.speech.synthesis.voice.Albert' },
    { lang: 'en-US', name: 'Samantha', voiceURI: 'com.apple.voice.compact.en-US.Samantha' },
];
globalThis.window = { speechSynthesis: { getVoices: () => voices } };
assert.strictEqual(app.voiceFor('en').name, 'Samantha');
voices.push({ lang: 'en-US', name: 'Ava', voiceURI: 'com.apple.voice.premium.en-US.Ava' });
assert.strictEqual(app.voiceFor('en').name, 'Ava');
assert.strictEqual(app.canSpeak('he'), false);
voices = [];
assert.strictEqual(app.canSpeak('he'), true);
delete globalThis.window;
console.log(`OK: ${data.length} wpisów`);
