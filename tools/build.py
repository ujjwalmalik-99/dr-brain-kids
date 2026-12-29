"""Builds the question tree of Dr Brain Kids (class 1 to 6) from the texts in source/ and checks every question.

    python tools/build.py          writes data/ (one small file for every main point) and data/tree.json

Every topic has 16 main points, every point 5 different questions and a longer explanation. A text file holds topics like this:

    # number | title in Hindi | title in English
    one line for every main point, the parts between | (which parts: see the function of the subject below)

Nothing is written when a check fails.
"""
import io, json, os, random, re, sys, zlib, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POINTS, KINDS = 16, 5
sys.stdout.reconfigure(encoding="utf8"); faults = []
def fault(where, what): faults.append(f"{where}: {what}")
def dice(*k): return random.Random(zlib.crc32("/".join(map(str, k)).encode()))
def cap(s): return s[:1].upper() + s[1:]
def an(s): return re.sub(r"\b([Aa]) (?=(?!uni|use|one|eu)[aeiou])", r"\1n ", s)
def bare(s): return re.sub(r"[^\w\u0900-\u097f ]", "", s).lower().split()

def topics(name):
    """The topics of one subject: number, titles, options (lines with a sign in front) and rows."""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "source", name, "*.txt"))):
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

def q(hi, en, yes, no, **more): return {"ask": [hi, en], "yes": yes, "no": no, **more}
def others(rows, i, get, r, near=None):
    """Three answers of other points of the same topic, all different from the right one."""
    mine = get(rows[i]); key = lambda v: json.dumps(v, ensure_ascii=False).lower(); seen = {key(mine)}; out = []
    order = [j for j in range(len(rows)) if j != i]; r.shuffle(order)
    for j in order:
        v = get(rows[j])
        if key(v) not in seen: seen.add(key(v)); out.append(v)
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
SAY = [("सुनो दोस्त! जब {w}, तब बोलो: {e} मतलब, {h}", "When {v}, say: {e}"), ("पता है? जब {w}, तो इंग्लिश में ऐसे कहते हैं: {e} यानी, {h}", "Do you know? When {v}, we say: {e}"),
       ("मान लो, {w}। तब तुम कहोगे: {e} इसका मतलब है, {h}", "Imagine {v}. Then you say: {e}"), ("आज एक काम की बात! जब {w}, तब कहो: {e} मतलब, {h}", "Here is a useful one. When {v}, say: {e}")]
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
            e, h, w, v, blank, bad, th, te = x; r = dice("speak", t["n"], i); a = SAY[(i + int(t["n"])) % 4]
            word, _, no = blank.partition(":"); word = word.strip(); no = [y.strip() for y in no.split(",")]; bad = [y.strip() for y in bad.split(";")]
            if not re.search(rf"(?<!\w){re.escape(word)}(?!\w)", e): fault(at, f"'{word}' does not stand in the sentence"); continue
            if len(no) != 3 or len(bad) != 3: fault(at, "three wrong answers are needed"); continue
            far = []; order = [y for n, y in pool if abs(int(n) - int(t["n"])) >= 4] or [y for n, y in pool if n != t["n"]]; r.shuffle(order)
            for y in order:
                if y not in far and y != e and len(far) < 3: far.append(y)
            g = gloss(e); parts = "। ".join(f"{k} यानी {m}" for k, m in g)
            more = [f"चलो आराम से समझते हैं। {e} का मतलब है, {h} " + (f"इसमें {parts}। " if g else "") + th + f" अब सोचो, {w}। तुम मुस्कुराकर बोलते हो: {e}",
                    f"Let us take it slowly. {e} " + (" ".join(f"\"{k}\" means {m}." for k, m in g) + " " if g else "") + te + f" Now imagine {v}. You smile and say: {e}"]
            pts.append({"line": [a[0].format(w=w, e=e, h=h), a[1].format(v=v, e=e)], "more": more, "q": [
                q(f"इसे इंग्लिश में कैसे कहोगे? \"{h}\"", f"How do you say this in English? \"{h}\"", e, others(rows, i, lambda y: y[0], r)),
                q(f"\"{e}\" का मतलब क्या है?", f"What does \"{e}\" mean?", h, others(rows, i, lambda y: y[1], r)),
                q(f"सोचो, {w}। तुम क्या कहोगे?", f"Imagine {v}. What do you say?", e, far),
                q("खाली जगह में क्या आएगा? " + re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", "____", e, count=1) + f" ({h})", "Fill the gap: " + re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", "____", e, count=1) + f" ({h})", word, no),
                q(f"कौन सा वाक्य बिल्कुल सही है?", "Which sentence is right?", e, bad)]})
        yield t, pts

