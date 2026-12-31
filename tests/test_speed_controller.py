from core.speed_controller import SpeedController, base_char_delay


def test_base_char_delay_formula():
    assert abs(base_char_delay(60) - 0.2) < 1e-6
    assert abs(base_char_delay(120) - 0.1) < 1e-6


def test_wpm_clamping():
    assert base_char_delay(1) == base_char_delay(10)
    assert base_char_delay(999) == base_char_delay(200)


def test_speed_drift_varies_gradually():
    ctrl = SpeedController(80, drift_enabled=True, initial_speed_factor=0.9, drift_amplitude=0.1)
    start_wpm = ctrl.get_effective_wpm(0, 500)
    mid_wpm = ctrl.get_effective_wpm(100, 500)
    assert start_wpm < 80
    assert start_wpm != mid_wpm
