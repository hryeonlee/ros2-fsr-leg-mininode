"""fsr_sensor_node — 가상 압력값 6개를 주기적으로 발행한다(실물 센서 없음).

토픽: /fsr/raw  (std_msgs/msg/Float32MultiArray, 길이 6)
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray

# 다리 1번만 눌렸다 떼였다 하는 시나리오 (히스테리시스 확인용)
SCENARIO = [0.0, 1.5, 2.5, 3.2, 3.5, 2.5, 2.1, 1.9, 0.5, -1.0]


class FsrSensorNode(Node):
    def __init__(self):
        super().__init__("fsr_sensor_node")
        self.declare_parameter("period_sec", 0.5)
        period = float(self.get_parameter("period_sec").value)
        self.pub = self.create_publisher(Float32MultiArray, "/fsr/raw", 10)
        self.step = 0
        self.timer = self.create_timer(period, self.on_timer)

    def on_timer(self):
        leg1 = SCENARIO[self.step % len(SCENARIO)]
        msg = Float32MultiArray()
        msg.data = [float(leg1), 0.0, 0.0, 0.0, 0.0, 0.0]
        self.pub.publish(msg)
        self.get_logger().info(f"publish /fsr/raw {list(msg.data)}")
        self.step += 1


def main(args=None):
    rclpy.init(args=args)
    node = FsrSensorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
