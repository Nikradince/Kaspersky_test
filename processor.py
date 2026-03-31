import re
from collections import defaultdict
from functools import lru_cache
from typing import BinaryIO

import pymorphy3

morph = pymorphy3.MorphAnalyzer()

_WORD_RE = re.compile(r"[а-яёa-z]+", re.IGNORECASE)


@lru_cache(maxsize=100_000)
def normalize(word: str) -> str:
    return morph.parse(word)[0].normal_form


def process_file(file_obj: BinaryIO) -> tuple[dict, dict]:
    global_count: dict[str, int] = defaultdict(int)
    line_counts: dict[str, list[int]] = defaultdict(list)

    for line_index, raw_line in enumerate(file_obj):
        line = raw_line.decode("utf-8", errors="replace").strip()
        words = [normalize(w.lower()) for w in _WORD_RE.findall(line)]

        local_counter: dict[str, int] = defaultdict(int)
        for word in words:
            if word not in global_count:
                line_counts[word].extend([0] * line_index)
            global_count[word] += 1
            local_counter[word] += 1

        for word in global_count:
            line_counts[word].append(local_counter.get(word, 0))

    return dict(global_count), dict(line_counts)