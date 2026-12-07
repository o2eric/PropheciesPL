# 351 proroctw mesjańskich — dokumentacja end-to-end (IPO)

Stan na 7.12.2026. Serwis: <https://pismo.lewandowski.studio>.
Układ **IPO**: dla każdego procesu wejście (Input), przetwarzanie (Process), wyjście (Output).

## 1. Cel i zakres

Katalog 351 zapowiedzi mesjańskich: fragment Starego Testamentu i odpowiadający mu fragment Nowego.
Czytelnik porównuje przekłady linia pod linią, sprawdza znaczenia pojedynczych słów i może posłuchać tekstu.
Wersja hobbystyczna (Proof of Concept): prywatna, niekomercyjna, bez kont użytkowników i bazy danych treści.

| W zakresie | Poza zakresem |
| --- | --- |
| katalog, filtry, wyszukiwanie, linki do wpisu | konta, komentarze, notatki |
| dymek z 4–5 warstwami tekstu | przechowywanie Biblii Tysiąclecia i NIV |
| słownik słów hebrajskich i greckich | weryfikacja teologiczna zestawienia |
| odsłuch (Google WaveNet, lektor przeglądarki, opcjonalne nagrania) | wymowa starożytna |

## 2. Architektura

```mermaid
flowchart LR
  subgraph budowa["Budowa danych (jednorazowo, lokalnie)"]
    A[alphaadv.net: lista 351] --> P1[proroctwa1.json]
    S[STEPBible] --> P2[slowa.json + slownik.json]
    L[QuantForge/lxx] --> P3[septuaginta.json]
  end
  P1 & P2 & P3 --> B[reader/build.mjs] --> D[dist/] -->|wrangler deploy| CF
  subgraph CF["Cloudflare Worker: pismo-lewandowski-studio"]
    AS[pliki statyczne]
    FR["/fragment (pośrednik)"]
    TT["/tts (lektor)"]
    DO[(Licznik znaków)]
  end
  U[przeglądarka] --> AS
  U --> FR --> DE[biblia.deon.pl]
  FR --> BG[biblegateway.com]
  U --> TT --> GT[Google Text-to-Speech]
  TT --> DO
  U --> WS[lektor przeglądarki]
```

Jedna strona w `index.html` (HTML, CSS i JavaScript bez bibliotek i bez kompilacji).
Serwer robi trzy rzeczy: podaje pliki, pośredniczy w pobieraniu cytowanych wersetów (źródła blokują zapytania prosto z przeglądarki, CORS)
i czyta teksty głosem Google, tak że klucz nigdy nie trafia do przeglądarki.

### Przepływ end-to-end (jeden odsłuch)

| Krok | Wejście | Przetwarzanie | Wyjście |
| --- | --- | --- | --- |
| 1 | adres strony | Worker podaje pliki z `dist/` | lista 351 wpisów (P4) |
| 2 | odnośnik | `/fragment` pobiera wersety i dokłada podpisy | dymek z tekstami (P6) |
| 3 | „słuchaj” | `/tts` sprawdza podpis lub listę skrótów, potem pamięć podręczną | zgoda albo `403` |
| 4 | nowy tekst | `Licznik` dolicza znaki, Google syntetyzuje MP3 | nagranie, obsługa `Range` |
| 5 | błąd lub limit | strona wymienia przycisk na „czytaj” | lektor przeglądarki |

## 3. Pliki

