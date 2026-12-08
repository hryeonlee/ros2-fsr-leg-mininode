"""leg_controller_node — /fsr/raw를 구독해 leg_logic 순수 함수로 판단하고 명령을 발행한다.

구독: /fsr/raw     (std_msgs/msg/Float32MultiArray, 길이 6)
발행: /leg/command (std_msgs/msg/String, 예: "STOP,WALK,WALK,WALK,WALK,WALK")
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray, String

from fsr_mininode.leg_logic import (DEFAULT_MAX_VALID, DEFAULT_OFF, DEFAULT_ON,
                                    NUM_LEGS, WALK, decide_legs)


class LegControllerNode(Node):
    def __init__(self):
        super().__init__("leg_controller_node")
        self.declare_parameter("threshold_on", DEFAULT_ON)
        self.declare_parameter("threshold_off", DEFAULT_OFF)
        self.declare_parameter("max_valid", DEFAULT_MAX_VALID)
        self.prev = [WALK] * NUM_LEGS
        self.pub = self.create_publisher(String, "/leg/command", 10)
        self.sub = self.create_subscription(Float32MultiArray, "/fsr/raw", self.on_fsr, 10)

    def on_fsr(self, msg: Float32MultiArray):
        on = float(self.get_parameter("threshold_on").value)
        off = float(self.get_parameter("threshold_off").value)
        mx = float(self.get_parameter("max_valid").value)
        try:
            cmds = decide_legs(list(msg.data), self.prev, on, off, mx)
        except ValueError as e:
            self.get_logger().warn(f"invalid input, keep previous: {e}")
            return
        self.prev = cmds
        out = String()
        out.data = ",".join(cmds)
        self.pub.publish(out)
        self.get_logger().info(f"/fsr/raw {[round(v, 2) for v in msg.data]} -> /leg/command {out.data}")


def main(args=None):
    rclpy.init(args=args)
    node = LegControllerNode()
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
