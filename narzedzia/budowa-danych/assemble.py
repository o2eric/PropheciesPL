import json, glob, html, re, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
TAB, NL = chr(9), chr(10)
ROOT = 'C:/AI/PropheciesPL/'

verses = json.load(open('words_raw.json', encoding='utf-8'))
lex = json.load(open('lex_raw.json', encoding='utf-8'))
glosses = json.load(open('glosses.json', encoding='utf-8'))

# ---------- tłumaczenia ----------
gl = {}
for f in glob.glob('tr/gl*.out'):
    for line in open(f, encoding='utf-8'):
        i, sep, t = line.rstrip(NL).partition(TAB)
        if sep and i.strip().isdigit():
            gl[int(i)] = html.unescape(t.strip())
pl_gloss = {t: gl[i] for i, t in enumerate(glosses) if gl.get(i)}
tr = {}
for f in sorted(glob.glob('tr/lex*.out')):
    for line in open(f, encoding='utf-8'):
        col = [c.strip() for c in line.rstrip(NL).split(TAB)]
        if len(col) >= 3 and col[0] in lex:
            tr[col[0]] = (col[1], col[2], f)
# ręczne poprawki po przeglądzie
OVERRIDE = {
    'G0725': ('coś do uchwycenia', 'chwytanie, rabunek; łup, zdobycz; coś, co należy kurczowo trzymać'),
    'G1437': ('jeśli', 'jeśli, jeżeli; gdyby; kiedykolwiek (w połączeniu z zaimkami)'),
    'G1438': ('siebie (samego)', 'siebie samego, siebie samej; samych siebie; siebie nawzajem; swój własny'),
    'G1442': ('siódmy', 'siódmy'),
    'G1447': ('po hebrajsku', 'po hebrajsku; w innych miejscach: po aramejsku'),
    'G1448': ('zbliżać się', 'przybliżać (coś); zbliżać się, nadchodzić (o miejscu i czasie)'),
    'G1451': ('blisko', 'blisko (o miejscu); wkrótce, niedługo (o czasie); przenośnie: bliski'),
    'H5959': ('panna, młoda kobieta', 'dziewica, młoda kobieta; w wieku zamążpójścia; panna lub nowo zamężna'),
}
for code, (main, rest) in OVERRIDE.items():
    tr[code] = (main, rest, 'reczne')
CLEAN = {'морze': 'morze', 'rami на,': 'ramię,', 'на,': 'ramię,', 'obiatа;': 'obiata;'}
for code, (main, rest, f) in list(tr.items()):
    for bad, good in CLEAN.items():
        main, rest = main.replace(bad, good), rest.replace(bad, good)
    tr[code] = (main, rest, f)
print('fraz przetłumaczonych', len(pl_gloss), 'z', len(glosses), '| haseł', len(tr), 'z', len(lex))


# greka: pełniejsze opracowanie (z budową i niuansem) zastępuje pierwsze
notes = {}
for f in sorted(glob.glob('tr/grx*.out')):
    for line in open(f, encoding='utf-8'):
        col = [c.strip() for c in line.rstrip(NL).split(TAB)]
        if len(col) >= 3 and col[0] in lex and col[0][0] == 'G' and col[0] not in OVERRIDE:
            tr[col[0]] = (col[1], col[2], 'grx')
            # wahania modelu („…? Nie –”) odrzucamy w całości
            if len(col) > 3 and col[3] not in ('-', '') and '? ' not in col[3]:
                notes[col[0]] = col[3]
print('haseł z budową i niuansem', len(notes))


def senses(text):
    out = []
    for s in text.split(';'):
        s = s.strip()
        if s and s not in out:
            out.append(s)
    return out


# wtręty cyrylicy i chińskiego z modelu
STRAY = {'(абс.': '(abs.', 'jako系统': 'jako system', 'жена)': 'żona)', 'морze': 'morze', 'атtyckiej': 'attyckiej', 'miękkа': 'miękka'}


def clean(text):
    for bad, good in STRAY.items():
        text = text.replace(bad, good)
    return text


notes = {c: clean(n) for c, n in notes.items()}
tr = {c: (clean(m), clean(r), f) for c, (m, r, f) in tr.items()}
out_lex = {}
for code, x in lex.items():
    main, rest, f = tr.get(code, ('', '', ''))
    parts = senses(rest)
    # część paczek zwróciła grecki lemat zamiast polskiego znaczenia
    if parts and any(0x370 <= ord(ch) <= 0x3ff or 0x1f00 <= ord(ch) <= 0x1fff for ch in main):
        main = parts[0]
    # w paczce 05 model zostawił glosę po angielsku
    if parts and f != 'reczne' and ('lex05' in f or main.lower() == x['en'].lower() and main.startswith('to ')):
        main = parts[0]
    if main and not x['en'][:1].isupper():
        main = main[:1].lower() + main[1:]
    out_lex[code] = {'l': x['l'], 't': x['t'], 'pl': main, 'z': parts, 'en': x['en'], 'def': x['def'],
                     'n': notes.get(code, ''), 'same': [[s[0], s[1], pl_gloss.get(s[2], ''), s[2]] for s in x['same']]}

