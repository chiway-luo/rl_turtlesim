"""
训练入口: 将 TurtleEnv 与 QAgent 结合，运行 Q-Learning 训练循环。

用法:
    ros2 run turtle_rl train
"""

import rclpy
import os

from turtle_rl.turtle_env import TurtleEnv
from turtle_rl.q_agent    import QAgent, discretize


# ── 超参数 ────────────────────────────────────────────────────────────────────
MAX_EPISODES    = 500    # 总训练轮数
MAX_STEPS       = 500    # 每轮最大步数
SAVE_INTERVAL   = 50     # 每隔多少轮保存一次 Q 表
MODEL_PATH      = os.path.expanduser('~/stu_rl/ws00_rl_turtle/models/q_table.pkl')


def main():
    rclpy.init()
    env   = TurtleEnv()
    agent = QAgent(
        alpha=0.1, # 学习率
        gamma=0.95, # 折扣因子
        epsilon=1.0, # 初始探索率
        epsilon_min=0.05, # 最小探索率
        epsilon_decay=0.995, # 每轮后 epsilon 的衰减倍率
    )

    # 若已有保存的模型，续训
    if os.path.exists(MODEL_PATH):
        agent.load(MODEL_PATH)
        env.get_logger().info(f'已加载模型: {MODEL_PATH}  epsilon={agent.epsilon:.3f}')

    episode_rewards = []

    try:
        for ep in range(1, MAX_EPISODES + 1):
            # ── 重置环境 ──────────────────────────────────────────────────────────
            env.reset()
            env.set_goal() # 每轮开始随机设置新目标位置

            _, _, distance, angle_error = env.get_state()
            state     = discretize(distance, angle_error)
            total_rew = 0.0 # 记录本轮总奖励

            for step in range(MAX_STEPS):
                # ── 选择动作 ──────────────────────────────────────────────────────
                action_idx = agent.select_action(state)
                action     = agent.get_action_values(action_idx)

                # ── 执行动作，获取新状态 ──────────────────────────────────────────
                (_, _, next_dist, next_angle), reward, done = env.step(action)
                next_state = discretize(next_dist, next_angle)

                # ── 到达目标额外给正奖励（区分目标达成 vs 碰边界） ────────────────
                if done and next_dist < 0.5:
                    reward += 20.0

                # ── 更新 Q 表 ─────────────────────────────────────────────────────
                agent.update(state, action_idx, reward, next_state, done)

                state      = next_state
                total_rew += reward

                if done:
                    break

            # ── episode 结束 ──────────────────────────────────────────────────────
            agent.decay_epsilon()
            episode_rewards.append(total_rew)

            avg_rew = sum(episode_rewards[-20:]) / min(len(episode_rewards), 20)
            env.get_logger().info(
                f'Episode {ep:4d}/{MAX_EPISODES} | '
                f'steps={step+1:3d} | '
                f'reward={total_rew:7.2f} | '
                f'avg20={avg_rew:7.2f} | '
                f'ε={agent.epsilon:.3f}'
            )

            # ── 定期保存 ──────────────────────────────────────────────────────────
            if ep % SAVE_INTERVAL == 0:
                agent.save(MODEL_PATH)
                env.get_logger().info(f'Q 表已保存至 {MODEL_PATH}')

    except KeyboardInterrupt:
        env.get_logger().info('训练被中断，正在保存模型...')

    # 训练结束或中断时保存模型
    agent.save(MODEL_PATH)
    env.get_logger().info('模型已保存。')

    env.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
