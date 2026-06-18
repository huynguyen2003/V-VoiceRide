from prompts import BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT, CHANGE_FIELD_SELECTION_SYSTEM_PROMPT


def test_booking_slot_extraction_prompt_is_loaded_from_text_file() -> None:
    assert "pickup" in BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
    assert "wants_confirmation" in BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
    assert "rejects_confirmation" in BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
    assert "Không trả thêm giải thích." in BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT


def test_change_field_selection_prompt_is_loaded_from_text_file() -> None:
    assert "select_field" in CHANGE_FIELD_SELECTION_SYSTEM_PROMPT
    assert "new_value" in CHANGE_FIELD_SELECTION_SYSTEM_PROMPT
    assert "vehicle_type" in CHANGE_FIELD_SELECTION_SYSTEM_PROMPT