| Plik | Rola |
| --- | --- |
| `index.html` | cała aplikacja |
| `proroctwa1.json` | katalog, 351 wpisów |
| `proroctwa_dodatkowe.json` | 271 wpisów z poprzedniej wersji; **aplikacja ich nie wczytuje** |
| `biblia_map.json` | księga i rozdział → identyfikator strony w biblia.deon.pl (73 księgi) |
| `slowa.json` | 1141 cytowanych wersetów rozbitych na 18 406 słów |
| `slownik.json` | 3314 haseł słownikowych |
| `septuaginta.json` | 382 wersety Septuaginty (8 oznaczonych jako niepełne) |
| `reader/worker.js` | pobieranie i wycinanie wersetów ze źródeł |
| `reader/tts.js` | lektor w chmurze, limit i kontrola dostępu |
| `reader/tts.test.mjs` | test lektora bez sieci |
| `reader/site.js` | wejście publicznego Workera: pliki + ograniczony `/fragment` |
| `reader/dozwolone.mjs` | wylicza listę dozwolonych zapytań |
| `reader/build.mjs` | składa `dist/` |
| `reader/dev.mjs` | podgląd lokalny |
| `wrangler.jsonc` | konfiguracja wdrożenia |
| `test.js` | testy bez sieci i bez zależności |
| `tts/probka_kaggle.ipynb` | notatnik z próbką nagrań |
| `narzedzia/budowa-danych/` | skrypty budujące dane (archiwum) |

## 4. Model danych

### Wpis katalogu (`proroctwa1.json`)

```json
{ "id": 1, "category": "Narodziny", "title": "Potomek niewiasty", "description": "…",
  "book": "Księga Rodzaju", "chapter": 3, "verses": "15", "testament": "ST",
  "nt": "List do Galatów 4,4–5; Ewangelia według św. Mateusza 1,18" }
```

- Numeracja wersetów według Biblii Tysiąclecia (BT).
- `nt`: odnośniki rozdzielone `; `, nazwy ksiąg muszą być w `FULL_BOOK_TO_CODE` w `index.html`.
- Kategorie: Działalność 119, Odrzucenie i Męka 118, Narodziny 61, Zmartwychwstanie 34, Paruzja i Nowe Stworzenie 19.

### Słowa (`slowa.json`)

`{ "g": { klucz: opis gramatyczny }, "v": { "Rdz 3,15": [ słowo, … ] } }`, gdzie słowo to
`[zapis, transliteracja, kod hasła, klucz gramatyki, znaczenie tu (PL), (EN), wariant, uwaga]`.

### Słownik (`slownik.json`)

`{ kod: { l: lemat, t: transliteracja, pl, z: [znaczenia], en, def, n: budowa i niuans, same: [słowa o tej samej pisowni] } }`

### Septuaginta (`septuaginta.json`)

`{ license, g, v: { "klucz BT": { ref: numer w LXX, w: [słowa] } }, incomplete: [klucze] }`

## 5. Procesy budowy danych

### P1. Katalog proroctw

| | |
| --- | --- |
| **Wejście** | lista „351 Old Testament Prophecies” (alphaadv.net) |
| **Przetwarzanie** | przeniesienie odnośników na numerację BT, polskie tytuły, opisy i kategorie (opracowanie własne) |
| **Wyjście** | `proroctwa1.json` |
| **Kontrola** | `test.js`: 351 unikalnych `id`, każdy odnośnik rozpoznany i ma link Deon |
| **Ryzyko** | tytuły i opisy nie przeszły pełnego przeglądu merytorycznego |

### P2. Słowa i słownik

| | |
| --- | --- |
| **Wejście** | STEPBible-Data, commit `5de0a47f`: TAHOT, TAGNT, TBESH, TBESG (CC BY 4.0) |
| **Przetwarzanie** | `dump_refs.mjs` → `get_step.py` → `words.py` → `prep.py` → tłumaczenie maszynowe na polski (DeepSeek) → `assemble.py` |
| **Wyjście** | `slowa.json`, `slownik.json` |
| **Kontrola** | `test.js`: słowa dla każdego cytowanego wersetu, hasło i gramatyka dla każdego słowa |
| **Ryzyko** | znaczenia, budowa i niuanse są maszynowe; sprawdzone wyrywkowo |

