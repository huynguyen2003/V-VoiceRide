from prompts import DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT


def test_dialogue_action_selection_prompt_defines_typed_actions() -> None:
    assert "update_booking_slots" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "start_booking" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "select_location" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "confirm_booking" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "correction" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "personal_reference" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "Thiếu slot không phải lỗi" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
    assert "Xin chào tôi muốn đặt xe đi Mỹ Đình" in DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
