// Publiczne wdrożenie: pliki strony z `ASSETS`, a pod /fragment pośrednik ograniczony do cytatów ze strony.
import reader from "./worker.js";
import allowed from "./dozwolone.json" with { type: "json" };
import { tts, withSignatures } from "./tts.js";

export { Licznik } from "./tts.js";

const ALLOWED = new Set(allowed);

export default {
    async fetch(request, env, ctx) {
        const url = new URL(request.url);
        if (url.pathname === "/tts") return tts(request, env);
        if (url.pathname !== "/fragment") return env.ASSETS.fetch(request);
        if (request.method !== "GET" || !ALLOWED.has(url.searchParams.toString())) {
            return new Response('{"error":"tylko cytaty ze strony"}', { status: 403, headers: { "content-type": "application/json" } });
        }
        const version = url.searchParams.get("v");
        const lang = !version ? "pl" : version === "VULGATE" ? "la" : "en";
        // krótka pamięć podręczna oszczędza źródła; podpisy dokładane po odczycie
        let response = await caches.default.match(request);
        if (!response) {
            response = await reader.fetch(request);
            if (response.ok) ctx.waitUntil(caches.default.put(request, response.clone()));
        }
        return withSignatures(response, lang, env);
    }
};
