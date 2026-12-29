"""Builds the question sets of Dr Brain Kids (class 1 to 6) from the texts in source/ and checks every question.

    python tools/build.py          writes sets/ (a folder for every set, one small file for every main point) and sets/index.json

Every class can have its own set: source/class-5 is the set that was made for class 5. rules.json says which class uses which set, how much a complete set
holds, how much a child of each class can take in, and how long the voice waits between two parts.

A text file holds topics like this:

    # number | title in Hindi | title in English
    one line for every main point, the parts between | (which parts: see the function of the subject below)

HOW A TEXT IS WRITTEN IN THE JSON. A lesson, a long explanation and a question are all a list of parts with pauses between them:

    [{"do": ["खाली जगह भरो", "Fill the gap"]}, 700, {"big": "Good ____, teacher."}, 600, {"mean": "नमस्ते टीचर।"}]

    do      the heading: what has to be done. Stands on top, small
    big     the real thing, large. A question has exactly one
    mean    what it means, right below it
    text    an ordinary line
    say     is only spoken, never shown
    number  how many thousandths of a second the voice is silent here

The same list makes the page and the voice, so both always show and say the same parts. A text is one string, or two: Hindi and English.
Nothing is written when a check fails.
"""
import io, json, os, random, re, sys, zlib, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = json.load(open(os.path.join(ROOT, "rules.json"), encoding="utf8")); POINTS, KINDS = RULES["complete"]["points"], RULES["complete"]["questions"]
HEAD, BIG, LINE, LONG = (RULES["pause"][k] for k in ("after the heading", "after the question", "after a line", "inside a long explanation"))
SET = {} # the set that is being built: n, state, english, hindi, answers
sys.stdout.reconfigure(encoding="utf8"); faults = []
def fault(where, what): faults.append(f"{where}: {what}")
def dice(*k): return random.Random(zlib.crc32("/".join(map(str, k)).encode()))
def cap(s): return s[:1].upper() + s[1:]
def an(s): return re.sub(r"\b([Aa]) (?=(?!uni|use|one|eu)[aeiou])", r"\1n ", s)
def bare(s): return re.sub(r"[^\w\u0900-\u097f ]", "", s).lower().split()

def topics(name):
    """The topics of one subject: number, titles, options (lines with a sign in front) and rows."""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "source", f"class-{SET['n']}", name, "*.txt"))):
        for n, line in enumerate(open(f, encoding="utf8"), 1):
            line = line.strip()
            if not line or line.startswith("//"): continue
            if line.startswith("#"):
                p = [x.strip() for x in line[1:].split("|")]
                if len(p) != 3: fault(f"{f}:{n}", "title needs three parts"); continue
                out.append({"n": p[0], "title": [p[1], p[2]], "opt": {}, "rows": [], "at": f"{os.path.basename(f)}:{n}"})
            elif line[0] in ">?~=": out[-1]["opt"].setdefault(line[0], []).append([x.strip() for x in line[1:].split("|")])
            else: out[-1]["rows"].append([x.strip() for x in line.split("|")])
    return out

def talk(*parts):
    """Puts the pauses between the parts. A number that is already there stays."""
    out = []
    for p in parts:
        if out and not isinstance(p, int) and not isinstance(out[-1], int): out.append(HEAD if "do" in out[-1] else BIG if "big" in out[-1] else LINE)
        out.append(p)
    return out
def long(*parts):
    """A long explanation: shorter pauses, because there are many."""
    out = []
    for p in parts:
        if p is None: continue
        if out: out.append(HEAD if "do" in out[-1] else LONG)
        out.append(p)
    return out
