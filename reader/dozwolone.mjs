// Spis zapytań, które wysyła aplikacja: pośrednik publiczny obsłuży tylko je.
// Uruchom po każdej zmianie danych: node reader/dozwolone.mjs
import { readFileSync, writeFileSync } from "node:fs";

const read = file => readFileSync(new URL(`../${file}`, import.meta.url), "utf8");

export function queries() {
    const app = new Function("document", read("index.html").split("<script>")[1].split("</script>")[0] +
        "; return { parseReference, passageQueries, setMap: m => bibliaMap = m };")({ addEventListener() {} });
    app.setMap(JSON.parse(read("biblia_map.json")));
    const all = new Set();
    for (const p of JSON.parse(read("proroctwa1.json"))) {
        for (const text of [`${p.book} ${p.chapter},${p.verses}`, ...p.nt.split("; ")]) {
            for (const query of app.passageQueries(app.parseReference(text)).all) all.add(new URLSearchParams(query).toString());
        }
    }
    return [...all].sort();
}

if (process.argv[1]?.endsWith("dozwolone.mjs")) {
    writeFileSync(new URL("dozwolone.json", import.meta.url), JSON.stringify(queries()));
    console.log("zapytań:", queries().length);
}
