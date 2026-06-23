from prompts import DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT


def test_dialogue_action_selection_prompt_defines_typed_actions() -> None:
    assert "update_booking_slots" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "select_location" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "confirm_booking" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "correction" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "personal_reference" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