Znana poprawka: STEPBible oznacza hebrajskie przyimki i przysłówki (np. „między”, „jeszcze”) kodem liczebnika.
Aplikacja zamienia ten opis (`NOT_NUMERALS` w `index.html`); plik danych pozostaje wierny źródłu.

### P3. Septuaginta

| | |
| --- | --- |
| **Wejście** | QuantForgeSoftware/lxx, commit `46258f8` (tekst Swete’a, CC BY-SA 4.0) |
| **Przetwarzanie** | `get_lxx.py` → `lxx.py`, `lxxmap.py` (reguły numeracji: Psalmy, Jr 30–33, Iz 9, Jl 3, Mi 5, Ml 3, Dn według Teodocjona) → `lxxbuild.py` → `assemble.py` |
| **Wyjście** | `septuaginta.json` |
| **Kontrola** | `test.js`: zgodność kluczy i próbki numeracji |
| **Ryzyko** | ok. 4,6% słów bez hasła w słowniku |

**Uwaga o skryptach:** `narzedzia/budowa-danych/` to kopia robocza. Skrypty mają ścieżkę docelową wpisaną na stałe,
pracują na plikach w bieżącym katalogu i wymagają podkatalogów `stepbible/`, `lxx/`, `tr/`.
Tłumaczeń nie da się odtworzyć identycznie (są w `tr/*.out`). Całego łańcucha nie uruchomiono od zera.

## 6. Procesy w czasie działania

### P4. Wczytanie strony

| | |
| --- | --- |
| **Wejście** | `index.html`, `biblia_map.json`, `proroctwa1.json`, ustawienie motywu z `localStorage` |
| **Przetwarzanie** | parsowanie odnośników, budowa filtrów i listy, odtworzenie filtrów z adresu, skok do `#p-<id>` |
| **Wyjście** | 351 kart; jasny motyw, ciemny na życzenie |
| **Błąd** | komunikat „Nie udało się wczytać danych” z nazwą pliku |

Słowniki (`slowa.json`, `slownik.json`, `septuaginta.json`) pobierane są dopiero przy pierwszym otwarciu dymka lub słowa.

### P5. Filtrowanie i wyszukiwanie

| | |
| --- | --- |
| **Wejście** | tekst z pola, kategoria, księga |
| **Przetwarzanie** | zapytanie w formie sigla („Iz 53”, „iz53,5”) dopasowuje dokładnie rozdział i werset; inne szuka tekstu bez polskich znaków diakrytycznych |
| **Wyjście** | lista, liczniki przy filtrach, adres `?kategoria=…&ksiega=…&q=…` |

### P6. Dymek z tekstami

| | |
| --- | --- |
| **Wejście** | kliknięty odnośnik |
| **Przetwarzanie** | `passageQueries()` przelicza numerację osobno dla Wulgaty i angielskiego; równoległe pobranie trzech źródeł i danych lokalnych |
| **Wyjście** | dla każdego wersetu: BT, Wulgata, angielski, hebrajski lub greka, Septuaginta; linki do źródeł i Kodeksu Watykańskiego |
| **Błąd** | brak odpowiedzi źródła daje „—” w tej linii; reszta się wyświetla |

Ctrl/⌘/Shift + klik otwiera źródło jak zwykły link. Zakres wersetów w jednym zapytaniu: do 60.

### P7. Karta słowa

| | |
| --- | --- |
| **Wejście** | kliknięte słowo hebrajskie lub greckie |
| **Przetwarzanie** | hasło ze słownika, opis formy gramatycznej z ogólnymi objaśnieniami (`FORMS`), inne wystąpienia w cytatach strony |
| **Wyjście** | znaczenia, budowa, gramatyka, warianty, pełne hasło po angielsku |

### P8. Odsłuch

| | |
| --- | --- |
| **Wejście** | tekst linii lub słowo; opcjonalnie `audio/index.json` i pliki MP3 |
| **Przetwarzanie** | kolejno: nagranie MP3, lektor w chmurze (oba „słuchaj”), lektor przeglądarki („czytaj”) |
| **Wyjście** | dźwięk |

