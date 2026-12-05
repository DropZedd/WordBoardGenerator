import json
import random
import urllib.request
from collections import defaultdict
from itertools import product
from pathlib import Path

FREQ_FILE = Path("freq_words.txt")
COMMON20K_FILE = Path("common_words.txt")
ALL_FILE = Path("all_words.txt")
OUTPUT_FILE = Path("boards.json")
BOARD_LIMIT = 1500
MAX_WORDS_PER_BOARD = 24

HOST = "https://" + ".".join(["raw", "githubusercontent", "com"])
FREQ_URL = f"{HOST}/first20hours/google-10000-english/master/google-10000-english-usa-no-swears.txt"
COMMON20K_URL = f"{HOST}/first20hours/google-10000-english/master/20k.txt"
ALL_URL = f"{HOST}/dwyl/english-words/master/words_alpha.txt"


def ensure_wordlists():
    if not FREQ_FILE.exists():
        print("Downloading freq_words.txt...")
        urllib.request.urlretrieve(FREQ_URL, FREQ_FILE)
    if not COMMON20K_FILE.exists():
        print("Downloading common_words.txt...")
        urllib.request.urlretrieve(COMMON20K_URL, COMMON20K_FILE)
    if not ALL_FILE.exists():
        print("Downloading all_words.txt...")
        urllib.request.urlretrieve(ALL_URL, ALL_FILE)


def load_ranked_words(path, min_length=4, max_length=9):
    ranks = {}
    with path.open(encoding="utf-8") as file:
        for idx, line in enumerate(file):
            word = line.strip().upper()
            if word.isalpha() and min_length <= len(word) <= max_length and word not in ranks:
                ranks[word] = idx
    return ranks


def load_words(path, min_length=4, max_length=9):
    words = set()
    with path.open(encoding="utf-8") as file:
        for line in file:
            word = line.strip().upper()
            if word.isalpha() and min_length <= len(word) <= max_length:
                words.add(word)
    return words


def signature(word):
    return "".join(sorted(word))


def main():
    ensure_wordlists()

    # Top 10k everyday words keep exact popularity rank (0 .. 9999)
    freq_ranks = load_ranked_words(FREQ_FILE, min_length=4, max_length=9)
    # 20k list fills in everyday words ranked 10,000 .. 29,999
    common20k_ranks = load_ranked_words(COMMON20K_FILE, min_length=4, max_length=9)
    for word, idx in common20k_ranks.items():
        if word not in freq_ranks:
            freq_ranks[word] = 10000 + idx

    full_dict = load_words(ALL_FILE, min_length=4, max_length=9)

    words_by_signature = defaultdict(list)
    for word in full_dict:
        words_by_signature[signature(word)].append(word)

    # Only use clean, recognizable 6-8 letter everyday words as board roots
    root_candidates = sorted(
        word for word, rank in freq_ranks.items()
        if 6 <= len(word) <= 8 and rank < 12000 and word in full_dict
    )
    random.shuffle(root_candidates)

    boards = []
    for root in root_candidates[:BOARD_LIMIT]:
        letters = sorted(set(root))
        limits = [root.count(char) for char in letters]
        matches = set()

        for counts in product(*(range(limit + 1) for limit in limits)):
            word_length = sum(counts)
            if not 4 <= word_length <= len(root):
                continue
            candidate_signature = "".join(
                char * count for char, count in zip(letters, counts)
            )
            matches.update(words_by_signature.get(candidate_signature, ()))

        # Sort ALL matching words by real everyday frequency FIRST!
        # Known common words come first (by rank), obscure dictionary words come last.
        ranked_matches = sorted(
            matches,
            key=lambda w: (freq_ranks.get(w, 999999), len(w), w)
        )

        # Require at least 10 genuinely common words on every board
        common_count = sum(1 for w in ranked_matches if w in freq_ranks)
        if common_count < 10:
            continue

        # Take the top 24 most common/recognizable words for the board
        selected = ranked_matches[:MAX_WORDS_PER_BOARD]

        # Always guarantee the full root word is on the board
        if root not in selected:
            selected[-1] = root

        # Now sort the 24 chosen board words by length then alphabetically for display
        selected = sorted(set(selected), key=lambda w: (len(w), w))
        selected_set = set(selected)

        # Everything else valid in the dictionary becomes a true Secret Bonus Word
        bonus = sorted(
            (w for w in matches if w not in selected_set),
            key=lambda w: (len(w), w)
        )

        boards.append({
            "root": root,
            "words": selected,
            "bonus": bonus,
        })

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        json.dump(boards, output, ensure_ascii=False, separators=(",", ":"))

    print(f"Generated {len(boards)} frequency-ranked boards.")
    print(f"Saved output to {OUTPUT_FILE} ({OUTPUT_FILE.stat().st_size:,} bytes).")


if __name__ == "__main__":
    main()