# ------------------------------------------------------------------ Hindi to English
# > rule Hindi | rule English        ? key word: wrong, wrong, wrong        ~ change>to ; change>to ; change>to (typical mistakes)
# Hindi | English | another Hindi sentence with the same pattern | its English
def hindi(all):
    for t in all:
        rows = t["rows"]; pts = []; o = t["opt"]; at = f"hindi {t['n']}"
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
            pts.append({"line": [f"हिंदी में हम कहते हैं: {h} इंग्लिश में यही बात ऐसे बोलते हैं: {e}", f"In Hindi we say: {h} In English it is: {e}"],
                "more": [f"चलो इसे मिलकर बनाते हैं। {rule[0]} जैसे: {h} यह बनता है: {e} इसी तरह {h2} यह बनता है: {e2}", f"Let us build it together. {rule[1]} For example: {h} It becomes: {e} In the same way, {h2} becomes: {e2}"], "q": [
                q(f"शब्दों को सही जगह रखो: {h}", f"Put the words in the right order: {h}", e, [], tiles=tiles(e, extra, r)),
                q(f"\"{h}\" इंग्लिश में कौन सा सही है?", f"Which one is right for \"{h}\"?", e, wrong),
                q(f"\"{e}\" का मतलब क्या है?", f"What does \"{e}\" mean?", h, others(rows, i, lambda y: y[0], r)),
                q("कौन सा शब्द आएगा? " + re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", "____", e, count=1) + f" ({h})", "Fill the gap: " + re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", "____", e, count=1) + f" ({h})", k, miss),
                q(f"अब खुद बनाओ: {h2}", f"Now build this one yourself: {h2}", e2, [], tiles=tiles(e2, extra, dice("h2", t["n"], i)))]})
        yield t, pts
def all_in(o, signs): return all(s in o for s in signs)

# ------------------------------------------------------------------ Word Meaning
# word | meaning | example English | example Hindi | riddle Hindi | riddle English | tip Hindi | tip English
def word(all):
    for t in all:
        rows = t["rows"]; pts = []
        for i, x in enumerate(rows):
            at = f"word {t['n']}.{i+1} {x[0]}"
            if len(x) != 8: fault(at, f"{len(x)} parts instead of 8"); continue
            e, h, s, sh, rh, re_, th, te = x; r = dice("word", t["n"], i); m = re.search(rf"(?<!\w){re.escape(e)}(?!\w)", s, re.I)
            if not m: fault(at, "the word does not stand in its example"); continue
            gap = s[:m.start()] + "____" + s[m.end():]
            pts.append({"line": [f"आज का शब्द है: {e} मतलब, {h}। जैसे: {s} यानी, {sh}", f"The word is \"{e}\". It means {h}. For example: {s}"],
                "more": [f"{e} को ऐसे याद रखो। {th} {rh} तो जवाब है, {e}, यानी {h}। एक बार बोलकर देखो: {s}", f"Remember \"{e}\" like this. {te} {re_} That is \"{e}\", {h}. Say it once: {s}"], "q": [
                q(f"\"{e}\" का मतलब क्या है?", f"What does \"{e}\" mean?", h, others(rows, i, lambda y: y[1], r)),
                q(f"\"{h}\" को इंग्लिश में क्या कहते हैं?", f"What is \"{h}\" in English?", e, others(rows, i, lambda y: y[0], r)),
                q(f"पहेली: {rh} इसके लिए सही शब्द कौन सा है?", f"Riddle: {re_} Which word is it?", e, others(rows, i, lambda y: y[0], r)),
                q(f"खाली जगह में क्या आएगा? {gap} ({sh})", f"Fill the gap: {gap} ({sh})", e.lower() if m.group().islower() else e, others(rows, i, lambda y: y[0], r)),
                q(f"\"{s}\" इसका सही मतलब चुनो।", f"What does this sentence mean? \"{s}\"", sh, others(rows, i, lambda y: y[3], r))]})
        yield t, pts

