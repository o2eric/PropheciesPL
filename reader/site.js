// Publiczne wdrożenie: pliki strony z `ASSETS`, a pod /fragment pośrednik ograniczony do cytatów ze strony.
import reader from "./worker.js";
import allowed from "./dozwolone.json" with { type: "json" };

const ALLOWED = new Set(allowed);

export default {
    async fetch(request, env, ctx) {
        const url = new URL(request.url);
        if (url.pathname !== "/fragment") return env.ASSETS.fetch(request);
        if (request.method !== "GET" || !ALLOWED.has(url.searchParams.toString())) {
            return new Response('{"error":"tylko cytaty ze strony"}', { status: 403, headers: { "content-type": "application/json" } });
        }
        // krótka pamięć podręczna oszczędza źródła
        const cached = await caches.default.match(request);
        if (cached) return cached;
        const response = await reader.fetch(request);
        if (response.ok) ctx.waitUntil(caches.default.put(request, response.clone()));
        return response;
    }
};
