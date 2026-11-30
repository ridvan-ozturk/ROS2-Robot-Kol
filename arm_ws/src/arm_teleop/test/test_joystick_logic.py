from arm_teleop.joystick_teleop import JoystickState, normalize, CENTER, LIMITS


def test_deadzone_returns_zero():
    assert normalize(CENTER) == 0.0
    assert normalize(CENTER + 299) == 0.0


def test_normalize_is_clamped():
    assert normalize(4095) == 1.0
    assert -1.0 <= normalize(0) < 0


def test_mode_changes_only_on_rising_edge():
    s = JoystickState()
    s.update(CENTER, CENTER, 1)
    s.update(CENTER, CENTER, 1)   # held: must not change again
    assert s.mode == 1
    s.update(CENTER, CENTER, 0)
    s.update(CENTER, CENTER, 1)
    assert s.mode == 2


def test_stick_integrates_and_holds_position():
    s = JoystickState()
    for _ in range(10):
        s.update(4095, CENTER, 0)
    moved = s.positions[0]
    assert moved > 0
    s.update(CENTER, CENTER, 0)
    assert s.positions[0] == moved


def test_limits_respected():
    s = JoystickState()
    for _ in range(2000):
        s.update(4095, 4095, 0)
    assert s.positions[1] <= LIMITS[1][1]
