// Podgląd lokalny: node reader/dev.mjs  →  http://127.0.0.1:8765
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import reader from "./worker.js";

const FILES = { "/": "index.html", "/index.html": "index.html", "/proroctwa1.json": "proroctwa1.json", "/biblia_map.json": "biblia_map.json", "/slowa.json": "slowa.json", "/slownik.json": "slownik.json", "/septuaginta.json": "septuaginta.json" };

createServer(async (req, res) => {
    const url = new URL(req.url, "http://127.0.0.1:8765");
    try {
        if (url.pathname === "/fragment") {
            const out = await reader.fetch(new Request(url));
            res.writeHead(out.status, Object.fromEntries(out.headers));
            return res.end(Buffer.from(await out.arrayBuffer()));
        }
        // lokalnie bez klucza: strona używa lektora przeglądarki
        if (url.pathname === "/tts") return res.writeHead(200, { "content-type": "application/json" }).end('{"ok":false}');
        // tylko spis i nagrania o przewidywalnych nazwach, żadnych innych ścieżek
        const audio = decodeURIComponent(url.pathname).match(/^\/audio\/(index\.json|[a-z]+\/[\p{L}\d_]+\.mp3)$/u);
        const file = audio ? `audio/${audio[1]}` : FILES[url.pathname];
        if (!file) return res.writeHead(404).end();
        const body = await readFile(new URL(`../${file}`, import.meta.url)).catch(() => null);
        if (!body) return res.writeHead(404).end();
        const type = file.endsWith(".json") ? "application/json" : file.endsWith(".mp3") ? "audio/mpeg" : "text/html; charset=utf-8";
        res.writeHead(200, { "content-type": type, "cache-control": "no-store" });
        res.end(body);
    } catch (error) {
        res.writeHead(502).end();
        console.error(error.message);
    }
}).listen(8765, "127.0.0.1", () => console.log("http://127.0.0.1:8765"));
