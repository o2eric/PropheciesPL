// node reader/tts.test.mjs — bez sieci: Google, pamięć podręczna i licznik są udawane
import assert from "node:assert";
import { LIMIT, Licznik, digest, prepare, ranged, sign, tts, withSignatures } from "./tts.js";

assert.strictEqual(prepare("gratia caelum [x]", "la"), "grazia celum x");
assert(prepare("יְהוָה", "he").startsWith("א"));

const store = new Map();
globalThis.caches = { default: { match: async r => store.get(r.url)?.clone(), put: async (r, s) => void store.set(r.url, s) } };
const calls = [];
globalThis.fetch = async (url, init) => {
    calls.push(JSON.parse(init.body));
    assert.strictEqual(init.headers["x-goog-api-key"], "klucz-testowy");
    return Response.json({ audioContent: Buffer.from("0123456789").toString("base64") });
};
const saved = new Map();
const counter = new Licznik({ storage: { get: async k => saved.get(k), put: async (k, v) => void saved.set(k, v) } });
const env = {
    GOOGLE_TTS_KEY: "klucz-testowy",
    ASSETS: { fetch: async () => Response.json([await digest("grc", "λόγος")]) },
    LICZNIK: { idFromName: n => n, get: () => ({ fetch: url => counter.fetch(new Request(url)) }) }
};
const get = (params, headers, e = env) => tts(new Request(`https://x/tts?${new URLSearchParams(params)}`, { headers }), e);

assert.deepStrictEqual(await (await get({ status: 1 }, {}, {})).json(), { ok: false });
assert.strictEqual((await get({ lang: "grc", text: "λόγος" }, {}, {})).status, 503);
assert.strictEqual((await get({ lang: "grc", text: "dowolny tekst" })).status, 403);
assert.strictEqual((await get({ lang: "pl", text: "dowolny tekst", sig: "0".repeat(32) })).status, 403);
assert.strictEqual((await get({ lang: "xx", text: "a" })).status, 400);
assert.strictEqual(calls.length, 0, "odrzucone zapytania nie mogą trafiać do Google");

// kawałek (iOS) i całość: jedna synteza
const part = await get({ lang: "grc", text: "λόγος" }, { range: "bytes=0-1" });
assert.strictEqual(part.status, 206);
assert.strictEqual(part.headers.get("content-range"), "bytes 0-1/10");
assert.strictEqual(await part.text(), "01");
assert.strictEqual(await (await get({ lang: "grc", text: "λόγος" })).text(), "0123456789");
assert.strictEqual(calls.length, 1);
assert.strictEqual(calls[0].voice.name, "el-GR-Wavenet-B");
assert.strictEqual(calls[0].voice.languageCode, "el-GR");
assert.strictEqual(await ranged(new Request("https://x", { headers: { range: "bytes=-3" } }), new TextEncoder().encode("0123456789").buffer, 1).text(), "789");

// podpisany werset przekładu
const signed = await (await withSignatures(Response.json({ verses: [{ n: 5, text: "a\nb" }, { n: 5, text: "c" }] }), "pl", env)).json();
assert.deepStrictEqual(signed.verses, [{ n: 5, text: "a b c", sig: await sign(env, "pl", "a b c") }]);
assert.strictEqual((await get({ lang: "pl", text: "a b c", sig: signed.verses[0].sig })).status, 200);

// limit miesięczny blokuje zanim powstanie koszt
saved.set(new Date().toISOString().slice(0, 7), LIMIT);
store.clear();
const before = calls.length;
assert.strictEqual((await get({ lang: "grc", text: "λόγος" })).status, 429);
assert.strictEqual(calls.length, before);
console.log("lektor w chmurze OK");
