"""6족 FSR 착지 정지 판단 — ROS 2에 의존하지 않는 순수 함수 모듈.

6족 랜딩기어(2023, Arduino)의 "압력 >= 3에서 다리 정지" 동작을 재현용으로 단순화했다.
- 켜짐 기준(threshold_on) 이상  -> STOP (접지, 다리 정지)
- 꺼짐 기준(threshold_off) 이하 -> WALK (떨어짐, 다리 이동)
- 그 사이(히스테리시스 구간)    -> 이전 명령 유지
- 이상치(음수, NaN, 무한대, 측정 상한 초과) -> STOP (안전 쪽으로 정지 — 히스테리시스·이상치 Fail-safe 설계 기준)
"""
import math
from typing import List, Sequence

NUM_LEGS = 6
STOP = "STOP"
WALK = "WALK"
DEFAULT_ON = 3.0
DEFAULT_OFF = 2.0
DEFAULT_MAX_VALID = 10.0  # 가상 압력값 상한(단순화 값, 실물 센서 보정값 아님)


def is_valid_reading(value: float, max_valid: float = DEFAULT_MAX_VALID) -> bool:
    """압력값이 측정 가능한 범위(0 이상, 상한 이하, 유한수)인지."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    if math.isnan(value) or math.isinf(value):
        return False
    return 0.0 <= value <= max_valid


def decide_leg(value: float, prev: str,
               threshold_on: float = DEFAULT_ON,
               threshold_off: float = DEFAULT_OFF,
               max_valid: float = DEFAULT_MAX_VALID) -> str:
    """다리 하나의 다음 명령(STOP/WALK)을 계산한다."""
    if threshold_off >= threshold_on:
        raise ValueError("threshold_off must be smaller than threshold_on")
    if prev not in (STOP, WALK):
        raise ValueError(f"prev must be STOP or WALK, got {prev!r}")
    if not is_valid_reading(value, max_valid):
        return STOP
    if value >= threshold_on:
        return STOP
    if value <= threshold_off:
        return WALK
    return prev


def decide_legs(values: Sequence[float], prev: Sequence[str],
                threshold_on: float = DEFAULT_ON,
                threshold_off: float = DEFAULT_OFF,
                max_valid: float = DEFAULT_MAX_VALID) -> List[str]:
    """다리 6개의 명령 목록을 계산한다."""
    if len(values) != NUM_LEGS:
        raise ValueError(f"expected {NUM_LEGS} values, got {len(values)}")
    if len(prev) != NUM_LEGS:
        raise ValueError(f"expected {NUM_LEGS} previous commands, got {len(prev)}")
    return [decide_leg(v, p, threshold_on, threshold_off, max_valid)
            for v, p in zip(values, prev)]
