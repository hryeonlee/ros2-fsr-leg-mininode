# ros2-fsr-leg-mininode — 6족 FSR 착지 정지 로직을 ROS 2 Humble 노드로

6족 보행 드론 랜딩기어(2023, Arduino)에서 압력센서(FSR) 값이 기준 이상이면 다리를 멈추던 로직을, ROS 2 Humble의 Pub/Sub 노드 2개와 ROS에 의존하지 않는 순수 함수로 나눠 다시 구현한 **실습 프로젝트**입니다. 실물 센서·하드웨어는 연결하지 않습니다(가상 압력값).

> 범위: Gazebo·launch·CI·실물 센서·커스텀 메시지 제외.

## 진행 상태

| 단계 | 내용 | 상태 |
|---|---|---|
| a | 순수 판단 함수 `leg_logic.py` + 경계값 `pytest` | **통과** — 22 passed (ROS 없는 Linux 환경) |
| b | `fsr_sensor_node` → `/fsr/raw` → `leg_controller_node` → `/leg/command` | **검증 완료** — 2026-12-09, Windows + Docker Desktop(WSL2) |
| c | `Dockerfile`(Humble) build · `colcon test` · run | **검증 완료** — 2026-12-09, Windows + Docker Desktop(WSL2) |

## 구조

```
 fsr_sensor_node ──/fsr/raw (Float32MultiArray ×6)──▶ leg_controller_node ──/leg/command (String)──▶
   가상 압력값                                         │ leg_logic.decide_legs()      "STOP,WALK,WALK,WALK,WALK,WALK"
                                                       └ 순수 함수 (pytest 대상)
```

| 입력 (다리 1개) | 명령 |
|---|---|
| 값 ≥ 3.0 (켜짐 기준) | `STOP` (접지, 다리 정지) |
| 값 ≤ 2.0 (꺼짐 기준) | `WALK` |
| 2.0 < 값 < 3.0 | 이전 명령 유지 (히스테리시스 — 경계에서 STOP/WALK가 흔들리는 것 방지) |
| 음수 · NaN · 무한대 · 10.0 초과 · 숫자 아님 | `STOP` (이상치는 안전 쪽으로 정지) |

> 기준값 3.0은 6족 원래 코드의 "압력 ≥ 3에서 정지"를 빌린 **재현용 단순화**입니다. 꺼짐 기준(2.0)·이상치 처리·상한 10.0은 이 실습에서 새로 넣은 설계입니다.

```
ros2-fsr-leg-mininode/
├── Dockerfile  .dockerignore  .gitignore  README.md
├── docs/                             ← 실행 캡처 3장
└── src/fsr_mininode/                 ← ROS 2 패키지 (ament_python)
    ├── package.xml  setup.py  setup.cfg  resource/fsr_mininode
    ├── fsr_mininode/
    │   ├── leg_logic.py              ← a단계 순수 함수
    │   ├── fsr_sensor_node.py        ← b단계 발행 노드
    │   └── leg_controller_node.py    ← b단계 구독·판단·발행 노드
    └── test/test_leg_logic.py        ← a단계 경계값 테스트
```

## Windows PowerShell 실행 가이드 (5단계)

> 준비: Docker Desktop 설치·실행(WSL2 백엔드). PowerShell에서 `docker version`이 Server까지 나오면 OK.

**1. 저장소 폴더로 이동**
```powershell
git clone https://github.com/hryeonlee/ros2-fsr-leg-mininode.git
cd ros2-fsr-leg-mininode
```

**2. (선택) ROS 없이 a단계 테스트만 먼저**
```powershell
python -m pip install pytest
cd src\fsr_mininode
python -m pytest -v test
cd ..\..
```
기대: `22 passed`

**3. 이미지 빌드 — 빌드 중 colcon test까지 자동 실행**
```powershell
docker build -t fsr-mininode .
```
`[6/6]` 단계에서 `colcon test && colcon test-result --verbose`가 실행되며, 테스트가 하나라도 실패하면 빌드가 중단됩니다. 마지막에 `naming to docker.io/library/fsr-mininode:latest`가 나오면 성공.

**4. 컨테이너 1개를 띄워 두 노드 실행 (창 2개)**
```powershell
# 창 A: 컨트롤러 (CMD 기본값)
docker run --rm -it --name fsr fsr-mininode

# 창 B: 같은 컨테이너에 들어가 센서 노드 실행
docker exec -it fsr bash -c "source /opt/ros/humble/setup.bash && source /ws/install/setup.bash && ros2 run fsr_mininode fsr_sensor_node"
```

**5. 결과 토픽 확인 (창 C)**
```powershell
docker exec -it fsr bash -c "source /opt/ros/humble/setup.bash && ros2 topic echo /leg/command"
```
결과: 다리 1번 값이 `0.0 → 3.2 → 2.5 → 1.9 → -1.0`으로 바뀔 때 `WALK → STOP → STOP(유지) → WALK → STOP(이상치)`.

끝내기: 각 창에서 `Ctrl + C`.

## 검증 기록

### 2026-12-09 — Windows + Docker Desktop(WSL2), ROS 2 Humble (`ros:humble-ros-base`)

