from core.correction_handler import CorrectionHandler
from core.mistake_generator import SimulatedMistake


def test_correction_never_deletes_preexisting_text():
    handler = CorrectionHandler()
    mistake = SimulatedMistake(
        kind="wrong_char",
        typed_text="xyz",
        intended_text="abc",
        source_chars_consumed=1,
    )
    # Only 1 char was typed in this session -> max 1 backspace allowed.
    handler.record_typed(1)
    plan = handler.plan_correction(mistake)
    assert plan.backspaces == 1
    assert plan.retype_text == "abc"


def test_record_backspaces_clamps_to_zero():
    handler = CorrectionHandler()
    handler.record_typed(2)
    deleted = handler.record_backspaces(5)
    assert deleted == 2
    assert handler.session_chars_typed == 0
