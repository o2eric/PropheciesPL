// Lektor w chmurze: Google WaveNet. Klucz to sekret Workera GOOGLE_TTS_KEY.
// Czytane są wyłącznie teksty ze strony: oryginały z listy skrótów (budowanej w build.mjs),
// a przekłady pobierane na żywo tylko z podpisem dołączonym przez /fragment.
export const LIMIT = 3_600_000; // znaków miesięcznie; darmowa pula WaveNet to 4 mln
// męskie głosy; grecki WaveNet istnieje tylko żeński
const VOICES = { pl: "pl-PL-Wavenet-G", la: "it-IT-Wavenet-F", en: "en-US-Wavenet-D", grc: "el-GR-Wavenet-B", he: "he-IL-Wavenet-B" };

export function prepare(text, lang) {
    const clean = text.replace(/[\[\]<>«»]/g, "");
    if (lang === "he") {
        const niqqud = "[\\u05B0-\\u05BC\\u05C1\\u05C2\\u05C7]*";
        // Imię Boże czytane zwyczajowo jako „Adonaj”
        return clean.replace(/[֑-ֽ֯׀׃]/g, "")
            .replace(new RegExp(["י", "ה", "ו", "ה"].join(niqqud) + niqqud, "g"), "אֲדֹנָי");
    }
    // głos nowogrecki: jeden akcent, bez przydechów
    if (lang === "grc") return clean.normalize("NFD").replace(/[̓̔ͅ]/g, "").replace(/[̀͂]/g, "́").normalize("NFC");
    // łacina w wymowie kościelnej dla głosu włoskiego
    if (lang === "la") return clean.replace(/ae|oe|æ|œ/g, "e").replace(/Ae|Oe|Æ|Œ/g, "E").replace(/(?<![stxSTX])ti(?=[aeiou])/g, "zi");
    return clean;
}

const hex = buffer => [...new Uint8Array(buffer)].map(b => b.toString(16).padStart(2, "0")).join("");
const bytesOf = text => new TextEncoder().encode(text);

export async function digest(lang, text) {
    return hex(await crypto.subtle.digest("SHA-256", bytesOf(`${lang}\n${text}`))).slice(0, 16);
}

export async function sign(env, lang, text) {
    const key = await crypto.subtle.importKey("raw", bytesOf(env.GOOGLE_TTS_KEY), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
    return hex(await crypto.subtle.sign("HMAC", key, bytesOf(`${lang}\n${text}`))).slice(0, 32);
}

// dokłada podpis do każdego wersetu z /fragment; części wersetu (5a, 5b) łączy tak jak strona
export async function withSignatures(response, lang, env) {
    if (!env.GOOGLE_TTS_KEY || !response.ok) return response;
    const data = await response.json();
    const merged = new Map();
    for (const verse of data.verses) {
        const key = verse.n ?? verse.key;
        const text = verse.text.replace(/\n/g, " ");
        merged.set(key, { ...verse, text: merged.has(key) ? `${merged.get(key).text} ${text}` : text });
    }
    data.verses = await Promise.all([...merged.values()].map(async v => ({ ...v, sig: await sign(env, lang, v.text) })));
    return new Response(JSON.stringify(data), { headers: response.headers });
}

// Safari na iOS pobiera dźwięk kawałkami (nagłówek Range) i bez tego nie odtwarza
export function ranged(request, bytes, maxAge) {
    const size = bytes.byteLength;
    const headers = { "content-type": "audio/mpeg", "accept-ranges": "bytes", "cache-control": `public, max-age=${maxAge}` };
    const match = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("range") || "");
    if (!match || (!match[1] && !match[2])) return new Response(bytes, { headers: { ...headers, "content-length": String(size) } });
    const start = match[1] ? Number(match[1]) : Math.max(0, size - Number(match[2]));
    const end = match[1] && match[2] ? Math.min(Number(match[2]), size - 1) : size - 1;
    if (start > end) return new Response(null, { status: 416, headers: { "content-range": `bytes */${size}` } });
    return new Response(bytes.slice(start, end + 1), {
        status: 206,
        headers: { ...headers, "content-range": `bytes ${start}-${end}/${size}`, "content-length": String(end - start + 1) }
    });
}

// jeden globalny licznik znaków w miesiącu (Durable Object, więc bez wyścigów)
export class Licznik {
    constructor(ctx) {
        this.storage = ctx.storage;
    }

    async fetch(request) {
        const n = Number(new URL(request.url).searchParams.get("n"));
        const month = new Date().toISOString().slice(0, 7);
        const used = (await this.storage.get(month)) || 0;
        if (used + n > LIMIT) return new Response("limit", { status: 429 });
        await this.storage.put(month, used + n);
        return new Response("ok");
    }
}

let staticTexts = null;

export async function tts(request, env) {
    const url = new URL(request.url);
    const fail = (status, error) => Response.json({ error }, { status, headers: { "cache-control": "no-store" } });
    if (url.searchParams.has("status")) return Response.json({ ok: !!env.GOOGLE_TTS_KEY }, { headers: { "cache-control": "no-store" } });
    if (!env.GOOGLE_TTS_KEY) return fail(503, "lektor w chmurze nieskonfigurowany");
    if (request.method !== "GET") return fail(405, "tylko GET");

    const [lang, text, sig] = ["lang", "text", "sig"].map(k => url.searchParams.get(k));
    if (!Object.hasOwn(VOICES, lang) || !text || text.length > 1500) return fail(400, "złe parametry");
    const id = await digest(lang, text);
    if (sig) {
        if (sig !== await sign(env, lang, text)) return fail(403, "zły podpis");
    } else {
        staticTexts ||= new Set(await (await env.ASSETS.fetch(new URL("/tts-dozwolone.json", url))).json());
        if (!staticTexts.has(id)) return fail(403, "tylko teksty ze strony");
    }

    // przekłady chronione (z podpisem) trzymamy dobę, oryginały miesiąc
    const maxAge = sig ? 86400 : 2592000;
    const cacheKey = new Request(`${url.origin}/tts?voice=${VOICES[lang]}&h=${id}`);
    const cached = await caches.default.match(cacheKey);
    if (cached) return ranged(request, await cached.arrayBuffer(), maxAge);

    const spoken = prepare(text, lang);
    const counter = env.LICZNIK.get(env.LICZNIK.idFromName("google"));
    if (!(await counter.fetch(`https://licznik/?n=${spoken.length}`)).ok) return fail(429, "wyczerpany limit miesięczny");

    const response = await fetch("https://texttospeech.googleapis.com/v1/text:synthesize", {
        method: "POST",
        headers: { "content-type": "application/json", "x-goog-api-key": env.GOOGLE_TTS_KEY },
        body: JSON.stringify({
            input: { text: spoken },
            voice: { languageCode: VOICES[lang].slice(0, 5), name: VOICES[lang] },
            audioConfig: { audioEncoding: "MP3", speakingRate: lang === "pl" ? 1 : 0.9 }
        })
    });
    if (!response.ok) {
        console.error("Google TTS", response.status, (await response.text()).slice(0, 300));
        return fail(502, "lektor nie odpowiada");
    }
    const bytes = Uint8Array.from(atob((await response.json()).audioContent), c => c.charCodeAt(0));
    // czekamy na zapis: kolejny kawałek od iOS nie może syntetyzować drugi raz
    await caches.default.put(cacheKey, new Response(bytes.slice(), { headers: { "content-type": "audio/mpeg", "cache-control": `public, max-age=${maxAge}` } }));
    return ranged(request, bytes.buffer, maxAge);
}