Języki lektora: polski, włoski (dla łaciny, wymowa kościelna), angielski, nowogrecki, hebrajski współczesny.

**Lektor w chmurze** (`reader/tts.js`, test `reader/tts.test.mjs`): Google WaveNet: `pl-PL-Wavenet-G`, `it-IT-Wavenet-F`, `en-US-Wavenet-D`, `he-IL-Wavenet-B` (męskie), `el-GR-Wavenet-B` (żeński, męskiego nie ma).

- Włącza się, gdy Worker ma sekret `GOOGLE_TTS_KEY` (panel Cloudflare: Worker → Settings → Variables and Secrets).
- `GET /tts?status` → `{ ok }`; `GET /tts?lang=…&text=…[&sig=…]` → MP3, z obsługą `Range` (wymaga jej iOS).
- Czyta tylko teksty ze strony: oryginały z listy skrótów `dist/tts-dozwolone.json`, przekłady z podpisem z `/fragment`.
- Limit 3 600 000 znaków miesięcznie (Durable Object `Licznik`); po nim `429` i lektor przeglądarki.
- Pamięć podręczna: przekłady dobę, oryginały 30 dni. Czytany tekst trafia do Google.
- Płatności w Google muszą być włączone; darmowa pula WaveNet to 4 mln znaków miesięcznie, potem 4 USD za milion. Zużycie tego samego projektu poza serwisem licznik nie widzi.
- Zabezpieczenia w Google (projekt `pismo-tts`): klucz ograniczony do Cloud Text-to-Speech API, 30 zapytań na minutę, limity innych rodzin głosów ustawione na 0, budżet 3,50 zł z alertami. Budżet tylko powiadamia, nie blokuje wydatków.

**Safari na iOS**
- Tryb cichy wycisza lektora. Strona o tym informuje; kodem nie da się tego obejść.
- Gdy lista głosów jest jeszcze pusta, przyciski i tak się pokazują i ustawiany jest sam język.
- Głosy „żartobliwe” i Eloquence są wybierane dopiero w ostateczności.
- Nie przetestowano na fizycznym urządzeniu.

Nazwy nagrań: `audio/<warstwa>/<Księga>_<rozdział>_<werset>.mp3` (spacje jako `_`), warstwy `vul`, `hbr`, `gr`, `lxx`.

### P9. Próbka nagrań (opcjonalnie)

| | |
| --- | --- |
| **Wejście** | `tts/probka_kaggle.ipynb` (10 fragmentów), darmowe GPU na Kaggle |
| **Przetwarzanie** | Chatterbox Multilingual V3, podział na części do 300 znaków |
| **Wyjście** | `probka.zip` do rozpakowania w `audio/` |
| **Stan** | **nie uruchomiono na GPU**; projekt Chatterbox jest wycofany; przed publikacją sprawdzić warunki wzorców głosu |

### P10. Uwagi czytelników

| | |
| --- | --- |
| **Wejście** | „zgłoś uwagę” przy wpisie albo odnośnik w stopce |
| **Przetwarzanie** | otwarcie formularza GitHub Issues z numerem i tytułem proroctwa w temacie |
| **Wyjście** | publiczne zgłoszenie w repozytorium; strona niczego nie zbiera |
| **Ograniczenie** | wymaga konta GitHub |

## 7. Interfejs `/fragment`

| Zapytanie | Źródło |
| --- | --- |
| `?id=<rozdział Deon>&od=<n>&do=<m>` | biblia.deon.pl (BT) |
| `?v=VULGATE\|NIV\|NRSVCE&ref=<Book c:v[-v]>` | biblegateway.com |

