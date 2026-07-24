# spantail

datatrove's sentence deduplication has a "keep short duplicate spans" option,
`min_words_to_remove_span`: a run of duplicate sentences shorter than that many words is meant
to be restored rather than deleted. The restore is wired to the wrong accumulator. The code
collects the removed run into `removed_span`, word-counts it as a unit, and restores it as a
unit, but the branch that fills `removed_span` is guarded by `elif not removed_span`, so it
appends a sentence only while the accumulator is empty. `removed_span` therefore holds only
the first sentence of the run. When the feature keeps a short duplicate span, every sentence
after the first is silently dropped, and the word-count that decides whether to keep the span
is taken from that single first sentence.

## The code

`src/datatrove/pipeline/dedup/sentence_dedup.py`, `SentenceDedupFilter.remove_dup_sentences`,
current main. Inside the loop over sentences, for a sentence that is inside a removed run
(`idx < drop_until`):

```python
        elif not removed_span:
            removed_span.append(line_text)
            original_formatted.append(">>>")
```

and when the run ends, the run is word-counted and restored as a whole:

```python
        if idx >= drop_until:
            if removed_span:
                if (self.config.min_words_to_remove_span > 0
                    and len(self.tokenizer.word_tokenize("\n".join(removed_span)))
                        < self.config.min_words_to_remove_span):
                    kept_sentences.extend(removed_span)
                removed_span.clear()
            kept_sentences.append(line_text)
```

`word_tokenize("\n".join(removed_span))` and `kept_sentences.extend(removed_span)` both treat
`removed_span` as the entire removed run. The `elif not removed_span` guard means it never
holds more than the run's first sentence. Those two facts cannot both be intended.

## What it does

With `min_words_to_remove_span = 0` (the default) `removed_span` never affects the kept text,
only the `>>>`/`<<<` debug markers on the second return value, which stay correct. The bug
bites exactly when the feature is enabled. For a removed run of `n` sentences that the config
asks to keep:

```
short duplicate spans the config asked to keep lose their tail:
  run of 2 sentences: datatrove keeps 3, correct keeps 4, silently lost 1
  run of 3 sentences: datatrove keeps 3, correct keeps 5, silently lost 2
  run of 5 sentences: datatrove keeps 3, correct keeps 7, silently lost 4
  run of 8 sentences: datatrove keeps 3, correct keeps 10, silently lost 7
```

Exactly `n - 1` of the `n` sentences are dropped. The keep-or-remove word gate is computed on
the first sentence alone, so it undercounts the run:

```
  run of 2 sentences: gate sees 5 words, true span has 10
  run of 3 sentences: gate sees 5 words, true span has 15
  run of 5 sentences: gate sees 5 words, true span has 25
```

so the length test fires on the wrong number and a run that the full-span word count would
have removed can instead have its first sentence spuriously kept. The base case confirms the
harness: with the feature off, the datatrove logic and a correct accumulator produce the same
output.

## Scope

This is a real logic error on current main, and it is limited to runs where
`min_words_to_remove_span > 0`. That field is a supported, non-adversarial dedup-tuning option
(skip removing duplicate spans too short to be worth deleting). Any pipeline that sets it
loses the tail of every short duplicate span it meant to preserve, with no error. The fix is
to accumulate the whole run: replace `elif not removed_span:` with an `else:` branch (and emit
the `>>>` marker only on the first append).

## Layout

- `excerpt.py`: the guarded accumulation branch and the whole-run word-count and restore,
  quoted with the config field, and the two flags that state the contradiction (Apache-2.0).
- `dedup.py`: the current-main logic and a correct accumulator, differing only in that branch.
- `consequence.py`: the `n - 1` lost sentences per run and the word-gate undercount.
- `test_spantail.py`: the feature-off base case matches, a short span loses its tail, exactly
  `n - 1` sentences are lost per run, the word gate undercounts, and the two paths diverge only
  with the feature on.

## Reproduce

```
python dedup.py
python consequence.py
python test_spantail.py
```

The branch and the restore are quoted from current main; the fix is to collect the entire
removed run into `removed_span` so the word count and the restore see the span they were
written for.
