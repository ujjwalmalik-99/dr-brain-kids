# Dr Brain Kids

All lessons and questions of the Dr Brain School app for class 1 to 6, as one tree:

    subject  ->  topic  ->  16 main points  ->  a lesson, a longer explanation and 5 questions

See it all on the page: https://ujjwalmalik-99.github.io/dr-brain-kids/

| Folder | What is in it |
|---|---|
| `source/` | the texts, one line for every main point. Only these files are written by hand |
| `tools/build.py` | makes the questions from the texts and checks every one of them |
| `data/tree.json` | the list of all topics. The app loads this first |
| `data/<subject>/<topic>/<point>.json` | one main point. The app loads it only when a child has opened that level |
| `index.html` | the page that shows the tree |

## Add a topic

1. Write it in `source/` (the format stands at the top of each part of `tools/build.py`).
2. Run `python tools/build.py`. Nothing is written when a check fails.
3. Commit and push. Every app has the new topic, no update is needed.

Never change the number of a topic and never change the order of its lines: the app remembers by number what a child has learned.

There is no name, school or other data of a person in this repository.

The letters on the page are Anek Devanagari by Ek Type, SIL Open Font License 1.1.
