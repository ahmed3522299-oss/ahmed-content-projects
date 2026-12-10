# Word Search Book Generator · مولّد كتب ألغاز الكلمات

A small Python script that builds a print-ready **large-print word search book** as a PDF:
US Letter 8.5 × 11 in, black ink, one 15 × 15 puzzle per page with 12 hidden words,
18 pt letters, and every solution at the back of the book.

سكربت بايثون بيبني **كتاب ألغاز كلمات كبير الطباعة** كملف PDF جاهز للطباعة أو للرفع على أمازون KDP:
مقاس ٨.٥ × ١١ بوصة، لغز واحد في كل صفحة (شبكة ١٥ × ١٥ وفيها ١٢ كلمة)، حروف ١٨ نقطة، والحلول كلها في آخر الكتاب.

![Puzzle page](https://github.com/ahmed3522299-oss/ahmed-content-projects/releases/download/v1.0.0/sample_puzzle_page.png)

## What it produces · بيطلّع إيه

One interior PDF with this page order:

| Pages | Content |
| --- | --- |
| 1 | Title page |
| 2 | Copyright page |
| 3 | How to play |
| 4 – 103 | 100 puzzle pages, one 15 × 15 grid and its word list each |
| 104 – 127 | 25 solution pages, four solved grids per page |

That is **128 pages**, the same format and density as the large-print puzzle books already
published on Amazon: same trim size, same 15 × 15 grid, same 12 words per puzzle, same
18 pt letters, same four-solutions-per-page back matter.

نفس مقاس وكثافة الكتب اللي اترفعت قبل كده: ١٢٨ صفحة، شبكة ١٥ × ١٥، ١٢ كلمة في اللغز،
حروف ١٨ نقطة، وأربع حلول في كل صفحة حلول.

## Requirements · المطلوب

* Python 3.8 or newer
* `reportlab` — `pip install reportlab`
* Optional: DejaVu fonts (`fonts-dejavu-core` on Debian/Ubuntu). Without them the script
  falls back to the built-in Helvetica, so it still runs anywhere.

## Usage · إزاي تشغّله

```bash
pip install reportlab

# 100 puzzles -> 128-page interior PDF
python3 wordsearch_book.py

# a short sample you can flip through in a minute
python3 wordsearch_book.py --puzzles 6 --out sample_book.pdf

# your own words, one per line, and a fixed layout for reproducible output
python3 wordsearch_book.py --words my_words.txt --seed 42 --out my_book.pdf
```

Options:

| Flag | Default | What it does |
| --- | --- | --- |
| `--puzzles` | `100` | How many puzzles to build |
| `--words FILE` | built-in pool | Text file with one word per line (upper case is applied for you) |
| `--out` | `word_search_book.pdf` | Output PDF path |
| `--title` | `Large Print Word Search for Seniors` | Title page text and PDF metadata |
| `--subtitle` | `100 Nostalgic Puzzles` | Second title line |
| `--tagline` | `100 Puzzles with Complete Solutions` | Third title line |
| `--author` | `AHMED MOHAMED` | Author name on the title and copyright pages |
| `--year` | `2026` | Copyright year |
| `--seed` | random | Fix it to get the exact same book every run |

## Sample · نموذج

All three files are attached to the [v1.0.0 release](https://github.com/ahmed3522299-oss/ahmed-content-projects/releases/tag/v1.0.0).

* [`sample_book.pdf`](https://github.com/ahmed3522299-oss/ahmed-content-projects/releases/download/v1.0.0/sample_book.pdf) — 6 puzzles, 11 pages, generated with `--puzzles 6 --seed 11`
* [`sample_puzzle_page.png`](https://github.com/ahmed3522299-oss/ahmed-content-projects/releases/download/v1.0.0/sample_puzzle_page.png) — page 4, a full puzzle page
* [`sample_solution_page.png`](https://github.com/ahmed3522299-oss/ahmed-content-projects/releases/download/v1.0.0/sample_solution_page.png) — page 10, four solved grids

![Solutions page](https://github.com/ahmed3522299-oss/ahmed-content-projects/releases/download/v1.0.0/sample_solution_page.png)

## How it works · بيشتغل إزاي

1. **Placement** — words are laid on the grid from longest to shortest, in all eight
   directions, preferring positions that cross a letter already on the grid.
2. **Filler** — the empty cells are filled with letters drawn from English letter
   frequencies, so the noise looks like text rather than an even A–Z mix.
3. **Clean-up** — the grid is scanned for runs of letters that spell some *other* word from
   the pool (a solver could circle those by accident). Those cells are re-lettered until
   the grid is clean; a grid that cannot be cleaned is thrown away and rebuilt.
4. **Verification** — every listed word is read back off the finished grid before the PDF
   is written, and the script exits non-zero if anything does not match.

## Notes · ملاحظات

* The built-in pool has 275 English words, so in a 100-puzzle book a word can come back in a
  later puzzle. Pass `--words` with a bigger list (about 1200 words) if you want no repeats.
* Interior is black and white with no bleed; add your own cover for KDP.
* Solution grids print small on purpose: four per page keeps the back matter short.