Odpowiedź `200`: `{ "verses": [ { "n" lub "key", "text", "sig" } ], "source": "<adres>" }`. `sig` pojawia się, gdy Worker ma klucz.
Worker ustawia `max-age=3600`, ale na domenie przeglądarka dostaje 14400; strona pobiera więc z `cache: "no-cache"`,
inaczej kopia sprzed dodania lub zmiany klucza wyłącza głos Google.

| Kod | Znaczenie |
| --- | --- |
| 403 | zapytanie spoza listy dozwolonych lub metoda inna niż GET |
| 400 | złe parametry |
| 404 | nie znaleziono wersetów |
| 502 | źródło nie odpowiada |

Publicznie przechodzą tylko zapytania, które wysyła sama aplikacja (1923). Niczego nie zapisujemy poza pamięcią podręczną Cloudflare.

### Interfejs `/tts`

| Zapytanie | Odpowiedź |
| --- | --- |
| `?status` | `{ "ok": true }`, gdy jest klucz |
| `?lang=he\|grc&text=…` | `200`/`206` MP3 dla tekstu z listy skrótów |
| `?lang=pl\|la\|en&text=…&sig=…` | `200`/`206` MP3 dla podpisanego wersetu |

Kody błędów: `400` złe parametry, `403` tekst spoza strony lub zły podpis, `405` metoda, `429` limit miesięczny, `502` błąd Google, `503` brak klucza.

## 8. Eksploatacja

| Czynność | Polecenie |
| --- | --- |
| testy | `node test.js` |
| podgląd lokalny | `node reader/dev.mjs` → <http://127.0.0.1:8765> |
| logowanie do Cloudflare | `npx wrangler@4.171.1 login --scopes account:read user:read workers:write workers_scripts:write workers_routes:write zone:read` |
| wdrożenie | `npx wrangler@4.171.1 deploy` (sam uruchamia `reader/build.mjs`) |
| cofnięcie wersji | `npx wrangler@4.171.1 rollback` |
| wylogowanie | `npx wrangler@4.171.1 logout` |

**Klucz lektora:** projekt Google `pismo-tts` → Dane logowania → klucz ograniczony do Cloud Text-to-Speech API →
Cloudflare: Worker → Settings → Variables and Secrets → Secret `GOOGLE_TTS_KEY`. Wymiana po wycieku: usuń klucz w Google, utwórz nowy, podmień sekret.

**Wyłączenie lektora:** usuń sekret; strona wróci do lektora przeglądarki. **Wyłączenie serwisu:** usuń domenę Workera w Cloudflare.

**Po zmianie danych:** `node test.js`, potem wdrożenie; lista dozwolonych zapytań przeliczy się sama.

**Po wdrożeniu sprawdź:** stronę główną (351 wpisów), dymek przy dowolnym odnośniku (wszystkie linie wypełnione), `/fragment?id=1&od=1&do=60` → 403.

### Gdy coś nie działa

| Objaw | Prawdopodobna przyczyna | Działanie |
| --- | --- | --- |
| „—” w linii BT | zmienił się układ strony Deon | popraw `extract()` w `reader/worker.js` |
| „—” w Wulgacie i angielskim | zmienił się układ BibleGateway lub blokada | popraw `extractGateway()` |
| 403 w dymku | wdrożono bez przeliczenia listy | wdróż ponownie |
| brak przycisków czytania | brak głosu w przeglądarce | Edge albo dodanie głosu w systemie |
| cisza na iPhonie | tryb cichy | wyłącz |
| „czytaj” zamiast „słuchaj” | brak sekretu, stara karta albo limit | sprawdź `/tts?status`, odśwież stronę |
| `502` z `/tts` | klucz, płatności lub limit w Google | dziennik Workera, konsola Google |

Serwis nie ma monitoringu ani alertów; awarię źródła widać dopiero w dymku.

## 9. Testy

