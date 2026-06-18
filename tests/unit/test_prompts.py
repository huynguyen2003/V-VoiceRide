from prompts import BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT


def test_booking_slot_extraction_prompt_is_loaded_from_text_file() -> None:
    assert "pickup" in BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
    assert "wants_confirmation" in BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
    assert "Không trả thêm giải thích." in BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
