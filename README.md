# 基于强化学习的 TurtleSim 自动追踪实现

> ps: 该项目为强化学习的入门案例，本人新手仅供参考学习，如有错误欢迎指正

---

## 项目简介

使用表格型 **Q-Learning** 算法训练 turtlesim 中的小乌龟自主导航到随机目标点，无需任何先验地图信息，完全通过与环境交互学习策略。

<img src="img/image.png" alt="turtlesim_rl" width="400"/>


---

## 项目结构

```
ws00_rl_turtle/
├── src/
│   ├── turtle_rl/                  # 强化学习核心包（ament_python）
│   │   └── turtle_rl/
│   │       ├── turtle_env.py       # ROS2 环境节点（reset / step / get_state）
│   │       ├── q_agent.py          # Q-Learning 智能体（Q 表、ε-greedy、更新）
│   │       └── train.py            # 训练主循环入口
│   └── turtlesim_bringup/          # 启动包（ament_cmake）
│       └── launch/
│           └── bringup.launch.py   # 一键启动 turtlesim + 训练节点
└── models/
    └── q_table.pkl                 # 训练保存的 Q 表（自动生成）
```

---

## 算法设计

### 状态空间（离散化）

| 维度 | 含义 | 离散区间 |
|------|------|---------|
| `distance_bin` | 乌龟到目标的距离 | 8 级（0.5 / 1.5 / 3.0 / 5.0 / 7.0 / 9.0 / 12.0） |
| `angle_bin` | 当前朝向与目标方向的夹角误差 | 8 级（−π ~ π 均匀分割） |

### 动作空间

笛卡尔积 `linear_vel × angular_vel`，共 **20 个离散动作**：

- `linear_vel` ∈ {0.0, 0.5, 1.0, 1.5} m/s
- `angular_vel` ∈ {−2.0, −1.0, 0.0, 1.0, 2.0} rad/s

### 奖励函数

| 事件 | 奖励 |
|------|------|
| 每步靠近目标 | `+距离减少量 × 2.0` |
| 每步远离目标 | `−距离增加量 × 2.0` |
| 角度对齐引导 | `+(1 − \|angle_error\| / π) × 0.05`（每步） |
| 步数惩罚 | `−0.05`（每步，促使尽快到达） |
| 到达目标（distance < 0.5） | `+20.0`（一次性） |
| 碰到边界 | `−20.0`（一次性，并终止本轮） |

### 超参数

| 参数 | 值 | 说明 |
|------|----|------|
| `alpha` | 0.1 | 学习率 |
| `gamma` | 0.95 | 折扣因子 |
| `epsilon` | 1.0 → 0.05 | 探索率（每轮 × 0.995 衰减） |
| `MAX_EPISODES` | 500 | 总训练轮数 |
| `MAX_STEPS` | 500 | 每轮最大步数 |

---

## 环境依赖

- ROS 2 Humble
- `turtlesim`
- `rclpy`、`geometry_msgs`、`std_srvs`
- Python 3 + `numpy`

---

## 快速开始

### 1. 构建

```bash
colcon build
source install/setup.bash
```

### 2. 一键启动（不方便看数据）

```bash
ros2 launch turtlesim_bringup bringup.launch.py
```

turtlesim 窗口启动后会自动拉起训练节点。

### 3. 分开启动(推荐)

```bash
# 终端 1
ros2 run turtlesim turtlesim_node

# 终端 2
ros2 run turtle_rl train
```

### 4. 中断与续训

训练过程中按 `Ctrl+C` 会**自动保存当前 Q 表**，下次启动时自动加载续训：

```
[INFO] 训练被中断，正在保存模型...
[INFO] 模型已保存。
```

---

## 训练监控

每轮结束打印：

```
Episode   42/ 500 | steps= 87 | reward=  12.34 | avg20=   8.56 | ε=0.810
```

| 字段 | 含义 |
|------|------|
| `steps` | 本轮实际步数（越少越好） |
| `reward` | 本轮累计奖励 |
| `avg20` | 最近 20 轮平均奖励（判断收敛用） |
| `ε` | 当前探索率（接近 0.05 时策略趋于稳定） |