- `docker build`: `[2/6]`~`[6/6]` 완료 — `[5/6] colcon build`, `[6/6] colcon test` + `colcon test-result --verbose` 통과(실패 시 빌드가 중단되는 구조).
- `leg_controller_node` + `fsr_sensor_node` 동시 실행: 히스테리시스(3.2·3.5 `STOP` → 2.5·2.1 유지 → 1.9 `WALK`)와 이상치 `-1.0` → `STOP` 확인.
- `ros2 topic echo /leg/command`: `WALK ↔ STOP` 전환 확인.

**① Docker 빌드 + colcon build/test**

![docker build + colcon test](docs/01_docker_build_colcon_test.png)

**② leg_controller_node 입력·출력 (1사이클)**

![leg_controller_node io](docs/02_leg_controller_io.png)

**③ /leg/command 토픽 출력**

![ros2 topic echo /leg/command](docs/03_leg_command_echo.png)

<details><summary>leg_controller_node 실제 출력 — 1사이클 (11줄)</summary>

```
[INFO] [1796746002.540284055] [leg_controller_node]: /fsr/raw [0.0, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command WALK,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746002.898874731] [leg_controller_node]: /fsr/raw [1.5, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command WALK,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746003.400298979] [leg_controller_node]: /fsr/raw [2.5, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command WALK,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746003.899509493] [leg_controller_node]: /fsr/raw [3.2, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command STOP,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746004.398763839] [leg_controller_node]: /fsr/raw [3.5, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command STOP,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746004.899469765] [leg_controller_node]: /fsr/raw [2.5, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command STOP,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746005.399515538] [leg_controller_node]: /fsr/raw [2.1, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command STOP,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746005.898806474] [leg_controller_node]: /fsr/raw [1.9, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command WALK,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746006.399063582] [leg_controller_node]: /fsr/raw [0.5, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command WALK,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746006.899363883] [leg_controller_node]: /fsr/raw [-1.0, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command STOP,WALK,WALK,WALK,WALK,WALK
[INFO] [1796746007.398750615] [leg_controller_node]: /fsr/raw [0.0, 0.0, 0.0, 0.0, 0.0, 0.0] -> /leg/command WALK,WALK,WALK,WALK,WALK,WALK
```
</details>

### 2026-12-05 — a단계 pytest (ROS 없음)

- Linux, Python 3.10.12, pytest 9.2.0에서 `python3 -m pytest -v test` → **22 passed in 0.26s** (Python 3.13에서도 22 passed).
- 경계값 범위: 0 · 음수(-0.1, -5.0) · 이상치(NaN, ±inf, 10.01, 999.0, None, 문자열, bool) · 임계값 미만(2.999) · 정확히 같음(3.0, 꺼짐 2.0) · 초과(3.5) · 히스테리시스 구간(2.5) · 연속 입력 채터링 · 길이·기준값·이전값 오류.

<details><summary>pytest -v 출력 (22줄)</summary>

```
test/test_leg_logic.py::test_zero_is_walk PASSED                         [  4%]
test/test_leg_logic.py::test_invalid_reading_fails_safe_to_stop[-0.1] PASSED [  9%]
test/test_leg_logic.py::test_invalid_reading_fails_safe_to_stop[-5.0] PASSED [ 13%]
test/test_leg_logic.py::test_invalid_reading_fails_safe_to_stop[nan] PASSED [ 18%]
test/test_leg_logic.py::test_invalid_reading_fails_safe_to_stop[inf] PASSED [ 22%]
test/test_leg_logic.py::test_invalid_reading_fails_safe_to_stop[-inf] PASSED [ 27%]
test/test_leg_logic.py::test_invalid_reading_fails_safe_to_stop[10.01] PASSED [ 31%]
test/test_leg_logic.py::test_invalid_reading_fails_safe_to_stop[999.0] PASSED [ 36%]
test/test_leg_logic.py::test_non_number_is_invalid[None] PASSED          [ 40%]
test/test_leg_logic.py::test_non_number_is_invalid[3.5] PASSED           [ 45%]
test/test_leg_logic.py::test_non_number_is_invalid[True] PASSED          [ 50%]
test/test_leg_logic.py::test_upper_limit_itself_is_valid PASSED          [ 54%]
test/test_leg_logic.py::test_just_below_on_keeps_walk PASSED             [ 59%]
test/test_leg_logic.py::test_equal_on_is_stop PASSED                     [ 63%]
test/test_leg_logic.py::test_above_on_is_stop PASSED                     [ 68%]
test/test_leg_logic.py::test_equal_off_is_walk PASSED                    [ 72%]
test/test_leg_logic.py::test_hysteresis_band_keeps_previous PASSED       [ 77%]
test/test_leg_logic.py::test_sequence_no_chattering PASSED               [ 81%]
test/test_leg_logic.py::test_decide_legs_mixed PASSED                    [ 86%]
test/test_leg_logic.py::test_wrong_length_raises PASSED                  [ 90%]
test/test_leg_logic.py::test_bad_thresholds_raise PASSED                 [ 95%]
test/test_leg_logic.py::test_bad_prev_raises PASSED                      [100%]
22 passed in 0.26s
```
</details>

## 트러블슈팅
- `Dockerfile` 베이스 이미지를 `osrf/ros:humble-ros-base` → 공식 이미지 `ros:humble-ros-base`로 수정해 빌드.
- `docker build`에서 이미지 내려받기가 느림 → 첫 빌드는 수 분 걸릴 수 있음.
- `ros2 run`에서 `Package 'fsr_mininode' not found` → `source /ws/install/setup.bash` 빠짐.
- PowerShell 한글 경로 문제 → 영문 경로로 복사해서 실행.
