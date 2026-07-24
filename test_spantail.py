"""Tests: datatrove sentence-dedup keeps only the first sentence of a short duplicate span."""
from dedup import dedup_datatrove, dedup_correct
from consequence import tail_lost, word_gate_undercount
from excerpt import (REMOVED_SPAN_USED_AS_WHOLE_RUN,
                     REMOVED_SPAN_APPENDS_ONLY_WHEN_EMPTY)

LINES = ["Keep zero.", "Dup one.", "Dup two two two.", "Dup three.", "Keep four.", "Keep five."]
DUP_STARTS = [1]


def test_base_case_feature_off_matches():
    # with the feature off, removed_span never affects kept text: buggy == correct
    got = dedup_datatrove(LINES, DUP_STARTS, 3, 0)
    want = dedup_correct(LINES, DUP_STARTS, 3, 0)
    assert got == want == ["Keep zero.", "Keep four.", "Keep five."]


def test_short_span_loses_its_tail():
    got = dedup_datatrove(LINES, DUP_STARTS, 3, 100)
    want = dedup_correct(LINES, DUP_STARTS, 3, 100)
    # correct keeps the whole 3-sentence run; datatrove keeps only the first
    assert want == LINES
    assert got == ["Keep zero.", "Dup one.", "Keep four.", "Keep five."]
    assert "Dup two two two." not in got and "Dup three." not in got


def test_exactly_n_minus_one_lost_for_each_run_length():
    for n in (2, 3, 5, 8):
        r = tail_lost(n)
        # the correct run keeps n sentences, datatrove keeps 1, so n-1 are lost
        assert r["kept_by_correct"] - r["kept_by_datatrove"] == n - 1
        assert r["sentences_lost"] == n - 1


def test_word_gate_undercounts_the_run():
    for n in (2, 3, 5):
        r = word_gate_undercount(n)
        # gate sees only the first sentence's words, a strict undercount for n >= 2
        assert r["words_the_gate_sees"] < r["true_span_words"]


def test_datatrove_and_correct_diverge_only_with_feature_on():
    off_same = dedup_datatrove(LINES, DUP_STARTS, 3, 0) == dedup_correct(LINES, DUP_STARTS, 3, 0)
    on_diff = dedup_datatrove(LINES, DUP_STARTS, 3, 100) != dedup_correct(LINES, DUP_STARTS, 3, 100)
    assert off_same and on_diff


def test_excerpt_flags():
    assert REMOVED_SPAN_USED_AS_WHOLE_RUN is True
    assert REMOVED_SPAN_APPENDS_ONLY_WHEN_EMPTY is True


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok", fn.__name__)
    print(f"\nall {len(fns)} tests passed")
