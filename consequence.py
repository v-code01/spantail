"""The consequences: a short duplicate span loses its tail, and the word gate undercounts.

When min_words_to_remove_span is positive, a duplicate run of n_sentences sentences that the
config asked to keep comes back with only its first sentence; the other n_sentences - 1 are
silently dropped. Separately, the word-count that decides whether to keep the run is computed
on that single first sentence, so it undercounts the run and the gate fires on the wrong
length.
"""
from __future__ import annotations

from dedup import dedup_datatrove, dedup_correct, word_tokenize


def tail_lost(n_sentences: int) -> dict:
    """Build one duplicate run of n_sentences sentences that the feature asks to keep."""
    dup = [f"dup sentence number {i}" for i in range(n_sentences)]
    lines = ["keep before"] + dup + ["keep after"]
    dup_starts = [1]
    got = dedup_datatrove(lines, dup_starts, n_sentences, min_words_to_remove_span=1000)
    want = dedup_correct(lines, dup_starts, n_sentences, min_words_to_remove_span=1000)
    lost = [s for s in want if s not in got]
    return {"n_sentences": n_sentences, "kept_by_datatrove": len(got),
            "kept_by_correct": len(want), "sentences_lost": len(lost)}


def word_gate_undercount(n_sentences: int) -> dict:
    """The gate counts the words of the first sentence, not the whole run."""
    dup = [f"word word word sentence {i}" for i in range(n_sentences)]   # 5 words each
    run = dup
    counted_by_datatrove = len(word_tokenize(run[0]))          # only first sentence survives in removed_span
    true_words = len(word_tokenize("\n".join(run)))
    return {"n_sentences": n_sentences,
            "words_the_gate_sees": counted_by_datatrove,
            "true_span_words": true_words}


if __name__ == "__main__":
    print("short duplicate spans the config asked to keep lose their tail:")
    for n in (2, 3, 5, 8):
        r = tail_lost(n)
        print(f"  run of {r['n_sentences']} sentences: datatrove keeps {r['kept_by_datatrove']}, "
              f"correct keeps {r['kept_by_correct']}, silently lost {r['sentences_lost']}")
    print("\nthe keep-or-remove word gate undercounts the run:")
    for n in (2, 3, 5):
        r = word_gate_undercount(n)
        print(f"  run of {r['n_sentences']} sentences: gate sees {r['words_the_gate_sees']} words, "
              f"true span has {r['true_span_words']}")
