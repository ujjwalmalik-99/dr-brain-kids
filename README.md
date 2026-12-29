# Dr Brain Kids

All lessons and questions of the Dr Brain School app for class 1 to 6. Every class can have a set of its own, made for what a child of that class can take in:

    set of a class  ->  subject  ->  topic  ->  16 main points  ->  a lesson, a longer explanation and 5 or more questions

See it all, and hear it with the pauses, on the page: https://ujjwalmalik-99.github.io/dr-brain-kids/

| File | What is in it |
|---|---|
| `rules.json` | which class uses which set, how much a complete set holds, how long a text may be for each class, how long the voice waits |
| `source/class-N/` | the texts of a set, one line for every main point. Only these files and `rules.json` are written by hand |
| `source/class-N/set.json` | `sample`: 2 or 3 main points for each topic are enough. `growing`: 16 points, but topics are still missing. `complete`: everything in `rules.json` is reached, the check insists on it |
| `tools/build.py` | makes the questions from the texts and checks every one of them |
| `sets/index.json` | the app loads this first: which set belongs to which class |
| `sets/class-N/tree.json` | the list of all topics of a set |
| `sets/class-N/<subject>/<topic>/<point>.json` | one main point. The app loads it only when a child has opened that level |
| `data/` | the first form of the set of class 6, only for the app 0.4. It is not changed any more |

## How a text is written

A lesson, an explanation and a question are a list of parts with pauses between them. The same list makes the page and the voice:

    [{"do": ["खाली जगह भरो", "Fill the gap"]}, 700, {"big": "Good ____, teacher."}, 600, {"mean": "नमस्ते टीचर।"}]

| Part | Where it stands |
|---|---|
| `do` | the heading, on top: what has to be done |
| `big` | the real thing, large. A question has exactly one |
| `mean` | what it means, right below it |
| `text` | an ordinary line |
| `say` | is only spoken, never shown |
| a number | how many thousandths of a second the voice is silent |

A text is one string, or two: Hindi and English. The check stops a text that mixes a whole sentence of both languages in one part, a pause that is missing, a heading that is too long and an answer that stands in its own question.

## A new set for a class

1. Make `source/class-N/` with `set.json` and the four folders `speak`, `hindi`, `word`, `gk` (the format stands in `tools/build.py`).
2. In `rules.json` let the class use it: `"3": {"set": 3, ...}`. Several classes may use the same set.
3. Run `python tools/build.py`. Nothing is written when a check fails.
4. Commit and push. Every app has it, no update is needed.

Never change the number of a topic and never change the order of its lines once a set is `growing`: the app remembers by number what a child has learned.

There is no name, school or other data of a person in this repository.

The letters on the page are Anek Devanagari by Ek Type, SIL Open Font License 1.1.
