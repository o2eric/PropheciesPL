// Pośrednik czytnika: pobiera na żywo z biblia.deon.pl i biblegateway.com i oddaje wyłącznie cytowane wersety.
// Niczego nie zapisuje. Ten sam plik działa jako Cloudflare Worker i pod reader/dev.mjs.
const MAX_VERSES = 60; // to ma być cytat, nie rozdział

const ENTITIES = { nbsp: " ", amp: "&", lt: "<", gt: ">", quot: '"', laquo: "«", raquo: "»", ndash: "–", mdash: "—", hellip: "…", bdquo: "„", rdquo: "”", ldquo: "“" };
const decode = text => text.replace(/&(#\d+|[a-z]+);/gi, (m, e) => e[0] === "#" ? String.fromCodePoint(Number(e.slice(1))) : ENTITIES[e.toLowerCase()] ?? m);

export function extract(html, from, to) {
    const body = (html.split('class="tresc">')[1] || "").split("<!-- END the-content")[0]
        .replace(/<sup>.*?<\/sup>/gs, "")
        .replace(/<div class="?(?:tytul|miedzytytul|initial-letter)[^>]*>.*?<\/div>/gs, "");
    // numer wersetu to kotwica <a name="W15"> (bywa też W5a, W5b), a na stronach bez kotwic liczba na początku wiersza
    const anchored = /<a name="?W\d+/.test(body);
    const parts = body.split(anchored ? /<a name="?W(\d+)[a-z]?"?>\s*<\/a>/ : /^\s*(\d+)(?=\s|&nbsp;)/m);
    const verses = [];
    for (let i = 1; i < parts.length; i += 2) {
        const n = Number(parts[i]);
        if (n < from || n > to) continue;
        const text = decode(parts[i + 1]
            .replace(/<span class="?werset"?>.*?<\/span>/s, "")
            .replace(/\r?\n/g, " ")
            .replace(/<br\s*\/?>/gi, "\n")
            .replace(/<[^>]*>/g, ""))
            .replace(/[ \t]+/g, " ").replace(/ ?\n ?/g, "\n").trim();
        if (text) verses.push({ n, text });
    }
    return verses;
}

const VERSIONS = ["VULGATE", "NIV", "NRSVCE"];

// BibleGateway: tekst wersetu to jeden lub kilka <span class="text Ksiega-rozdzial-werset">
export function extractGateway(html) {
    const start = html.indexOf('class="passage-text');
    if (start < 0) return [];
    const body = html.slice(start).split('class="passage-other-trans"')[0]
        .replace(/<h[1-6][^>]*>.*?<\/h[1-6]>/gs, "")
        .replace(/<sup[^>]*>.*?<\/sup>/gs, "")
        .replace(/<span class="chapternum">.*?<\/span>/gs, "")
        .replace(/<(?:div|ol) class="(?:footnotes|crossrefs).*$/s, "");
    const verses = new Map();
    const open = /<span[^>]*class="text [^"]*?-(\d+)-(\d+)"[^>]*>/g;
    for (let match; (match = open.exec(body));) {
        // dopasuj zamknięcie, bo wewnątrz bywają zagnieżdżone <span> (np. kapitaliki)
        const tags = /<span\b[^>]*>|<\/span>/g;
        tags.lastIndex = open.lastIndex;
        let depth = 1, tag, end = body.length;
        while (depth && (tag = tags.exec(body))) {
            depth += tag[0] === "</span>" ? -1 : 1;
            end = tag.index;
        }
        const key = `${match[1]}:${match[2]}`;
        const text = decode(body.slice(open.lastIndex, end).replace(/<[^>]*>/g, "")).replace(/\s+/g, " ").trim();
        if (text) verses.set(key, verses.has(key) ? `${verses.get(key)} ${text}` : text);
        open.lastIndex = end;
    }
    return [...verses].map(([key, text]) => ({ key, text }));
}

const REF = /^(?:[123] )?[A-Za-z]+(?: [A-Za-z]+)* (\d{1,3}):(\d{1,3})(?:-(?:(\d{1,3}):)?(\d{1,3}))?$/;

export default {
    async fetch(request) {
        const params = new URL(request.url).searchParams;
        const [id, from, to] = ["id", "od", "do"].map(k => Number(params.get(k)));
        const headers = { "content-type": "application/json; charset=utf-8" };
        const fail = (status, error) => new Response(JSON.stringify({ error }), { status, headers });
        const version = params.get("v");
        if (version) {
            const ref = params.get("ref") || "";
            const m = ref.match(REF);
            if (!VERSIONS.includes(version) || !m || (!m[3] && m[4] && Math.abs(m[4] - m[2]) >= MAX_VERSES)) return fail(400, "złe parametry");
            const source = `https://www.biblegateway.com/passage/?search=${encodeURIComponent(ref)}&version=${version}`;
            const response = await fetch(source);
            if (!response.ok) return fail(502, "źródło nie odpowiada");
            const verses = extractGateway(await response.text()).slice(0, MAX_VERSES);
            if (!verses.length) return fail(404, "nie znaleziono wersetów");
            return new Response(JSON.stringify({ verses, source }), { headers: { ...headers, "cache-control": "public, max-age=3600" } });
        }
        // tylko liczby: adres docelowy jest stały, więc pośrednik nie pobierze niczego innego
        if (![id, from, to].every(Number.isInteger) || id < 1 || id > 2000 || from < 1 || to < from || to - from >= MAX_VERSES) {
            return fail(400, "złe parametry");
        }
        const source = `https://biblia.deon.pl/rozdzial.php?id=${id}`;
        const response = await fetch(source);
        if (!response.ok) return fail(502, "źródło nie odpowiada");
        const verses = extract(new TextDecoder("iso-8859-2").decode(await response.arrayBuffer()), from, to);
        if (!verses.length) return fail(404, "nie znaleziono wersetów");
        return new Response(JSON.stringify({ verses, source }), { headers: { ...headers, "cache-control": "public, max-age=3600" } });
    }
};
