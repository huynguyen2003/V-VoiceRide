from pathlib import Path


def load_prompt(filename: str) -> str:
    prompt_path = Path(__file__).resolve().parent / filename
    return prompt_path.read_text(encoding="utf-8").strip()


BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT = load_prompt("booking_slot_extraction_system.txt")
CHANGE_FIELD_SELECTION_SYSTEM_PROMPT = load_prompt("change_field_selection_system.txt")
PENDING_LOCATION_REPLY_SYSTEM_PROMPT = load_prompt("pending_location_reply_system.txt")