# ------------------------------------------------------------------ General Knowledge
# > line Hindi | line English       {k} the thing, {o} the thing before के, को, में (कुत्ते), {a} its answer
# ? question thing to answer Hindi | English
# ? question answer to thing Hindi | English
# ? question after the fact, answered by the answer, Hindi | English
# thing Hindi | thing English | answer Hindi | answer English | one more fact Hindi | one more fact English (it must fit only this thing and must not name it) | why or how to remember it Hindi | English
HEAR = [("पता है? ", "Do you know? "), ("सुनो, मज़ेदार बात! ", "Listen, this is fun! "), ("आज यह याद रखो। ", "Remember this one today. "), ("", "")]
def gk(all):
    for t in all:
        rows = t["rows"]; pts = []; o = t["opt"]; at = f"gk {t['n']}"
        if ">" not in o or len(o.get("?", [])) != 3: fault(at, "the line or the three questions are missing"); continue
        lh, le = o[">"][0]; (ah, ae), (bh, be), (ch, ce) = o["?"]
        for i, x in enumerate(rows):
            at = f"gk {t['n']}.{i+1} {x[1] if len(x) > 1 else x}"
            if len(x) != 8: fault(at, f"{len(x)} parts instead of 8"); continue
            kh, ke, vh, ve, fh, fe, wh, we = x; r = dice("gk", t["n"], i); f = lambda s, y: cap(s.format(k=y[0].split("/")[0], o=y[0].split("/")[-1], a=y[2])); g = lambda s, y: an(cap(s.format(k=y[1], a=y[3]))); hear = HEAR[(i + int(t["n"])) % 4]
            if ke.lower() in fe.lower().split() or kh.split("/")[0] in fh.split(): fault(at, "the fact names the thing")
            if "{o}" in lh + ah + bh and kh.endswith("ा") and "/" not in kh: fault(at, f"{kh}: write it as direct/oblique, like कुत्ता/कुत्ते")
            K = lambda y: [y[0].split("/")[0], y[1]]
            false = []; order = [j for j in range(len(rows)) if j != i]; r.shuffle(order)
            for j in order: # a wrong sentence: another thing with an answer that is not its own
                z = next((y for y in (rows[(j + s) % len(rows)] for s in range(1, len(rows))) if len(y) == 8 and y[3] != rows[j][3] and not clash(rows, rows[j], y)), None) if len(rows[j]) == 8 else None
                if z: false.append([f(lh, [rows[j][0], rows[j][1], z[2], z[3]]), an(cap(le.format(k=rows[j][1], a=z[3])))])
                if len(false) == 3: break
            pts.append({"line": [f"{hear[0]}{f(lh, x)} {fh}", f"{hear[1]}{g(le, x)} {fe}"], "more": [f"चलो इसे आराम से समझते हैं। {f(lh, x)} {wh} और यह भी याद रखो: {fh} अब इसे घर में किसी को बताओ, फिर कभी नहीं भूलोगे।", f"Let us take it slowly. {g(le, x)} {we} And remember this too: {fe} Now tell it to someone at home and you will never forget it."], "q": [
                q(f(ah, x), g(ae, x), [vh, ve], others(rows, i, lambda y: [y[2], y[3]], r)),
                q(f(bh, x), g(be, x), K(x), others([y for y in rows if y is x or y[3] != ve], [y for y in rows if y is x or y[3] != ve].index(x), K, r)),
                q(f"पहचानो: {fh}", f"Guess: {fe}", K(x), others(rows, i, K, r)),
                q("इनमें से कौन सी बात सही है?", "Which one is true?", [f(lh, x), g(le, x)], false),
                q(f"{fh} {ch}", f"{fe} {ce}", [vh, ve], others(rows, i, lambda y: [y[2], y[3]], r))]})
        yield t, pts
def clash(rows, a, b): return any(len(y) == 8 and y[1] == a[1] and y[3] == b[3] for y in rows)

