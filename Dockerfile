# ROS 2 Humble 기반 실습 이미지 (intent 범위: Gazebo·launch 제외)
FROM ros:humble-ros-base

SHELL ["/bin/bash", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3-pytest python3-colcon-common-extensions \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /ws
COPY src/ src/

RUN source /opt/ros/humble/setup.bash && colcon build --packages-select fsr_mininode

# 마지막 테스트 명령 (&& 2개: 테스트 실행 && 결과 출력)
RUN source /opt/ros/humble/setup.bash && colcon test --packages-select fsr_mininode && colcon test-result --verbose

CMD ["bash", "-c", "source /opt/ros/humble/setup.bash && source /ws/install/setup.bash && ros2 run fsr_mininode leg_controller_node"]
