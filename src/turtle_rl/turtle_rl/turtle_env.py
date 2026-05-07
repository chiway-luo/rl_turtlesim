# reset()
# step(action)
# get_state()

import rclpy
from std_srvs.srv import Empty
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
from rclpy.node import Node
import math
import random
from turtlesim.srv import Spawn


class TurtleEnv(Node):
    def __init__(self):
        super().__init__('turtle_rl_env')

        self.cmd_pub = self.create_publisher(
            Twist,
            '/turtle1/cmd_vel',
            10
        )

        self.pose_sub = self.create_subscription(
            Pose,
            '/turtle1/pose',
            self.pose_callback,
            10
        )

        # 创建spawn服务客户端
        self.spawn_client = self.create_client(Spawn, '/spawn')

        self.pose = None
        self.goal_x = 8.0
        self.goal_y = 8.0
        self.prev_distance = None # 用于计算奖励,初始值为None表示第一次计算奖励

    def pose_callback(self, msg):
        self.pose = msg

    def get_state(self):
        dx = self.goal_x - self.pose.x
        dy = self.goal_y - self.pose.y
        distance = math.sqrt(dx * dx + dy * dy)

        goal_angle = math.atan2(dy, dx)
        angle_error = goal_angle - self.pose.theta
        angle_error = math.atan2(math.sin(angle_error), math.cos(angle_error))

        return dx, dy, distance, angle_error
    
    def reset(self):
        client = self.create_client(Empty, '/reset')
        while not client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for /reset service...')
        
        request = Empty.Request()
        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future)

        # 清空旧位姿，等待 turtlesim 发布复位后的新位置
        self.pose = None
        while self.pose is None:
            rclpy.spin_once(self, timeout_sec=0.1)

        self.prev_distance = None # 用于计算奖励,初始值为None表示第一次计算奖励

    def step(self, action):
        twist = Twist()
        twist.linear.x = action[0]
        twist.angular.z = action[1]
        self.cmd_pub.publish(twist)

        # 等待 turtlesim 处理指令并发布新位姿（至少处理 3 次回调）
        for _ in range(3):
            rclpy.spin_once(self, timeout_sec=0.05)

        state = self.get_state()

        reward = 0.0
        _, _, distance, angle_error = state

        # 距离奖励：靠近目标为正，远离为负（第一步无 prev_distance 跳过）
        if self.prev_distance is not None:
            reward += (self.prev_distance - distance) * 2.0
        self.prev_distance = distance

        # 角度对齐奖励：每步都给，系数极小仅作方向引导
        reward += (1.0 - abs(angle_error) / math.pi) * 0.05

        # 步数惩罚：每步固定扣分，促使尽快到达目标
        reward -= 0.05

        # 到达目标
        done = distance < 0.5

        # 碰到边界：惩罚并终止（惩罚力度 2× 目标奖励，强制远离边界）
        MARGIN = 0.5  # turtlesim 边界约在 0~11
        if (self.pose.x < MARGIN or self.pose.x > 11.0 - MARGIN or
                self.pose.y < MARGIN or self.pose.y > 11.0 - MARGIN):
            reward -= 20.0
            done = True

        return state, reward, done

    def set_goal(self):
        self.goal_x = random.uniform(1.0, 10.0)
        self.goal_y = random.uniform(1.0, 10.0)
        self.spawn_client.call_async(Spawn.Request(x=self.goal_x, y=self.goal_y, theta=0.0, name='goal'))
        