def q(do, big, yes, no, mean=None, text=None, **more): return {"ask": talk(*[p for p in ({"do": do}, text and {"text": text}, {"big": big}, mean and {"mean": mean}) if p]), "yes": yes, "no": no[:SET["answers"] - 1], **more}
def others(rows, i, get, r, spare=()):
    """Wrong answers: other points of the same topic, all different from the right one. A small topic takes the rest from spare."""
    mine = get(rows[i]); key = lambda v: json.dumps(v, ensure_ascii=False).lower(); seen = {key(mine)}; out = []
    order = [rows[j] for j in range(len(rows)) if j != i]; r.shuffle(order); spare = list(spare); r.shuffle(spare)
    for y in [get(x) for x in order] + spare:
        if key(y) not in seen: seen.add(key(y)); out.append(y)
        if len(out) == 3: break
    return out
def tiles(sentence, extra, r):
    """The words of a sentence as cards, with a few that do not belong there."""
    w = [x for x in re.sub(r"[.?!,]", " ", sentence).split()]; w += [x for x in extra if x.lower() not in [y.lower() for y in w]][:2]
    k = list(range(len(w))); r.shuffle(k)
    if [w[i] for i in k][:len(bare(sentence))] == w[:len(bare(sentence))]: k.reverse()
    return [w[i] for i in k]

# ------------------------------------------------------------------ English Speaking
# English | Hindi | when (Hindi, after "जब") | when (English, after "When") | word: wrong, wrong, wrong | three wrong sentences ; | tip Hindi | tip English
def words():
    d = {}
    p = os.path.join(ROOT, "source", "glossary.txt")
    if os.path.exists(p):
        for part in open(p, encoding="utf8").read().replace("\n", ",").split(","):
            if "=" in part: k, v = part.split("=", 1); d[k.strip().lower()] = v.strip()
    return d
GLOSS = words(); unknown = {}
def gloss(e):
    out = []
    for w in re.findall(r"[A-Za-z']+", e):
        k = w.lower()
        if k in ("a", "an", "the", "i", "is", "am", "are", "to", "of", "it", "in", "on", "my", "me", "you", "your", "and", "at", "do", "does", "be", "for", "this", "that", "please", "yes", "no", "not"): continue
        if k in GLOSS:
            if (w.lower(), GLOSS[k]) not in out: out.append((w.lower(), GLOSS[k]))
        else: unknown[k] = unknown.get(k, 0) + 1
    return out[:4]
def speak(all):
    pool = [(t["n"], r[0]) for t in all for r in t["rows"]]
    for t in all:
        rows = t["rows"]; pts = []
        for i, x in enumerate(rows):
            at = f"speak {t['n']}.{i+1} {x[0][:30]}"
            if len(x) != 8: fault(at, f"{len(x)} parts instead of 8"); continue
            e, h, w, v, blank, bad, th, te = x; r = dice("speak", t["n"], i)
            near = [y for u in all if u is not t for y in u["rows"] if len(y) == 8]; word, _, no = blank.partition(":"); word = word.strip(); no = [y.strip() for y in no.split(",")]; bad = [y.strip() for y in bad.split(";")]
            if not re.search(rf"(?<!\w){re.escape(word)}(?!\w)", e): fault(at, f"'{word}' does not stand in the sentence"); continue
            if len(no) != 3 or len(bad) != 3: fault(at, "three wrong answers are needed"); continue
            far = []; order = [y for n, y in pool if abs(int(n) - int(t["n"])) >= 4] or [y for n, y in pool if n != t["n"]]; r.shuffle(order)
            for y in order:
                if y not in far and y != e and len(far) < 3: far.append(y)
            g = gloss(e); gap = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", "____", e, count=1)
            pts.append({"learn": talk({"do": [f"जब {w}, तब बोलो", f"When {v}, say"]}, {"big": e}, {"mean": h}, HEAD, {"say": e}),
                "more": long({"do": ["आराम से समझते हैं", "Let us take it slowly"]}, {"big": e}, {"mean": h}, *[{"text": [f"{k} यानी {m}", f"{k} means {m}"]} for k, m in g], {"text": [th, te]}, {"say": [f"अब सोचो, {w}। तुम मुस्कुराकर बोलते हो", f"Now imagine {v}. You smile and say"]}, {"big": e}), "q": [
                q(["इसे इंग्लिश में बोलो", "Say this in English"], h, e, others(rows, i, lambda y: y[0], r, [y[0] for y in near])),
                q(["इसका मतलब चुनो", "Choose the meaning"], e, h, others(rows, i, lambda y: y[1], r, [y[1] for y in near])),
                q(["सोचो, तब तुम क्या कहोगे?", "Imagine this. What do you say?"], [f"{w}।", f"{cap(v)}."], e, far),
                q(["खाली जगह भरो", "Fill the gap"], gap, word, no, mean=h),
                q(["सही वाक्य चुनो", "Choose the right sentence"], ["इनमें से एक ही वाक्य सही बना है।", "Only one of these is built the right way."], e, bad)]})
        yield t, pts

