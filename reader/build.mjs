// Składa dist/ (tylko pliki publiczne) przed wdrożeniem.
import { cpSync, mkdirSync, rmSync, writeFileSync, existsSync, readFileSync } from "node:fs";
import { queries } from "./dozwolone.mjs";
import { digest } from "./tts.js";

const root = new URL("../", import.meta.url);
const dist = new URL("dist/", root);
rmSync(dist, { recursive: true, force: true });
mkdirSync(dist);
for (const file of ["index.html", "proroctwa1.json", "biblia_map.json", "slowa.json", "slownik.json", "septuaginta.json"]) {
    cpSync(new URL(file, root), new URL(file, dist));
}
if (existsSync(new URL("audio/", root))) cpSync(new URL("audio/", root), new URL("audio/", dist), { recursive: true });
writeFileSync(new URL("_headers", dist), "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: DENY\n");
writeFileSync(new URL("reader/dozwolone.json", root), JSON.stringify(queries()));

// skróty tekstów oryginału, które lektor w chmurze może przeczytać: całe wersety i pojedyncze słowa
const json = file => JSON.parse(readFileSync(new URL(file, root), "utf8"));
const texts = new Map();
const add = (lang, words) => {
    for (const text of [words.map(w => w[0]).join(" "), ...words.map(w => w[0])]) texts.set(`${lang}\n${text}`, [lang, text]);
};
for (const words of Object.values(json("slowa.json").v)) add(words[0][2][0] === "H" ? "he" : "grc", words);
for (const { w } of Object.values(json("septuaginta.json").v)) if (w.length) add("grc", w);
const digests = await Promise.all([...texts.values()].map(([lang, text]) => digest(lang, text)));
writeFileSync(new URL("tts-dozwolone.json", dist), JSON.stringify(digests));
console.log("tekstów oryginału dla lektora:", digests.length);
console.log("dist/ gotowy; zapytań do pośrednika:", queries().length);
