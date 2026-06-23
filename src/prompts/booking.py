from pathlib import Path


def load_prompt(filename: str) -> str:
    prompt_path = Path(__file__).resolve().parent / filename
    return prompt_path.read_text(encoding="utf-8").strip()


DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT = load_prompt("dialogue_action_selection_system.txt")
