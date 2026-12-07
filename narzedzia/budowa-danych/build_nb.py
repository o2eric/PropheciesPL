"""Buduje notatnik Kaggle z próbką nagrań. Uruchom: python -I build_nb.py"""
import json, os, sys, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding='utf-8')
ROOT = 'C:/AI/PropheciesPL/'
words = json.load(open(ROOT + 'slowa.json', encoding='utf-8'))['v']
lxx = json.load(open(ROOT + 'septuaginta.json', encoding='utf-8'))['v']


def join(ws):
    out = ''
    for w in ws:
        out += w[0] + ('' if w[0].endswith('\u05be') else ' ')
    return out.strip()


def vulgate(ref):
    url = 'http://127.0.0.1:8765/fragment?' + urllib.parse.urlencode({'v': 'VULGATE', 'ref': ref})
    return ' '.join(v['text'] for v in json.load(urllib.request.urlopen(url, timeout=60))['verses'])


SAMPLE = [
    ('hbr', 'Iz 7,14', join(words['Iz 7,14'])),
    ('hbr', 'Ps 22,17', join(words['Ps 22,17'])),
    ('hbr', 'Rdz 3,15', join(words['Rdz 3,15'])),
    ('gr', 'Mt 1,23', join(words['Mt 1,23'])),
    ('gr', 'J 19,24', join(words['J 19,24'])),
    ('lxx', 'Iz 7,14', join(lxx['Iz 7,14']['w'])),
    ('lxx', 'Ps 22,17', join(lxx['Ps 22,17']['w'])),
    ('vul', 'Iz 7,14', vulgate('Isaiah 7:14')),
    ('vul', 'Rdz 3,15', vulgate('Genesis 3:15')),
    ('vul', 'Ps 22,17', vulgate('Psalm 21:17')),
]

SCRIPT = r'''
import os, re, subprocess, sys, unicodedata, urllib.request

# Imię Boże (JHWH) czytane zwyczajowo jako „Adonaj”. False = lektor czyta zapis.
IMIE_JAKO_ADONAJ = True

OUT = "/kaggle/working/audio"
VOICES = "https://storage.googleapis.com/chatterbox-demo-samples/mtl_prompts/"
# warstwa -> (język modelu, wzorzec głosu)
LAYERS = {"hbr": ("he", "he_m1.flac"), "gr": ("el", "el_m.flac"), "lxx": ("el", "el_m.flac"), "vul": ("it", "it_m1.flac")}


def prepare(layer, text):
    """Tekst dla lektora."""
    if layer == "hbr":
        text = re.sub("[\u0591-\u05AF\u05BD\u05C0\u05C3]", "", text)  # kantylacja
        if IMIE_JAKO_ADONAJ:
            niqqud = "[\u05B0-\u05BC\u05C1\u05C2\u05C7]*"
            name = niqqud.join("\u05D9\u05D4\u05D5\u05D4") + niqqud
            text = re.sub(name, "\u05D0\u05B2\u05D3\u05B9\u05E0\u05B8\u05D9", text)
        return text
    if layer in ("gr", "lxx"):
        # głos nowogrecki: jeden akcent, bez przydechów
        text = unicodedata.normalize("NFD", text)
        text = re.sub("[\u0313\u0314\u0345\\[\\]]", "", text)
        text = re.sub("[\u0300\u0342]", "\u0301", text)
        return unicodedata.normalize("NFC", text)
    # łacina w wymowie kościelnej dla głosu włoskiego
    text = re.sub("ae|oe|æ|œ", "e", text)
    text = re.sub("Ae|Oe|Æ|Œ", "E", text)
    return re.sub("(?<![stxSTX])ti(?=[aeiou])", "zi", text)


def split(text, limit=280):
    """Model przyjmuje do 300 znaków: dzielimy po interpunkcji, w ostateczności po słowach."""
    parts, current = [], ""
    for piece in re.split("(?<=[.;:,·!?\u05C3])\\s+", text.strip()):
        for word in ([piece] if len(piece) <= limit else piece.split()):
            if current and len(current) + 1 + len(word) > limit:
                parts.append(current)
                current = word
            else:
                current = (current + " " + word).strip()
    return parts + [current] if current else parts


def main(items):
    import torch, torchaudio
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    model = ChatterboxMultilingualTTS.from_pretrained(device="cuda", t3_model="v3")
    for layer, ref, raw in items:
        path = f"{OUT}/{layer}/{ref.replace(' ', '_').replace(',', '_')}.mp3"
        if os.path.exists(path):
            continue  # wznowienie po przerwie
        os.makedirs(os.path.dirname(path), exist_ok=True)
        language, prompt = LAYERS[layer]
        if not os.path.exists(prompt):
            urllib.request.urlretrieve(VOICES + prompt, prompt)
        torch.manual_seed(1)
        silence = torch.zeros(1, int(model.sr * 0.25))
        pieces = []
        for part in split(prepare(layer, raw)):
            wav = model.generate(part, language_id=language, audio_prompt_path=prompt)
            pieces += [wav.cpu(), silence]
        torchaudio.save("tmp.wav", torch.cat(pieces[:-1], dim=1), model.sr)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "tmp.wav", "-ac", "1", "-b:a", "64k", path], check=True)
        print("gotowe", path, flush=True)
'''