# ------------------------------------------------------------------ Hindi to English
# > rule Hindi | rule English        ? key word: wrong, wrong, wrong        ~ change>to ; change>to ; change>to (typical mistakes)
# Hindi | English | another Hindi sentence with the same pattern | its English
def hindi(all):
    for t in all:
        rows = t["rows"]; pts = []; near = [y for u in all if u is not t for y in u["rows"] if len(y) == 4]; o = t["opt"]; at = f"hindi {t['n']}"
        if not all_in(o, ">?~"): fault(at, "rule, key word or mistakes are missing"); continue
        rule = o[">"][0]; key, _, no = o["?"][0][0].partition(":"); keys = [k.strip() for k in key.split("/")]; no = [y.strip() for y in no.split(",")]; swaps = [y.split(">") for y in o["~"][0][0].split(";")]
        for i, x in enumerate(rows):
            at = f"hindi {t['n']}.{i+1} {x[1][:30] if len(x) > 1 else x}"
            if len(x) != 4: fault(at, f"{len(x)} parts instead of 4"); continue
            h, e, h2, e2 = x; r = dice("hindi", t["n"], i)
            k = next((k for k in keys if re.search(rf"(?<!\w){re.escape(k)}(?!\w)", e)), None)
            if not k: fault(at, f"no key word {keys} in '{e}'"); continue
            wrong = []
            for a, b in [(s[0].strip(), s[1].strip()) for s in swaps]:
                y = re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", b, e, count=1) if a else e; y = cap(re.sub(r"\s+([.?!])", r"\1", re.sub(r"\s+", " ", y)).strip())
                if y != e and y not in wrong: wrong.append(y)
            w = re.findall(r"[^\s]+", e.rstrip(".?!")); end = e[-1]
            for a in range(len(w) - 1): # words in the wrong order fill up what is missing
                if len(wrong) >= 3: break
                z = w[:]; z[a], z[a + 1] = z[a + 1], z[a]; y = cap(" ".join([c if c in ("I",) or c[0].islower() or n == 0 and a > 0 else (c if c[:1].isupper() and n != a + 1 else c.lower()) for n, c in enumerate(z)])) + end
                if y != e and y not in wrong: wrong.append(y)
            wrong = wrong[:3]; miss = [y for y in no if y.lower() != k.lower()][:3]
            if len(wrong) < 3 or len(miss) < 3: fault(at, "not enough wrong answers"); continue
            extra = [y for y in miss if " " not in y]
            pts.append({"learn": talk({"do": ["इसे इंग्लिश में ऐसे बोलते हैं", "This is how you say it in English"]}, {"big": e}, {"mean": h}, HEAD, {"say": e}),
                "more": long({"do": ["इसे मिलकर बनाते हैं", "Let us build it together"]}, {"text": [rule[0], rule[1]]}, {"big": e}, {"mean": h}, {"text": ["इसी तरह", "In the same way"]}, {"big": e2}, {"mean": h2}), "q": [
                q(["शब्दों को सही जगह रखो", "Put the words in order"], h, e, [], tiles=tiles(e, extra, r)),
                q(["इंग्लिश का सही वाक्य चुनो", "Choose the right English sentence"], h, e, wrong),
                q(["इसका मतलब चुनो", "Choose the meaning"], e, h, others(rows, i, lambda y: y[0], r, [y[0] for y in near])),
                q(["खाली जगह भरो", "Fill the gap"], re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", "____", e, count=1), k, miss, mean=h),
                q(["अब यह वाक्य ख़ुद बनाओ", "Now build this one yourself"], h2, e2, [], tiles=tiles(e2, extra, dice("h2", t["n"], i)))]})
        yield t, pts
def all_in(o, signs): return all(s in o for s in signs)

# ------------------------------------------------------------------ Word Meaning
# word | meaning | example English | example Hindi | riddle Hindi | riddle English | tip Hindi | tip English
def word(all):
    for t in all:
        rows = t["rows"]; pts = []; near = [y for u in all if u is not t for y in u["rows"] if len(y) == 8]
        for i, x in enumerate(rows):
            at = f"word {t['n']}.{i+1} {x[0]}"
            if len(x) != 8: fault(at, f"{len(x)} parts instead of 8"); continue
            e, h, s, sh, rh, re_, th, te = x; r = dice("word", t["n"], i); m = re.search(rf"(?<!\w){re.escape(e)}(?!\w)", s, re.I)
            if not m: fault(at, "the word does not stand in its example"); continue
            gap = s[:m.start()] + "____" + s[m.end():]
            pts.append({"learn": talk({"do": ["आज का शब्द", "The word of today"]}, {"big": e}, {"mean": h}, HEAD, {"text": s}, {"mean": sh}),
                "more": long({"do": ["ऐसे याद रखो", "Remember it like this"]}, {"big": e}, {"mean": h}, {"text": [th, te]}, {"text": [rh, re_]}, {"big": s}, {"mean": sh}), "q": [
                q(["इसका मतलब चुनो", "Choose the meaning"], e, h, others(rows, i, lambda y: y[1], r, [y[1] for y in near])),
                q(["इंग्लिश का शब्द चुनो", "Choose the English word"], h, e, others(rows, i, lambda y: y[0], r, [y[0] for y in near])),
                q(["पहेली बूझो", "Solve the riddle"], [rh, re_], e, others(rows, i, lambda y: y[0], r, [y[0] for y in near])),
                q(["खाली जगह भरो", "Fill the gap"], gap, e.lower() if m.group().islower() else e, others(rows, i, lambda y: y[0], r, [y[0] for y in near]), mean=sh),
                q(["पूरे वाक्य का मतलब चुनो", "Choose what the sentence means"], s, sh, others(rows, i, lambda y: y[3], r, [y[3] for y in near]))]})
        yield t, pts

# ------------------------------------------------------------------ General Knowledge
# > line Hindi | line English       {k} the thing, {o} the thing before के, को, में (कुत्ते), {a} its answer
# ? question thing to answer Hindi | English
# ? question answer to thing Hindi | English
# ? question after the fact, answered by the answer, Hindi | English
# thing Hindi | thing English | answer Hindi | answer English | one more fact Hindi | one more fact English (it must fit only this thing and must not name it) | why or how to remember it Hindi | English
# = answers | hi/en ; hi/en    = things | hi/en ; hi/en      only for a small topic: more wrong answers
def gk(all):
    for t in all:
        rows = t["rows"]; pts = []; o = t["opt"]; at = f"gk {t['n']}"
        if ">" not in o or len(o.get("?", [])) != 3: fault(at, "the line or the three questions are missing"); continue
        lh, le = o[">"][0]; (ah, ae), (bh, be), (ch, ce) = o["?"]; spare = {k: [[z.strip() for z in y.split("/")] for y in v.split(";")] for k, v in o.get("=", [])}
        for i, x in enumerate(rows):
            at = f"gk {t['n']}.{i+1} {x[1] if len(x) > 1 else x}"
            if len(x) != 8: fault(at, f"{len(x)} parts instead of 8"); continue
            kh, ke, vh, ve, fh, fe, wh, we = x; r = dice("gk", t["n"], i); f = lambda s, y: cap(s.format(k=y[0].split("/")[0], o=y[0].split("/")[-1], a=y[2])); g = lambda s, y: an(cap(s.format(k=y[1], a=y[3])))
            if ke.lower() in fe.lower().split() or kh.split("/")[0] in fh.split(): fault(at, "the fact names the thing")
            if "{o}" in lh + ah + bh and kh.endswith("ा") and "/" not in kh: fault(at, f"{kh}: write it as direct/oblique, like कुत्ता/कुत्ते")
            K = lambda y: [y[0].split("/")[0], y[1]]
            false = []; order = [j for j in range(len(rows)) if j != i]; r.shuffle(order)
            for j in order * 2: # a wrong sentence: another thing with an answer that is not its own
                if len(false) == 3: break
                if len(rows[j]) != 8: continue
                can = [[y[2], y[3]] for y in (rows[(j + s) % len(rows)] for s in range(1, len(rows))) if len(y) == 8 and y[3] != rows[j][3] and not clash(rows, rows[j], y)] + spare.get("answers", [])
                z = next((z for z in ([f(lh, [rows[j][0], rows[j][1], c[0], c[1]]), an(cap(le.format(k=rows[j][1], a=c[1])))] for c in can) if z not in false), None)
                if z: false.append(z)
            line = [f(lh, x), g(le, x)]; good = [y for y in rows if y is x or len(y) == 8 and y[3] != ve]; best = ["सही जवाब चुनो", "Choose the right answer"]
            pts.append({"learn": talk({"do": ["यह याद रखो", "Remember this"]}, {"big": line}, {"text": [fh, fe]}),
                "more": long({"do": ["आराम से समझते हैं", "Let us take it slowly"]}, {"big": line}, {"text": [wh, we]}, {"text": [fh, fe]}, {"text": ["अब इसे घर में किसी को बताओ, फिर कभी नहीं भूलोगे।", "Now tell it to someone at home and you will never forget it."]}), "q": [
                q(best, [f(ah, x), g(ae, x)], [vh, ve], others(rows, i, lambda y: [y[2], y[3]], r, spare.get("answers", []))),
                q(best, [f(bh, x), g(be, x)], K(x), others(good, good.index(x), K, r, spare.get("things", []))),
                q(["पहचानो", "Guess"], [fh, fe], K(x), others(rows, i, K, r, spare.get("things", []))),
                q(["सही बात चुनो", "Choose what is true"], ["इनमें से एक ही बात सही है।", "Only one of these is true."], line, false),
                q(["पहले पहचानो, फिर जवाब दो", "Guess first, then answer"], [ch, ce], [vh, ve], others(rows, i, lambda y: [y[2], y[3]], r, spare.get("answers", [])), text=[fh, fe])]})
        yield t, pts
def clash(rows, a, b): return any(len(y) == 8 and y[1] == a[1] and y[3] == b[3] for y in rows)

# ------------------------------------------------------------------ checks that every question has to pass
sys.path.insert(0, os.path.join(ROOT, "tools"))
from clean import WORDS, HINDI
ORDER = ("do", "big", "mean", "text", "say"); long_ones = {}
def two(v): return v if isinstance(v, list) else [v, v]
def latin(t): return len(re.findall(r"[A-Za-z][A-Za-z']*", t))
def native(t): return len(re.findall(r"[\u0900-\u097f]+", t))
def parts(at, l, question):
    """The rules that keep page and voice clear: parts and pauses take turns, the heading comes first, a question has one big part, its meaning stands right below it."""
    kinds = []
    for n, p in enumerate(l):
        if isinstance(p, int):
            if n in (0, len(l) - 1) or isinstance(l[n - 1], int): fault(at, "a pause has to stand between two parts")
            if not RULES["pause"]["smallest"] <= p <= RULES["pause"]["longest"]: fault(at, f"a pause of {p}")
            continue
        if n and not isinstance(l[n - 1], int): fault(at, "no pause between two parts")
        if len(p) != 1 or next(iter(p)) not in ORDER: fault(at, f"unknown part {list(p)}"); continue
        k, v = next(iter(p.items())); kinds.append(k)
        if isinstance(v, list) and len(v) != 2 or any(not isinstance(y, str) or not y.strip() for y in two(v)): fault(at, f"{k}: one text, or Hindi and English"); continue
        for y in two(v):
            if "____" in y and k != "big": fault(at, f"a gap may only stand in the big part: {y}")
            # one voice reads a part: a whole sentence of each language in the same part would run together
            if k in ("big", "mean") and latin(y) > 2 and native(y) > 2: fault(at, f"{k}: two languages in one part: {y}")
        if question and k == "do" and max(map(len, two(v))) > 42: fault(at, f"the heading is too long: {v}")
        if k == "big":
            for y in two(v):
                if latin(y) > SET["english"] or native(y) > SET["hindi"]: long_ones[SET["n"]] = long_ones.get(SET["n"], 0) + 1; (SET["state"] == "sample" and fault(at, f"too long for class {SET['n']}: {y}"))
    if not kinds or kinds[0] != "do": fault(at, "the heading has to come first")
    if question and kinds.count("big") != 1: fault(at, "a question has one big part")
    # in a lesson an example (text) may have its meaning too; in a question only the big part has one
    if any(k == "mean" and kinds[n - 1] not in (("big",) if question else ("big", "text")) for n, k in enumerate(kinds)): fault(at, "the meaning has to stand right below what it explains")
def check(id, pts):
    if SET["state"] == "sample": low, top = RULES["sample"]["points"]; ok = low <= len(pts) <= top or len(pts) == POINTS
    else: ok = len(pts) == POINTS
    if not ok: fault(id, f"{len(pts)} points instead of {POINTS}")
    lines = set()
    for i, p in enumerate(pts):
        at = f"class {SET['n']} {id}.{i+1}"; key = json.dumps(p["learn"], ensure_ascii=False); parts(at + " lesson", p["learn"], False); parts(at + " explanation", p["more"], False)
        if not KINDS <= len(p["q"]) <= 11: fault(at, f"{len(p['q'])} questions, {KINDS} are needed, 11 are possible")
        if key in lines: fault(at, "the same point twice")
        lines.add(key); asks = {json.dumps([x["ask"], x["yes"]], ensure_ascii=False) for x in p["q"]}
        if len(asks) != len(p["q"]): fault(at, "the same question twice")
        for n, x in enumerate(p["q"]):
            here = f"{at} question {n+1}"; parts(here, x["ask"], True); opts = [x["yes"]] + x["no"]; show = [json.dumps(y, ensure_ascii=False).lower() for y in opts]
            if "tiles" in x:
                need = sorted(bare(x["yes"])); have = sorted(bare(" ".join(x["tiles"])))
                if any(have.count(y) < need.count(y) for y in need): fault(here, "a card is missing")
                if len(x["tiles"]) < 3: fault(here, "too few cards")
                continue
            if len(opts) != SET["answers"]: fault(here, f"{len(opts)} answers instead of {SET['answers']}")
            if len(set(show)) != len(show): fault(here, "two answers are the same")
            for lang in (0, 1): # the answer must not stand in its own question
                y = two(x["yes"])[lang]; a = " ".join(two(next(iter(v.values())))[lang] for v in x["ask"] if isinstance(v, dict))
                if len(y) > 3 and re.search(rf"(?<![\w\u0900-\u097f]){re.escape(y.lower().rstrip('.?!।'))}(?![\w\u0900-\u097f])", a.lower()): fault(here, f"'{y}' stands in '{a}'")
        text = json.dumps(p, ensure_ascii=False); m = WORDS.search(text) or HINDI.search(text)
        if m: fault(at, f"word that is not for children: {m.group()}")
        if "—" in text or "–" in text or "  " in text: fault(at, "dash or double space")

def write(path, o):
    text = json.dumps(o, ensure_ascii=False, separators=(",", ":")); os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and open(path, encoding="utf8").read() == text: return text
    open(path, "w", encoding="utf8", newline="\n").write(text); return text

def topic(name, n): return f"{name}{'' if SET['n'] == 6 else SET['n']}-{int(n):03d}" # the first set has no number in its names: the phones know them like this
def build(n):
    """One set. Returns its files and what the index says about it."""
    c = RULES["classes"][str(n)]; SET.clear(); SET.update(n=n, english=c["english words"], hindi=c["hindi words"], answers=c["answers"], **json.load(open(os.path.join(ROOT, "source", f"class-{n}", "set.json"), encoding="utf8")))
    tree = {}; todo = []; asks = 0
    for name, make in (("speak", speak), ("hindi", hindi), ("word", word), ("gk", gk)):
        all = topics(name); tree[name] = []; ids = set()
        for want, (t, pts) in enumerate(make(all), 1):
            id = topic(name, t["n"])
            if int(t["n"]) != want: fault(t["at"], f"{id} should be number {want}")
            if id in ids: fault(id, "twice")
            ids.add(id); check(id, pts); rev = zlib.crc32(json.dumps(pts, ensure_ascii=False).encode()) % 1000000
            tree[name].append([id, t["title"][0], t["title"][1], rev, len(pts)]); todo += [(f"class-{n}/{name}/{int(t['n']):03d}/{i+1:02d}.json", p) for i, p in enumerate(pts)]; asks += sum(len(p["q"]) for p in pts)
        if len({x[2] for x in tree[name]}) != len(tree[name]): fault(name, "two topics with the same title")
    goal = RULES["complete"]["topics"]; full = all_full(tree, goal)
    if SET["state"] == "complete" and not full: fault(f"class {n}", "is not complete yet, see rules.json")
    return tree, todo, {"state": SET["state"], "topics": sum(map(len, tree.values())), "points": len(todo), "questions": asks}
def all_full(tree, goal): return all(len(tree[k]) >= v and all(x[4] == POINTS for x in tree[k]) for k, v in goal.items())

def main():
    sets = os.path.join(ROOT, "sets"); done = {}; files = []; info = {}
    for d in sorted(glob.glob(os.path.join(ROOT, "source", "class-*"))):
        n = int(d.rsplit("-", 1)[1]); tree, todo, info[str(n)] = build(n); files += todo; done[n] = tree
    use = {k: v["set"] for k, v in RULES["classes"].items()}
    for k, v in use.items():
        if v not in done: fault("rules.json", f"class {k} uses the set {v}, but there is no source/class-{v}")
    if unknown: print("not in the glossary:", ", ".join(f"{k}" for k, v in sorted(unknown.items(), key=lambda y: -y[1])[:120]))
    if faults:
        print(f"{len(faults)} faults"); print("\n".join(faults[:60])); sys.exit(1)
    def version(path, new, same):
        if not os.path.exists(path): return 1
        b = json.load(open(path, encoding="utf8")); return b["v"] if same(b) else b["v"] + 1
    for p, x in files: write(os.path.join(sets, p), x)
    keep = {os.path.normpath(os.path.join(sets, p)) for p, _ in files}
    for f in glob.glob(os.path.join(sets, "*", "*", "*", "*.json")):
        if os.path.normpath(f) not in keep: os.remove(f)
    for n, tree in done.items():
        path = os.path.join(sets, f"class-{n}", "tree.json"); write(path, {"v": version(path, tree, lambda b: b["subjects"] == tree), "set": n, "state": info[str(n)]["state"], "subjects": tree})
    path = os.path.join(sets, "index.json"); write(path, {"v": version(path, use, lambda b: b["classes"] == use and b["sets"] == info), "classes": use, "sets": info})
    for k, v in info.items(): print(f"class {k}: {v['state']:8} {v['topics']:4} topics {v['points']:5} points {v['questions']:6} questions, {long_ones.get(int(k), 0)} long texts")
    print("classes use the sets", use)
main()
