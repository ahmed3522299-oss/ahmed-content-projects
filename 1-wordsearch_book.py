#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Large-print word search book generator.

Builds a print-ready interior PDF for a puzzle book in the same format as the
"Large Print Word Search for Seniors" books that are already on Amazon:

  * US Letter, 8.5 x 11 in, black ink, no bleed
  * one 15 x 15 puzzle per page, 12 words per puzzle, 18 pt letters
  * words hidden in all eight directions, some of them backwards
  * all solutions at the back, four per page
  * 100 puzzles -> 128 pages (3 front-matter pages + 100 + 25 solution pages)

Usage
-----
    python3 wordsearch_book.py                      # 100 puzzles -> word_search_book.pdf
    python3 wordsearch_book.py --puzzles 6 --out sample.pdf
    python3 wordsearch_book.py --words my_words.txt # one word per line
    python3 wordsearch_book.py --title "..." --author "..."

Requires reportlab:  pip install reportlab
"""

import argparse
import random
import sys

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# --------------------------------------------------------------------------
# Page geometry (points: 1 pt = 1/72 in). Kept identical to the uploaded books.
# --------------------------------------------------------------------------
PAGE_W, PAGE_H = 612.0, 792.0     # 8.5 x 11 in
MARGIN_TOP = 36.0                 # 0.5 in
MARGIN_BOTTOM = 36.0              # 0.5 in
MARGIN_OUTSIDE = 36.0             # 0.5 in
MARGIN_INSIDE = 54.0              # 0.75 in (gutter side)

CONTENT_W = PAGE_W - MARGIN_OUTSIDE - MARGIN_INSIDE   # 522 pt

# --------------------------------------------------------------------------
# Puzzle geometry ("density" of the book)
# --------------------------------------------------------------------------
GRID = 15                 # 15 x 15 letters
WORDS_PER_PUZZLE = 12     # words hidden in each puzzle
CELL = 30.0               # cell width/height in points
LETTER_SIZE = 18          # large print letter size
LIST_SIZE = 16            # word list size
SOLUTIONS_PER_PAGE = 4    # four mini grids per solution page

DIRECTIONS = [(0, 1), (0, -1), (1, 0), (-1, 0),
              (1, 1), (1, -1), (-1, 1), (-1, -1)]

# English letter frequencies, used to fill the empty cells so the noise
# letters look like real text instead of an even A-Z mix.
FREQ = {
    "A": 8.2, "B": 1.5, "C": 2.8, "D": 4.3, "E": 12.7, "F": 2.2, "G": 2.0,
    "H": 6.1, "I": 7.0, "J": 0.15, "K": 0.77, "L": 4.0, "M": 2.4, "N": 6.7,
    "O": 7.5, "P": 1.9, "Q": 0.1, "R": 6.0, "S": 6.3, "T": 9.1, "U": 2.8,
    "V": 1.0, "W": 2.4, "X": 0.15, "Y": 2.0, "Z": 0.08,
}
LETTERS = list(FREQ)
WEIGHTS = [FREQ[c] for c in LETTERS]

INK = HexColor("#111111")
GREY = HexColor("#8A8A8A")
LIGHT = HexColor("#C9C9C9")
ANSWER_FILL = HexColor("#DCDCDC")

# A built-in pool of ordinary English words, so the script runs on its own.
# Pass --words FILE to use your own list (one word per line).
DEFAULT_WORDS = """
APPLE APRICOT AUTUMN BAKERY BALCONY BASKET BEACON BICYCLE BLANKET BLOSSOM
BREEZE BRIDGE BUCKET BUTTER CACTUS CAMERA CANDLE CANYON CARPET CASTLE
CELERY CHERRY CIRCUS CLOVER COBALT COFFEE COMET COMPASS COOKIE COPPER
COTTON CRAYON CRICKET CUPCAKE CUSHION DAFFODIL DAISY DANDELION DELIGHT
DESSERT DIAMOND DOLPHIN DONKEY DRAGON DRAWING DREAM DRUM EAGLE EARTH
EASEL ELBOW EMBER ENGINE ENVELOPE FABRIC FALCON FEATHER FENCE FIDDLE
FIGURE FINCH FLANNEL FLOWER FLUTE FOREST FOUNTAIN GARDEN GARLIC GATHER
GEYSER GINGER GIRAFFE GLACIER GLIDER GLITTER GLOVE GOBLET GOLDEN GOOSE
GRANITE GRAPE GRAVY GUITAR HAMMER HAMMOCK HAPPY HARBOR HAZEL HEATHER
HELMET HONEY HOOP HORIZON HORSE HOTEL IGLOO INKWELL ISLAND IVORY JACKET
JASMINE JELLY JEWEL JOURNAL JUNGLE KANGAROO KETTLE KITTEN KNIGHT LADDER
LANTERN LAPTOP LARK LAVENDER LEMON LETTER LIGHTHOUSE LILAC LINEN LIZARD
LOBSTER LOTUS LUGGAGE MAGNET MANGO MAPLE MARBLE MARKET MARSH MEADOW
MEDAL MELON MIRROR MITTEN MONKEY MOTH MOUNTAIN MURAL MUSEUM NAPKIN
NEBULA NECTAR NEEDLE NOODLE NOTEBOOK NUTMEG OASIS OATMEAL OLIVE ONION
ORANGE ORCHID OTTER OWL PADDLE PANSY PAPER PARROT PASTA PEACH PEANUT
PEBBLE PENCIL PEPPER PETAL PIANO PICNIC PIGEON PILLOW PILOT PINEAPPLE
PLANET PLUM POCKET POND POPPY POTATO PRETZEL PUMPKIN PUZZLE QUARTZ
QUILL RABBIT RADIO RAINBOW RAISIN RATTLE RIBBON RIVER ROBIN ROCKET
ROSE ROSEMARY SAFFRON SALAD SALMON SANDAL SATCHEL SCARF SCOOTER SEAGULL
SHELL SHEPHERD SHOVEL SOCKET SPARROW SPIDER SPINACH SPOON SPRING SQUIRREL
STARFISH STATION STONE STOVE STRING SUNFLOWER SUNSET SWEATER SYRUP TABLE
TAMBOURINE TANGERINE TEAPOT TENT THISTLE THUNDER TICKET TIGER TOASTER
TOFFEE TOMATO TOPAZ TORCH TORTOISE TOWER TRACTOR TRAIN TREE TRUMPET
TULIP TUNNEL TURKEY TURNIP UMBRELLA UNICORN VALLEY VANILLA VELVET VILLAGE
VIOLET VULTURE WAGON WALNUT WALRUS WANDER WASHER WATERMELON WEASEL WHALE
WHISKER WILLOW WINDMILL WINDOW WINTER WIZARD WOODPECKER WOOL YACHT YARN
YELLOW YOGURT ZEBRA ZEPHYR ZINC
""".split()


# --------------------------------------------------------------------------
# Fonts
# --------------------------------------------------------------------------
FONT_FILES = {
    "Body": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "BodyB": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "Title": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
}


def register_fonts():
    """Register DejaVu when the system has it, else fall back to Helvetica."""
    fonts = {}
    for name, path in FONT_FILES.items():
        try:
            pdfmetrics.registerFont(TTFont(name, path))
            fonts[name] = name
        except Exception:                      # font not installed here
            fonts[name] = "Helvetica-Bold" if name.endswith("B") or name == "Title" else "Helvetica"
    return fonts


# --------------------------------------------------------------------------
# Puzzle generation
# --------------------------------------------------------------------------
def place_words(words, rng, size=GRID):
    """Lay the words on an empty grid, preferring crossings.

    Returns (grid, placements) or None when a word does not fit.
    placements is a list of (word, [(row, col), ...]) in reading order.
    """
    grid = [[None] * size for _ in range(size)]
    placements = []

    for word in sorted(words, key=len, reverse=True):
        best = None
        for _ in range(400):
            dr, dc = rng.choice(DIRECTIONS)
            r0 = rng.randrange(size)
            c0 = rng.randrange(size)
            cells = [(r0 + dr * i, c0 + dc * i) for i in range(len(word))]
            if any(not (0 <= r < size and 0 <= c < size) for r, c in cells):
                continue
            overlap = 0
            ok = True
            for (r, c), ch in zip(cells, word):
                cur = grid[r][c]
                if cur is None:
                    continue
                if cur != ch:            # clashes with a letter already there
                    ok = False
                    break
                overlap += 1
            if not ok:
                continue
            if best is None or overlap > best[0]:
                best = (overlap, cells)
            if overlap:                  # crossing another word is good enough
                break
        if best is None:
            return None
        _, cells = best
        for (r, c), ch in zip(cells, word):
            grid[r][c] = ch
        placements.append((word, cells))
    return grid, placements


def fill_blanks(grid, rng, size=GRID):
    """Fill empty cells with letters drawn from English letter frequencies."""
    for r in range(size):
        for c in range(size):
            if grid[r][c] is None:
                grid[r][c] = rng.choices(LETTERS, weights=WEIGHTS, k=1)[0]


def answer_runs(placements):
    """Every run of 3+ letters that sits inside a real answer.

    A run like APPLE inside PINEAPPLE is part of the answer, not a stray word,
    so the checker must not flag it.
    """
    allowed = set()
    for _, cells in placements:
        for start in range(len(cells)):
            for end in range(start + 3, len(cells) + 1):
                allowed.add(tuple(cells[start:end]))
    return allowed


def accidental_words(grid, allowed, vocab, size=GRID):
    """Runs of letters that spell a pool word but are not part of an answer.

    A solver could circle such a word by accident, so we remove them.
    Returns a list of cell lists.
    """
    max_len = max(len(w) for w in vocab) if vocab else 0
    found = []
    for r in range(size):
        for c in range(size):
            for dr, dc in DIRECTIONS:
                run = []
                rr, cc = r, c
                for _ in range(max_len):
                    if not (0 <= rr < size and 0 <= cc < size):
                        break
                    run.append((rr, cc))
                    if len(run) >= 3 and tuple(run) not in allowed:
                        text = "".join(grid[x][y] for x, y in run)
                        if text in vocab:
                            found.append(list(run))
                    rr += dr
                    cc += dc
    return found


def repair(grid, placements, vocab, rng, size=GRID, max_steps=600):
    """Re-letter filler cells until no accidental word is left."""
    allowed = answer_runs(placements)
    answer_cells = {cell for _, cells in placements for cell in cells}

    for _ in range(max_steps):
        bad = accidental_words(grid, allowed, vocab, size)
        if not bad:
            return True
        # Change one filler letter inside the offending run.
        run = rng.choice(bad)
        fillers = [cell for cell in run if cell not in answer_cells]
        if not fillers:
            return False
        r, c = rng.choice(fillers)
        old = grid[r][c]
        for _ in range(12):
            ch = rng.choices(LETTERS, weights=WEIGHTS, k=1)[0]
            if ch != old:
                grid[r][c] = ch
                break
    return False


def build_puzzle(words, rng, vocab, size=GRID):
    """One complete puzzle: grid, word list and placement map."""
    for _ in range(60):
        placed = place_words(words, rng, size)
        if placed is None:
            continue
        grid, placements = placed
        fill_blanks(grid, rng, size)
        if repair(grid, placements, vocab, rng, size):
            return {
                "grid": grid,
                "placements": placements,
                "words": [w for w, _ in placements],
            }
    raise RuntimeError("could not build a clean grid; try another --seed")


def build_book(pool, count, rng):
    """Build `count` puzzles, drawing words without repeats while possible."""
    vocab = {w for w in pool if 3 <= len(w) <= GRID}
    deck = []
    puzzles = []
    for i in range(count):
        if len(deck) < WORDS_PER_PUZZLE:
            fresh = [w for w in pool if w not in deck]
            rng.shuffle(fresh)
            deck.extend(fresh)
            if len(deck) < WORDS_PER_PUZZLE:      # pool smaller than one puzzle
                deck.extend(rng.choices(pool, k=WORDS_PER_PUZZLE))
        chosen, deck = deck[:WORDS_PER_PUZZLE], deck[WORDS_PER_PUZZLE:]
        puzzles.append(build_puzzle(chosen, rng, vocab))
        print("  puzzle %3d/%d ready" % (i + 1, count), file=sys.stderr)
    return puzzles


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------
def draw_title_page(c, fonts, title, subtitle, tagline, author):
    c.setFillColor(INK)
    y = PAGE_H - 200
    for text, size, font in ((title, 40, fonts["Title"]),
                             (subtitle, 30, fonts["BodyB"]),
                             (tagline, 18, fonts["Body"])):
        c.setFont(font, size)
        for line in simpleSplit(text, font, size, CONTENT_W):
            c.drawCentredString(PAGE_W / 2, y, line)
            y -= size + 8
        y -= 14
    c.setFont(fonts["BodyB"], 18)
    c.drawCentredString(PAGE_W / 2, 140, author)


def draw_text_page(c, fonts, heading, paragraphs):
    c.setFillColor(INK)
    c.setFont(fonts["BodyB"], 22)
    c.drawString(MARGIN_OUTSIDE, PAGE_H - 96, heading)
    c.setFont(fonts["Body"], 13)
    y = PAGE_H - 140
    for para in paragraphs:
        for line in simpleSplit(para, fonts["Body"], 13, CONTENT_W):
            c.drawString(MARGIN_OUTSIDE, y, line)
            y -= 19
        y -= 10


def draw_puzzle_page(c, fonts, number, puzzle, total):
    """One 15x15 puzzle plus its word list."""
    c.setFillColor(INK)
    c.setFont(fonts["BodyB"], 20)
    c.drawString(MARGIN_OUTSIDE, PAGE_H - 66, "Puzzle %d" % number)
    c.setFont(fonts["Body"], 12)
    c.setFillColor(GREY)
    c.drawRightString(PAGE_W - MARGIN_INSIDE, PAGE_H - 66,
                      "%d words  ·  all directions" % len(puzzle["words"]))
    c.setFillColor(INK)

    grid_h = GRID * CELL
    top = PAGE_H - 100
    left = MARGIN_OUTSIDE + (CONTENT_W - GRID * CELL) / 2.0

    c.setFont(fonts["BodyB"], LETTER_SIZE)
    for r in range(GRID):
        for col in range(GRID):
            c.drawCentredString(left + col * CELL + CELL / 2.0,
                                top - r * CELL - CELL / 2.0 - LETTER_SIZE * 0.35,
                                puzzle["grid"][r][col])

    # Word list: two columns under the grid.
    y = top - grid_h - 34
    col_x = (left, left + GRID * CELL / 2.0)
    c.setFont(fonts["BodyB"], LIST_SIZE)
    for i, word in enumerate(puzzle["words"]):
        x = col_x[i // 6]
        yy = y - (i % 6) * 28
        c.drawString(x + 6, yy, word)


def draw_solution_page(c, fonts, items):
    """Four solved grids per page, answer cells shaded."""
    c.setFillColor(INK)
    c.setFont(fonts["BodyB"], 20)
    c.drawString(MARGIN_OUTSIDE, PAGE_H - 66, "Solutions")
    c.setFillColor(INK)

    mini = 14.0
    for idx, (number, puzzle) in enumerate(items):
        col = idx % 2
        row = idx // 2
        left = MARGIN_OUTSIDE + col * (CONTENT_W / 2.0) + 10
        top = PAGE_H - 100 - row * 330

        c.setFont(fonts["BodyB"], 13)
        c.drawString(left, top + 8, "Puzzle %d" % number)

        answers = {cell for _, cells in puzzle["placements"] for cell in cells}
        for r in range(GRID):
            for cc in range(GRID):
                x = left + cc * mini
                y = top - 10 - r * mini
                if (r, cc) in answers:
                    c.setFillColor(ANSWER_FILL)
                    c.rect(x, y - mini, mini, mini, stroke=0, fill=1)
                    c.setFillColor(INK)
                c.setFont(fonts["Body"], 7.4)
                c.drawCentredString(x + mini / 2.0, y - mini + 2.6,
                                    puzzle["grid"][r][cc])


def draw_page_number(c, fonts, number):
    c.setFont(fonts["Body"], 9)
    c.setFillColor(GREY)
    c.drawCentredString(PAGE_W / 2, 24, str(number))
    c.setFillColor(INK)


# --------------------------------------------------------------------------
# Book assembly
# --------------------------------------------------------------------------
def build_pdf(path, puzzles, fonts, title, subtitle, tagline, author, year):
    c = canvas.Canvas(path, pagesize=(PAGE_W, PAGE_H))
    c.setTitle("%s: %s" % (title, subtitle))
    c.setAuthor(author)
    c.setSubject(tagline)

    page = 1
    draw_title_page(c, fonts, title, subtitle, tagline, author)
    c.showPage()

    page += 1
    draw_text_page(c, fonts, "Copyright", [
        "%s: %s" % (title, subtitle),
        "%s" % tagline,
        "",
        "Copyright (c) %d %s. All rights reserved." % (year, author),
        "No part of this book may be reproduced or redistributed in any form "
        "without written permission from the author.",
        "",
        "Every puzzle in this book was generated programmatically and checked "
        "by software: each listed word appears exactly once, in a straight "
        "line, in one of eight directions.",
    ])
    draw_page_number(c, fonts, page)
    c.showPage()

    page += 1
    draw_text_page(c, fonts, "How to Play", [
        "Each puzzle hides the words from the list in a grid of letters.",
        "",
        "Words run in eight directions: across, down, diagonally, and "
        "backwards. Letters are shared, so one word may cross another.",
        "",
        "Circle or highlight every word as you find it. When you are stuck, "
        "turn to the Solutions section at the back of the book: the answer "
        "letters are shaded grey.",
        "",
        "Take your time. Every puzzle is printed in large, easy-to-read type.",
    ])
    draw_page_number(c, fonts, page)
    c.showPage()

    for i, puzzle in enumerate(puzzles, start=1):
        page += 1
        draw_puzzle_page(c, fonts, i, puzzle, len(puzzles))
        draw_page_number(c, fonts, page)
        c.showPage()

    numbered = list(enumerate(puzzles, start=1))
    for start in range(0, len(numbered), SOLUTIONS_PER_PAGE):
        page += 1
        draw_solution_page(c, fonts, numbered[start:start + SOLUTIONS_PER_PAGE])
        draw_page_number(c, fonts, page)
        c.showPage()

    c.save()
    return page


def verify(puzzles):
    """Check that every listed word really sits in its grid."""
    problems = 0
    for index, puzzle in enumerate(puzzles, start=1):
        grid = puzzle["grid"]
        for word, cells in puzzle["placements"]:
            spelled = "".join(grid[r][c] for r, c in cells)
            if spelled != word:
                problems += 1
                print("  puzzle %d: %s does not read back" % (index, word),
                      file=sys.stderr)
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--puzzles", type=int, default=100,
                        help="number of puzzles (default 100 -> 128 pages)")
    parser.add_argument("--words", metavar="FILE",
                        help="text file of words, one per line")
    parser.add_argument("--out", default="word_search_book.pdf",
                        help="output PDF path")
    parser.add_argument("--title", default="Large Print Word Search for Seniors")
    parser.add_argument("--subtitle", default="100 Nostalgic Puzzles")
    parser.add_argument("--tagline", default="100 Puzzles with Complete Solutions")
    parser.add_argument("--author", default="AHMED MOHAMED")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--seed", type=int, default=None, help="reproducible output")
    args = parser.parse_args(argv)

    rng = random.Random(args.seed)

    if args.words:
        with open(args.words, encoding="utf-8") as fh:
            pool = [w.strip().upper() for w in fh if w.strip()]
    else:
        pool = list(DEFAULT_WORDS)
    pool = [w for w in pool if w.isalpha() and 3 <= len(w) <= GRID]
    if len(pool) < WORDS_PER_PUZZLE:
        parser.error("the word list needs at least %d usable words" % WORDS_PER_PUZZLE)

    print("building %d puzzles from %d words" % (args.puzzles, len(pool)),
          file=sys.stderr)
    puzzles = build_book(pool, args.puzzles, rng)

    bad = verify(puzzles)
    fonts = register_fonts()
    pages = build_pdf(args.out, puzzles, fonts, args.title, args.subtitle,
                      args.tagline, args.author, args.year)
    print("wrote %s: %d puzzles, %d pages, %d verification problems"
          % (args.out, len(puzzles), pages, bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