# ---------- gramatyka ----------
G = {'m': 'r. męski', 'f': 'r. żeński', 'b': 'r. wspólny', 'c': 'r. wspólny'}
N = {'s': 'l. poj.', 'p': 'l. mn.', 'd': 'l. podwójna'}
STATE = {'a': 'st. absolutny', 'c': 'st. konstrukcyjny', 'd': 'st. określony'}
PERS = {'1': '1. os.', '2': '2. os.', '3': '3. os.'}
STEM_H = dict(q='qal', N='nifal', p='piel', P='pual', h='hifil', H='hofal', t='hitpael', o='polel', O='polal', r='hitpolel', m='poel', M='poal', k='palel', K='pulal', Q='qal bierny', l='pilpel', L='polpal', f='hitpalpel', D='nitpael', j='pealal', i='pilel', u='hotpaal', c='tifil', v='hisztafel', w='nitpalel', y='nitpoel', z='hitpoel')
STEM_A = dict(q='peal', Q='peil', u='hitpeel', p='pael', P='itpaal', M='hitpaal', a='afel', h='hafel', s='szafel', e='szafel', H='hofal', i='itpeel', t='hisztafel', v='isztafel', w='hitafel', o='polel', z='itpoel', r='hitpolel', f='hitpalpel', b='hefal', c='tifel', m='poel', l='palpel', L='itpalpel', O='itpolel', G='ittafal')
ASPECT = dict(p='perfectum', q='perfectum następcze', i='imperfectum', w='imperfectum następcze', h='kohortatiwus', j='jussiwus', v='tryb rozkazujący', r='imiesłów czynny', s='imiesłów bierny', a='bezokolicznik absolutny', c='bezokolicznik konstrukcyjny', u='imperfectum ze spójnikiem')


def heb_segment(s, aramaic):
    kind, rest = s[0], s[1:]
    parts = []
    if kind == 'N':
        parts = [{'c': 'rzeczownik', 'g': 'rzeczownik (przynależność)', 'p': 'nazwa własna'}.get(rest[:1], 'rzeczownik')]
        parts += [m.get(c) for m, c in zip((G, N, STATE), rest[1:4])]
    elif kind == 'A':
        parts = [{'a': 'przymiotnik', 'c': 'liczebnik główny', 'o': 'liczebnik porządkowy', 'g': 'przymiotnik (przynależność)'}.get(rest[:1], 'przymiotnik')]
        parts += [m.get(c) for m, c in zip((G, N, STATE), rest[1:4])]
    elif kind == 'V':
        stem, asp, tail = rest[:1], rest[1:2], rest[2:]
        parts = ['czasownik', (STEM_A if aramaic else STEM_H).get(stem, stem), ASPECT.get(asp, asp)]
        if asp in ('r', 's'):
            parts += [m.get(c) for m, c in zip((G, N, STATE), tail)]
        elif tail[:1] in PERS:
            parts += [PERS[tail[0]]] + [m.get(c) for m, c in zip((G, N), tail[1:3])]
    elif kind == 'P':
        parts = [{'d': 'zaimek wskazujący', 'f': 'zaimek nieokreślony', 'i': 'zaimek pytajny', 'p': 'zaimek osobowy', 'r': 'zaimek względny'}.get(rest[:1], 'zaimek')]
        tail = rest[1:]
        if tail[:1] in PERS:
            parts.append(PERS[tail[0]])
            tail = tail[1:]
        parts += [m.get(c) for m, c in zip((G, N), tail)]
    elif kind == 'S':
        if rest[:1] == 'p':
            parts = ['przyrostek zaimkowy', PERS.get(rest[1:2])] + [m.get(c) for m, c in zip((G, N), rest[2:4])]
        else:
            parts = [{'d': 'he kierunku', 'h': 'he paragogiczne', 'n': 'nun paragogiczne'}.get(rest[:1], 'przyrostek')]
    elif kind == 'T':
        parts = [{'a': 'partykuła twierdząca', 'd': 'rodzajnik', 'e': 'partykuła zachęty', 'i': 'partykuła pytajna', 'j': 'wykrzyknik', 'm': 'partykuła wskazująca', 'n': 'przeczenie', 'o': 'znacznik dopełnienia', 'r': 'partykuła względna', 'c': 'partykuła warunkowa'}.get(rest[:1], 'partykuła')]
    else:
        parts = [{'C': 'spójnik', 'c': 'spójnik', 'D': 'przysłówek', 'R': 'przyimek'}.get(kind, kind)]
        if kind == 'R' and rest[:1] == 'd':
            parts.append('z rodzajnikiem')
    return ', '.join(p for p in parts if p)


