import json

from app.services.run_execution_card import RunExecutionCard


def _all_markdown_contents(card: dict) -> list[str]:
    return [
        el.get("content", "")
        for el in card["body"]["elements"]
        if el.get("tag") == "markdown"
    ]


def test_card_never_contains_at_mention():
    card = RunExecutionCard(user_id="ou_test")

    card.append_text_chunk("first")
    card.append_text_chunk("last")

    built = card.build_card(status="success")
    as_json = json.dumps(built, ensure_ascii=False)
    assert "<at" not in as_json


def test_pop_last_text_event_removes_only_that_text():
    card = RunExecutionCard(user_id="ou_test")

    k1 = card.append_text_chunk("first")
    k2 = card.append_text_chunk("last")
    assert k1 and k2

    removed = card.pop_last_text_event(key=k2)
    assert removed is not None
    assert removed.content == "last"

    built = card.build_card(status="success")
    markdowns = _all_markdown_contents(built)
    assert "first" in markdowns
    assert "last" not in markdowns
