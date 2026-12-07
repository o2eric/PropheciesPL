// Składa dist/ (tylko pliki publiczne) przed wdrożeniem.
import { cpSync, mkdirSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { queries } from "./dozwolone.mjs";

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
console.log("dist/ gotowy; zapytań do pośrednika:", queries().length);
