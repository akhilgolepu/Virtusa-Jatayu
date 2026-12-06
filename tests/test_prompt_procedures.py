"""Round 19, part B: procedure words in the recogniser's prompt never push a drug name out of it."""
from jatayu.asr import PROMPT_PROCEDURES, PROMPT_TOKEN_LIMIT, fit_prompt, procedure_head


def _count(text):
    return len(text.split())


def test_fit_keeps_every_drug_and_uses_the_room_left():
    drugs = ["a", "b", "c"]
    head = procedure_head("Log.", "fit", drugs, _count, limit=9)  # Log. Procedures: CPR, splint, tourniquet. Drugs: a, b, c. = 9
    assert head == "Log. Procedures: CPR, splint, tourniquet."
    assert fit_prompt(head, drugs, _count, 9) == (f"{head} Drugs: a, b, c.", [])


def test_no_room_means_no_procedures_and_off_means_off():
    assert procedure_head("Log.", "fit", ["a", "b", "c"], _count, limit=5) == "Log."
    assert procedure_head("Log.", "off", ["a"], _count) == "Log."


def test_all_lists_every_procedure():
    assert procedure_head("Log.", "all", ["a"], _count, PROMPT_TOKEN_LIMIT).count(",") == len(PROMPT_PROCEDURES) - 1
