"""Preserve unique text and distinguish repeated source passages from refrains."""

import pytest

from src.ingest.opinions.parsing.repeated_passages import reconcile


def test_texan_run_together_credits():
    lead = "The garden's first season will open in May, with new paths and a small orchard."
    ending = "Green is the garden coordinator."
    middle = ["A new committee will meet.", "It will welcome students.", "Please come."]
    source = [lead, *middle, ending + lead, *middle, ending]
    flags = []
    assert reconcile("utaustin", source, flags) == [lead, *middle, ending]
    assert flags == ["repeated_source_block"]
    source[2] = "This meeting is closed."
    assert reconcile("utaustin", source, []) == source


def test_texan_only_remove_duplicated_letter_before_both_marked_headings():
    letter = ["Dear editors,", "The new paths help us all.", "— Parks, organizer"]
    titles = ["The path ahead", "Consider the cost"]
    source = [*letter, titles[0], *letter, titles[1], "I disagree."]
    assert reconcile("utaustin", source, [], titles) == source[3:]
    assert reconcile("utaustin", source, [], titles[:1]) == source


def test_guardian_keep_response_with_intact_heading_and_initial():
    heading = "What should we do?"
    response = [
        "We have a choice.",
        "The orchard should stay.",
        "—J. Yu",
        "Opinion Editor",
    ]
    source = [
        "The path should stay.",
        "W",
        "e have a choice.",
        *response[1:],
        heading,
        *response,
    ]
    tags = ["signed_opinion_roundtable"]
    assert reconcile("ucsd", source, tags.copy(), [heading]) == [
        source[0],
        heading,
        *response,
    ]
    assert reconcile("ucsd", source, tags.copy()) == source
    source[2] += " The path is more important."
    assert reconcile("ucsd", source, tags.copy(), [heading]) == source


def test_dartmouth_fused_copy_must_match_both_paragraph_fragments():
    tail = " Many neighbors have worked together to keep the garden accessible to people of all ages."
    close = "We can ask for their advice and learn from their experience while drawing up a better plan."
    block = [
        "We can start now.",
        "There is plenty to do.",
        "The first step is a meeting.",
    ]
    start = "We are lucky." + tail
    source = [start, *block, close[:-1] + tail, *block, close]
    assert reconcile("dartmouth", source, []) == [start, *block, close]
    source[4] = close + " New plans arrived."
    assert reconcile("dartmouth", source, []) == source


@pytest.mark.parametrize("position", ["start", "end", "middle"])
def test_repeated_emerald_paragraphs_need_an_exact_consecutive_match(position):
    start = [] if position == "start" else ["Introduction."]
    end = [] if position == "end" else ["Conclusion."]
    phrases = ["A public garden", "A new library", "An outdoor classroom"]
    block = [p + " is welcome" * 16 + "." for p in phrases]
    src = [*start, *block, *block, *end]
    assert reconcile("uoregon", src, []) == [*start, *block, *end]
    revised = [*start, *block, "A different view.", *block, *end]
    assert reconcile("uoregon", revised, []) == revised


def test_review_ambiguous_repetitions_without_removing_words():
    long_quote = " ".join(["A long quotation."] * 28)
    for key in ["dartmouth", "ucsb", "uoregon"]:
        flags = []
        src = ["Introduction.", long_quote, long_quote, "A final thought."]
        assert reconcile(key, src, flags) == src
        assert flags == ["long_repeated_passage"]
    refrain = ["A pause.", "What next?", "One step at a time."] * 3
    assert reconcile("uoregon", refrain, []) == refrain
