"""
Q-Learning Agent for TurtleSim
- 状态空间: (distance_bin, angle_bin)  离散化
- 动作空间: 20 个离散的 (linear_vel, angular_vel) 组合
           linear_vel  ∈ {0, 0.5, 1.0, 1.5}
           angular_vel ∈ {-2.0, -1.0, 0.0, 1.0, 2.0}
"""

import numpy as np
import os
import pickle


# ── 离散化参数 ────────────────────────────────────────────────────────────────
DISTANCE_BINS = np.array([0.5, 1.5, 3.0, 5.0, 7.0, 9.0, 12.0])  # 7 bins → index 0‥6
ANGLE_BINS    = np.linspace(-np.pi, np.pi, 9)[1:-1]               # 7 分割点 → 8 bins

# 离散动作: 笛卡尔积 linear_vel × angular_vel
# linear_vel:  [0, 0.5, 1.0, 1.5]  (静止 / 慢 / 中 / 快)
# angular_vel: [-2.0, -1.0, 0.0, 1.0, 2.0]  (大右转 / 小右转 / 直行 / 小左转 / 大左转)
ACTIONS = [
    (lv, av)
    for lv in [0.0, 0.5, 1.0, 1.5]
    for av in [-2.0, -1.0, 0.0, 1.0, 2.0]   
]  # 共 20 个动作
NUM_ACTIONS  = len(ACTIONS)             # 20
NUM_DIST     = len(DISTANCE_BINS) + 1   # 8
NUM_ANGLE    = len(ANGLE_BINS) + 1      # 8


def discretize(distance: float, angle_error: float) -> tuple:
    """将连续状态映射到离散索引 (dist_idx, angle_idx)。"""
    d_idx = int(np.digitize(distance,    DISTANCE_BINS))
    a_idx = int(np.digitize(angle_error, ANGLE_BINS))
    return (d_idx, a_idx)


class QAgent:
    """
    表格型 Q-Learning 智能体。

    超参数:
        alpha   — 学习率
        gamma   — 折扣因子
        epsilon — 探索率（ε-greedy）
        epsilon_min  — 最小探索率
        epsilon_decay — 每个 episode 后 epsilon 的衰减倍率
    """

    def __init__(
        self,
        alpha: float = 0.1,
        gamma: float = 0.95,
        epsilon: float = 1.0,
        epsilon_min: float = 0.05,
        epsilon_decay: float = 0.995,
    ):
        self.alpha         = alpha
        self.gamma         = gamma
        self.epsilon       = epsilon
        self.epsilon_min   = epsilon_min
        self.epsilon_decay = epsilon_decay

        # Q 表: shape = (dist_bins, angle_bins, num_actions)
        self.q_table = np.zeros((NUM_DIST, NUM_ANGLE, NUM_ACTIONS))

    # ── 动作选择 ──────────────────────────────────────────────────────────────

    def select_action(self, state: tuple) -> int:
        """ε-greedy 策略，返回动作索引。"""
        if np.random.random() < self.epsilon:
            return np.random.randint(NUM_ACTIONS)
        d_idx, a_idx = state
        q_values = self.q_table[d_idx, a_idx]
        # 加微小随机噪声打破平局，避免 Q 表全零时永远选 action 0
        return int(np.argmax(q_values + np.random.random(NUM_ACTIONS) * 1e-8))

    def get_action_values(self, action_idx: int) -> tuple:
        """根据动作索引返回 (linear_vel, angular_vel)。"""
        return ACTIONS[action_idx]

    # ── Q 值更新 ──────────────────────────────────────────────────────────────

    def update(
        self,
        state: tuple,
        action_idx: int,
        reward: float,
        next_state: tuple,
        done: bool,
    ):
        """标准 Q-Learning 更新公式。"""
        d, a = state
        nd, na = next_state

        current_q  = self.q_table[d, a, action_idx]
        target_q   = reward if done else reward + self.gamma * np.max(self.q_table[nd, na])
        self.q_table[d, a, action_idx] += self.alpha * (target_q - current_q)

    # ── Epsilon 衰减 ──────────────────────────────────────────────────────────

    def decay_epsilon(self):
        """每个 episode 结束后调用，衰减探索率。"""
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    # ── 保存 / 加载 ───────────────────────────────────────────────────────────

    def save(self, path: str):
        """保存 Q 表到文件。"""
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({'q_table': self.q_table, 'epsilon': self.epsilon}, f)

    def load(self, path: str):
        """从文件加载 Q 表。"""
        with open(path, 'rb') as f:
            data = pickle.load(f)
        self.q_table = data['q_table']
        self.epsilon = data['epsilon']
