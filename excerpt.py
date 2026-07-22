"""The datatrove sentence-dedup span-restore logic, quoted from the source.

datatrove (HuggingFace), Apache-2.0. File src/datatrove/pipeline/dedup/sentence_dedup.py,
class SentenceDedupFilter, method remove_dup_sentences, current main.

The relevant configuration field (SentDedupConfig):

    min_words_to_remove_span: int = 0

When it is positive, a duplicate span shorter than this many words is meant to be kept
rather than removed. The method accumulates the sentences of each removed run into
removed_span, word-counts that run as a unit, and restores it as a unit when it is short:

    for idx, s in enumerate(sentence_spans):
        line_text = doc.text[last_s : s[1]] if self.config.split_sentences else s
        ...
        if idx >= drop_until:
            if removed_span:
                original_formatted.append("<<<")
                if (
                    self.config.min_words_to_remove_span > 0
                    and len(self.tokenizer.word_tokenize("\\n".join(removed_span)))
                    < self.config.min_words_to_remove_span
                ):
                    kept_sentences.extend(removed_span)     # restore the whole short run
                removed_span.clear()
            kept_sentences.append(line_text)
        elif not removed_span:                              # only appends when empty
            removed_span.append(line_text)
            original_formatted.append(">>>")
        original_formatted.append(line_text)

The word-count gate and the restore both treat removed_span as the entire removed run. The
accumulation guard, however, is `elif not removed_span`, so a sentence is appended only when
removed_span is empty. These two facts contradict: removed_span can only ever hold the first
sentence of a run.
"""

# The word-count gate and the kept_sentences.extend restore both operate on removed_span as
# though it holds the whole removed run.
REMOVED_SPAN_USED_AS_WHOLE_RUN = True

# The accumulation branch is guarded by `elif not removed_span`, so it appends only when
# removed_span is empty: it can hold at most one sentence.
REMOVED_SPAN_APPENDS_ONLY_WHEN_EMPTY = True