`node test.js` sprawdza: dane katalogu i linki, przeliczanie numeracji, kompletność słów i haseł, Septuagintę,
nazwy nagrań, opis gramatyczny przyimków, wybór głosu, to, że `dist/` się buduje, oraz lektora w chmurze
(odmowy, podpisy, `Range`, limit) na udawanym Google.

**Sprawdzone ręcznie 7.12.2026:** synteza na żywo w pięciu językach (`200` i `206`). Brzmienia i fizycznego iPhone’a nie sprawdzono.

**Nie sprawdza:** wycinania tekstu z prawdziwych stron źródłowych, wyglądu, zachowania w przeglądarkach.

## 10. Bezpieczeństwo i prywatność

- Brak kont, ciasteczek śledzących i danych osobowych; w `localStorage` tylko motyw.
- Nagłówki: `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `X-Frame-Options: DENY`.
- Pośrednik ma stałe adresy docelowe i listę dozwolonych zapytań.
- Publiczne są wyłącznie pliki z `dist/`.
- W repozytorium nie ma kluczy ani haseł.
- Lektor przeglądarki może wysyłać czytany tekst do dostawcy głosu (np. głosy internetowe w Edge).
- Klucz Google jest tylko sekretem Workera; `.env*` i `.dev.vars*` są pomijane przez git.
- Cloudflare przetwarza adresy IP; czytany tekst trafia do Google. Informacja o tym jest w stopce.
- Strona ma `noindex, noarchive`, czyli prosi wyszukiwarki, aby jej nie indeksowały. To nie jest ograniczenie dostępu.

## 11. Licencje i prawa

| Materiał | Status |
| --- | --- |
| Biblia Tysiąclecia | © Pallottinum; cytat na żywo, **bez zgody wydawcy** |
| NIV | © Biblica; jak wyżej |
| Wulgata klementyńska | domena publiczna |
| STEPBible | CC BY 4.0, wymagane przypisanie (stopka) |
| Septuaginta (QuantForge/lxx) | CC BY-SA 4.0; `septuaginta.json` na tej samej licencji |
| nagrania z chmury | synteza z tekstów powyżej; nie zmienia praw do tekstu |
| NRSVCE (księgi deuterokanoniczne) | © właściciel przekładu, jak NIV |
| lista odnośników | alphaadv.net, podane źródło |
| kod | plik `LICENSE` w repozytorium |

Prawo cytatu przy tej skali nie jest pewne. To największe ryzyko publicznej wersji.
Strona może pokazać 1141 unikalnych wersetów, a ogólna zgoda Biblica na NIV obejmuje do 500 (<https://www.biblica.com/permissions/>).
Oznaczenie „PoC” informuje o charakterze projektu, ale nie zastępuje zgody właściciela praw.

Zgłoszenia właścicieli praw: <https://github.com/o2eric/PropheciesPL/issues>.

## 12. Decyzje

| Decyzja | Powód |
| --- | --- |
| jeden plik, bez bibliotek | mała strona, łatwe utrzymanie |
| teksty chronione tylko na żywo | nie przechowywać cudzych przekładów |
| lista dozwolonych zapytań | pośrednik nie może służyć do pobierania Biblii |
| jasny motyw domyślny | czytelność na telefonie |
| usunięte „przekłady” przy odnośnikach | te same linki są w dymku |
| Google WaveNet | darmowa pula 4 mln znaków pokrywa wszystkie teksty strony |
| lektor przez Worker | klucz nie trafia do przeglądarki, czytane są tylko teksty strony |

## 13. Ograniczenia i następne kroki

1. Zapytać Pallottinum i Biblicę o zgodę.
2. Przejrzeć merytorycznie tytuły, opisy i maszynowe tłumaczenia słownika.
3. Przetestować odsłuch na iPhonie i telefonie z Androidem.
4. Uporządkować skrypty budowy danych, aby działały od zera.
5. Dodać prosty monitoring `/fragment` i `/tts`.
6. Scalić gałąź z `main` (decyzja właściciela).