CASE = dict(N='mianownik', G='dopełniacz', D='celownik', A='biernik', V='wołacz')
GNUM = dict(S='l. poj.', P='l. mn.')
GGEN = dict(M='r. męski', F='r. żeński', N='r. nijaki')
TENSE = dict(P='czas teraźniejszy', I='imperfectum', F='czas przyszły', A='aoryst', R='perfectum', L='plusquamperfectum')
VOICE = dict(A='strona czynna', M='strona medialna', P='strona bierna', E='medialna lub bierna', D='medialna (deponens)', O='bierna (deponens)', N='medialna lub bierna (deponens)', Q='czynna bezosobowa', X='bez strony')
MOOD = dict(I='tryb oznajmujący', S='tryb łączący', O='tryb życzący', M='tryb rozkazujący', N='bezokolicznik', P='imiesłów')
POS = {'N': 'rzeczownik', 'A': 'przymiotnik', 'T': 'rodzajnik', 'R': 'zaimek względny', 'P': 'zaimek osobowy', 'D': 'zaimek wskazujący', 'F': 'zaimek zwrotny', 'I': 'zaimek pytajny', 'X': 'zaimek nieokreślony', 'S': 'zaimek dzierżawczy', 'C': 'zaimek wzajemny', 'K': 'zaimek korelatywny', 'Q': 'zaimek korelatywny', 'PREP': 'przyimek', 'CONJ': 'spójnik', 'ADV': 'przysłówek', 'PRT': 'partykuła', 'COND': 'spójnik warunkowy', 'INJ': 'wykrzyknik', 'HEB': 'wyraz hebrajski', 'ARAM': 'wyraz aramejski'}
SUFFIX = dict(P='imię osoby', T='tytuł', L='nazwa miejsca', LG='nazwa ludu', PG='przydomek', C='stopień wyższy', S='stopień najwyższy', N='z przeczeniem', I='pytajny', K='forma ściągnięta')


def cng(s):
    out = []
    if s[:1] in PERS:
        out.append(PERS[s[0]])
        s = s[1:]
    if s[:1] in CASE:
        out.append(CASE[s[0]])
        s = s[1:]
    if s[:1] in GNUM:
        out.append(GNUM[s[0]])
        s = s[1:]
    if s[:1] in GGEN:
        out.append(GGEN[s[0]])
    return out


def greek(code):
    seg = code.split('-')
    if seg[0] == 'V' and len(seg) > 1:
        t = seg[1].lstrip('2')
        parts = ['czasownik', TENSE.get(t[:1]), VOICE.get(t[1:2]), MOOD.get(t[2:3])]
        if len(seg) > 2:
            tail = seg[2]
            if t[2:3] == 'P':
                parts += cng(tail)
            else:
                parts += [PERS.get(tail[:1]), GNUM.get(tail[1:2])]
        return ', '.join(p for p in parts if p)
    parts = [POS.get(seg[0], seg[0])]
    for i, s in enumerate(seg[1:]):
        parts += cng(s) if i == 0 and seg[0] not in ('PREP', 'CONJ', 'ADV', 'PRT', 'COND', 'INJ') and s not in ('LI', 'PRI', 'NUI', 'OI') else [SUFFIX.get(s)]
    return ', '.join(p for p in parts if p)


def grammar(code, lexcode):
    if lexcode[0] == 'G':
        return greek(code)
    aramaic = code[0] == 'A'
    segs = code[1:].split('/')
    return ' + '.join(heb_segment(s, aramaic) for s in segs if s)


gram, out_v = {}, {}
for ref, ws in verses.items():
    row = []
    for surface, translit, lc, g, here, var, flag in ws:
        key = lc[0] + g
        gram.setdefault(key, grammar(g, lc))
        pl = pl_gloss.get(here, '')
        # samo angielskie „for” przy tych spójnikach znaczy „bo”, nie „dla”
        if lc[:5] in ('H3588', 'G1063', 'G3754'):
            pl = ' '.join('bo' if w.lower() == 'dla' else w for w in pl.split(' '))
        row.append([surface, translit, lc, key, pl, here, var, flag])
    out_v[ref] = row

json.dump({'g': gram, 'v': out_v}, open(ROOT + 'slowa.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(out_lex, open(ROOT + 'slownik.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('bez polskiego znaczenia:', sum(1 for x in out_lex.values() if not x['pl']), '| bez listy znaczeń:', sum(1 for x in out_lex.values() if not x['z']),
      '| słów bez tłumaczenia kontekstowego:', sum(1 for ws in out_v.values() for w in ws if not w[4]))
print('przykłady gramatyki:', [(k, gram[k]) for k in list(gram)[:6]])
print('Greek:', [(k, v) for k, v in gram.items() if k.startswith('GV')][:4])

d = json.load(open('lxx_data.json', encoding='utf-8'))
d = {'license': 'CC BY-SA 4.0; H.B. Swete, First1KGreek, QuantForgeSoftware/lxx@46258f8', **d}
d['g'] = {'L' + k: v for k, v in d['g'].items()}
for v in d['v'].values():
    for w in v['w']:
        w[3] = 'L' + w[3]
json.dump(d, open(ROOT + 'septuaginta.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