# ------------------------------------------------------------------ checks that every question has to pass
sys.path.insert(0, os.path.join(ROOT, "tools"))
from clean import WORDS, HINDI
def check(id, pts):
    if len(pts) != POINTS: fault(id, f"{len(pts)} points instead of {POINTS}")
    lines = set()
    for i, p in enumerate(pts):
        at = f"{id}.{i+1}"
        if len(p["q"]) != KINDS: fault(at, "not five questions")
        if p["line"][0] in lines: fault(at, "the same point twice")
        lines.add(p["line"][0]); asks = {json.dumps([x["ask"], x["yes"]], ensure_ascii=False) for x in p["q"]}
        if len(asks) != KINDS: fault(at, "the same question twice")
        for n, x in enumerate(p["q"]):
            opts = [x["yes"]] + x["no"]; show = [json.dumps(y, ensure_ascii=False).lower() for y in opts]
            if "tiles" in x:
                need = sorted(bare(x["yes"])); have = sorted(bare(" ".join(x["tiles"])))
                if any(have.count(y) < need.count(y) for y in need): fault(at, f"question {n+1}: a card is missing")
                if len(x["tiles"]) < 3: fault(at, f"question {n+1}: too few cards")
                continue
            if len(opts) != 4: fault(at, f"question {n+1}: {len(opts)} options")
            if len(set(show)) != len(show): fault(at, f"question {n+1}: two options are the same")
            for lang in (0, 1): # the answer must not stand in its own question
                y = x["yes"][lang] if isinstance(x["yes"], list) else x["yes"]; a = x["ask"][lang]
                if len(y) > 3 and re.search(rf"(?<![\w\u0900-\u097f]){re.escape(y.lower().rstrip('.?!।'))}(?![\w\u0900-\u097f])", a.lower()): fault(at, f"question {n+1}: '{y}' stands in '{a}'")
        text = json.dumps(p, ensure_ascii=False); m = WORDS.search(text) or HINDI.search(text)
        if m: fault(at, f"word that is not for children: {m.group()}")
        if "—" in text or "–" in text or "  " in text: fault(at, "dash or double space")

def write(path, o):
    text = json.dumps(o, ensure_ascii=False, separators=(",", ":")); os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and open(path, encoding="utf8").read() == text: return text
    open(path, "w", encoding="utf8", newline="\n").write(text); return text

def main():
    tree = {}; todo = []; count = {}
    for name, make in (("speak", speak), ("hindi", hindi), ("word", word), ("gk", gk)):
        all = topics(name); tree[name] = []; ids = set()
        for want, (t, pts) in enumerate(make(all), 1):
            id = f"{name}-{int(t['n']):03d}"
            if int(t["n"]) != want: fault(t["at"], f"{id} should be number {want}")
            if id in ids: fault(id, "twice")
            ids.add(id); check(id, pts); rev = zlib.crc32(json.dumps(pts, ensure_ascii=False).encode()) % 1000000
            tree[name].append([id, t["title"][0], t["title"][1], rev]); todo += [(f"{name}/{int(t['n']):03d}/{i+1:02d}.json", p) for i, p in enumerate(pts)]
        count[name] = (len(tree[name]), sum(1 for p, _ in todo if p.startswith(name + "/")), sum(len(x["q"]) for p, x in todo if p.startswith(name + "/")))
        if len({x[2] for x in tree[name]}) != len(tree[name]): fault(name, "two topics with the same title")
    if unknown: print("not in the glossary:", ", ".join(f"{k}" for k, v in sorted(unknown.items(), key=lambda y: -y[1])[:120]))
    if faults:
        print(f"{len(faults)} faults"); print("\n".join(faults[:60])); sys.exit(1)
    data = os.path.join(ROOT, "data"); old = os.path.join(data, "tree.json"); v = 1
    if os.path.exists(old): b = json.load(open(old, encoding="utf8")); v = b["v"] if b["subjects"] == tree else b["v"] + 1
    for p, x in todo: write(os.path.join(data, p), x)
    keep = {os.path.normpath(os.path.join(data, p)) for p, _ in todo}
    for f in glob.glob(os.path.join(data, "*", "*", "*.json")):
        if os.path.normpath(f) not in keep: os.remove(f)
    write(old, {"v": v, "subjects": tree}); print(f"version {v}"); [print(f"{k:6} {a:4} topics {b:5} points {c:6} questions") for k, (a, b, c) in count.items()]
main()
