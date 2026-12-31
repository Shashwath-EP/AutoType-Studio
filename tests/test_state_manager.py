from core.state_manager import AppState, StateManager


def test_valid_transitions():
    sm = StateManager()
    assert sm.state == AppState.IDLE
    assert sm.transition(AppState.COUNTDOWN)
    assert sm.transition(AppState.TYPING)
    assert sm.transition(AppState.PAUSED)
    assert sm.transition(AppState.TYPING)
    assert sm.transition(AppState.COMPLETED)
    assert sm.transition(AppState.IDLE)


def test_invalid_transition_rejected():
    sm = StateManager()
    assert not sm.transition(AppState.PAUSED)
    assert sm.state == AppState.IDLE