def code(source):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': source}


def markdown(source):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': source}


items = 'ITEMS = [\n' + ''.join(f'    ({l!r}, {r!r}, {t!r}),\n' for l, r, t in SAMPLE) + ']\n'
cells = [
    markdown('# PropheciesPL: próbka nagrań (Chatterbox Multilingual V3)\n\n'
             'Przed uruchomieniem, w prawym panelu **Session options**: Accelerator = **GPU T4 x2**, Internet = **On**.\n\n'
             'Potem **Run All**. Na końcu odsłuchasz 10 nagrań i pobierzesz `probka.zip`; rozpakuj go do folderu `audio/` aplikacji.\n\n'
             'Teksty: hebrajski i grecki NT ze STEP Bible (CC BY 4.0), Septuaginta Swete’a przez QuantForge/lxx (CC BY-SA 4.0), '
             'Wulgata klementyńska (domena publiczna). Nagrania zawierają niesłyszalny znak wodny mowy syntetycznej (Perth). '
             'Wzorce głosu pochodzą z demo Chatterbox; ich warunki sprawdź przed publikacją nagrań.'),
    code('# instalacja trwa kilka minut; ostrzeżenia o konfliktach wersji można zignorować\n'
         '!pip install -q chatterbox-tts==0.1.7 torchvision==0.21.0 "setuptools<81"'),
    code('%%writefile /kaggle/working/nagraj.py\n' + SCRIPT.strip() + '\n\n\n' + items + '\nif __name__ == "__main__":\n    main(ITEMS)\n'),
    code('# osobny proces widzi świeżo zainstalowane biblioteki bez restartu notatnika\n'
         '!cd /kaggle/working && python nagraj.py'),
    code('from IPython.display import Audio, display\nimport glob, shutil\n\n'
         'for path in sorted(glob.glob("/kaggle/working/audio/*/*.mp3")):\n'
         '    print(path.split("audio/")[1])\n'
         '    display(Audio(path))\n\n'
         '# spis nagrań dla aplikacji\n'
         'import json\n'
         'names = sorted(p.split("audio/")[1] for p in glob.glob("/kaggle/working/audio/*/*.mp3"))\n'
         'json.dump(names, open("/kaggle/working/audio/index.json", "w"))\n'
         'shutil.make_archive("/kaggle/working/probka", "zip", "/kaggle/working/audio")'),
]
os.makedirs(ROOT + 'tts', exist_ok=True)
notebook = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                         'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 4}
json.dump(notebook, open(ROOT + 'tts/probka_kaggle.ipynb', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# kontrola przygotowania tekstu, bez modelu
script = {}
exec(SCRIPT + items, script)
for layer, ref, raw in SAMPLE:
    parts = script['split'](script['prepare'](layer, raw))
    assert parts and all(len(p) <= 300 for p in parts), (layer, ref)
    assert ' '.join(parts).split() == script['prepare'](layer, raw).split(), (layer, ref)
    print(layer, ref, len(raw), 'znaków,', len(parts), 'cz. |', ' / '.join(parts)[:90])
assert script['prepare']('vul', 'gratia caelum') == 'grazia celum'
assert '\u05d0' in script['prepare']('hbr', '\u05d9\u05b0\u05d4\u05d5\u05b8\u05d4')
long = script['split']('słowo ' * 200)
assert max(map(len, long)) <= 300 and len(long) > 3
print('OK')
