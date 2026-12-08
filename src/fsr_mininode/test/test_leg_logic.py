"""a단계: 경계값 테스트 (ROS 없이 pytest만으로 실행)."""
import math

import pytest

from fsr_mininode.leg_logic import (NUM_LEGS, STOP, WALK, decide_leg,
                                    decide_legs, is_valid_reading)


# --- 0 ---------------------------------------------------------------
def test_zero_is_walk():
    assert decide_leg(0.0, WALK) == WALK
    assert decide_leg(0.0, STOP) == WALK  # 0 <= off 이므로 떨어짐


# --- 음수 / 이상치 ------------------------------------------------------
@pytest.mark.parametrize("bad", [-0.1, -5.0, math.nan, math.inf, -math.inf, 10.01, 999.0])
def test_invalid_reading_fails_safe_to_stop(bad):
    assert not is_valid_reading(bad)
    assert decide_leg(bad, WALK) == STOP


@pytest.mark.parametrize("bad", [None, "3.5", True])
def test_non_number_is_invalid(bad):
    assert not is_valid_reading(bad)
    assert decide_leg(bad, WALK) == STOP


def test_upper_limit_itself_is_valid():
    assert is_valid_reading(10.0)
    assert decide_leg(10.0, WALK) == STOP


# --- 임계값 미만 / 정확히 같음 / 초과 (켜짐 3.0) ----------------------------
def test_just_below_on_keeps_walk():
    assert decide_leg(2.999, WALK) == WALK


def test_equal_on_is_stop():
    assert decide_leg(3.0, WALK) == STOP


def test_above_on_is_stop():
    assert decide_leg(3.5, WALK) == STOP


# --- 꺼짐 기준(2.0)과 히스테리시스 ---------------------------------------
def test_equal_off_is_walk():
    assert decide_leg(2.0, STOP) == WALK


def test_hysteresis_band_keeps_previous():
    assert decide_leg(2.5, STOP) == STOP
    assert decide_leg(2.5, WALK) == WALK


def test_sequence_no_chattering():
    prev = WALK
    out = []
    for v in [0.0, 3.1, 2.9, 2.1, 3.0, 2.0, 2.5]:
        prev = decide_leg(v, prev)
        out.append(prev)
    assert out == [WALK, STOP, STOP, STOP, STOP, WALK, WALK]


# --- 6개 다리 / 입력 오류 ---------------------------------------------
def test_decide_legs_mixed():
    values = [3.5, 0.0, 2.5, -1.0, 2.0, 3.0]
    prev = [WALK, STOP, STOP, WALK, STOP, WALK]
    assert decide_legs(values, prev) == [STOP, WALK, STOP, STOP, WALK, STOP]


def test_wrong_length_raises():
    with pytest.raises(ValueError):
        decide_legs([0.0] * (NUM_LEGS - 1), [WALK] * NUM_LEGS)
    with pytest.raises(ValueError):
        decide_legs([0.0] * NUM_LEGS, [WALK] * 3)


def test_bad_thresholds_raise():
    with pytest.raises(ValueError):
        decide_leg(1.0, WALK, threshold_on=2.0, threshold_off=2.0)


def test_bad_prev_raises():
    with pytest.raises(ValueError):
        decide_leg(1.0, "RUN")
