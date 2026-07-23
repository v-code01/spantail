"""The span-restore logic as datatrove runs it, and as it was meant to run.

Both functions transcribe remove_dup_sentences for the line-split path (split_sentences is
False, so sentences are the text lines and word_tokenize is whitespace splitting). They
differ only in the accumulation branch: datatrove appends to removed_span only when it is
empty, so the run's tail is never collected; the correct version accumulates the whole run.
"""
from __future__ import annotations


def word_tokenize(text: str) -> list:
    """The whitespace tokenizer used on the line-split path."""
    return text.split()


def dedup_datatrove(lines, dup_starts, n_sentences, min_words_to_remove_span):
    """The current-main logic: removed_span appends only while empty (guard `elif not`)."""
    kept = []
    drop_until = 0
    dup_idx = 0
    removed_span = []
    for idx, line_text in enumerate(lines):
        if dup_idx < len(dup_starts):
            if dup_starts[dup_idx] < idx:
                raise ValueError("duplicate index out of order")
            if dup_starts[dup_idx] == idx:
                drop_until = idx + n_sentences
                dup_idx += 1
        if idx >= drop_until:
            if removed_span:
                if (min_words_to_remove_span > 0
                        and len(word_tokenize("\n".join(removed_span))) < min_words_to_remove_span):
                    kept.extend(removed_span)
                removed_span.clear()
            kept.append(line_text)
        elif not removed_span:                 # appends only the first sentence of the run
            removed_span.append(line_text)
    if removed_span:
        if (min_words_to_remove_span > 0
                and len(word_tokenize("\n".join(removed_span))) < min_words_to_remove_span):
            kept.extend(removed_span)
    return kept


def dedup_correct(lines, dup_starts, n_sentences, min_words_to_remove_span):
    """The intended logic: removed_span accumulates every sentence of the removed run."""
    kept = []
    drop_until = 0
    dup_idx = 0
    removed_span = []
    for idx, line_text in enumerate(lines):
        if dup_idx < len(dup_starts):
            if dup_starts[dup_idx] < idx:
                raise ValueError("duplicate index out of order")
            if dup_starts[dup_idx] == idx:
                drop_until = idx + n_sentences
                dup_idx += 1
        if idx >= drop_until:
            if removed_span:
                if (min_words_to_remove_span > 0
                        and len(word_tokenize("\n".join(removed_span))) < min_words_to_remove_span):
                    kept.extend(removed_span)
                removed_span.clear()
            kept.append(line_text)
        else:                                  # accumulate the whole run
            removed_span.append(line_text)
    if removed_span:
        if (min_words_to_remove_span > 0
                and len(word_tokenize("\n".join(removed_span))) < min_words_to_remove_span):
            kept.extend(removed_span)
    return kept


if __name__ == "__main__":
    lines = ["Keep zero.", "Dup one.", "Dup two two two.", "Dup three.", "Keep four.", "Keep five."]
    dup_starts = [1]
    print("feature off:", dedup_datatrove(lines, dup_starts, 3, 0))
    print("datatrove  :", dedup_datatrove(lines, dup_starts, 3, 100))
    print("correct    :", dedup_correct(lines, dup_starts, 3, 100))
