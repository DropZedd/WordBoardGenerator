import json
import random
import urllib.request
from collections import defaultdict
from itertools import product
from pathlib import Path

COMMON_FILE = Path("common_words.txt")
ALL_FILE = Path("all_words.txt")
OUTPUT_FILE = Path("boards.json")
BOARD_LIMIT = 1500
MAX_WORDS_PER_BOARD = 24

HOST = "https://" + ".".join(["raw", "githubusercontent", "com"])
COMMON_URL = f"{HOST}/first20hours/google-10000-english/master/20k.txt"
ALL_URL = f"{HOST}/dwyl/english-words/master/words_alpha.txt"


def ensure_wordlists():
    if not COMMON_FILE.exists():
        print("Downloading common_words.txt...")
        urllib.request.urlretrieve(COMMON_URL, COMMON_FILE)
    if not ALL_FILE.exists():
        print("Downloading all_words.txt...")
        urllib.request.urlretrieve(ALL_URL, ALL_FILE)


def load_words(path, min_length=1, max_length=None):
    words = set()
    with path.open(encoding="utf-8") as file:
        for line in file:
            word = line.strip().upper()
            if word.isalpha() and len(word) >= min_length and (
                max_length is None or len(word) <= max_length
            ):
                words.add(word)
    return words


def signature(word):
    return "".join(sorted(word))


def main():
    ensure_wordlists()

    common_set = load_words(COMMON_FILE)
    full_dict = load_words(ALL_FILE, min_length=4, max_length=9)
    valid_words = full_dict

    words_by_signature = defaultdict(list)
    for word in valid_words:
        words_by_signature[signature(word)].append(word)

    root_candidates = sorted(
        word for word in common_set
        if 6 <= len(word) <= 8 and word in valid_words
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

        common_matches = sorted(
            (word for word in matches if word in common_set),
            key=lambda word: (len(word), word),
        )
        obscure_matches = sorted(
            (word for word in matches if word not in common_set),
            key=lambda word: (len(word), word),
        )

        selected = common_matches[:MAX_WORDS_PER_BOARD]
        if len(selected) < 12:
            selected += obscure_matches[: max(0, 18 - len(selected))]

        if root not in selected:
            if selected:
                selected[-1] = root
            else:
                selected = [root]

        selected = sorted(set(selected), key=lambda word: (len(word), word))
        selected_set = set(selected)

        bonus = sorted(
            (word for word in matches if word not in selected_set),
            key=lambda word: (len(word), word),
        )

        if len(selected) >= 8:
            boards.append({
                "root": root,
                "words": selected,
                "bonus": bonus,
            })

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        json.dump(boards, output, ensure_ascii=False, separators=(",", ":"))

    print(f"Generated {len(boards)} boards from {len(root_candidates)} root candidates.")
    print(f"Saved output to {OUTPUT_FILE} ({OUTPUT_FILE.stat().st_size:,} bytes).")


if __name__ == "__main__":
    main()
