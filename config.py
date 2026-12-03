"""
AutoClick 共享配置模块
所有模块从本模块读取/修改配置，避免循环导入和变量作用域问题
"""

# 应用版本（更新日志见 CHANGELOG.md）
__version__ = "1.2.1"
APP_NAME = "NekoClick"

# 默认配置（恢复默认设置时使用）
DEFAULT_DELAYTIME = 1.00
DEFAULT_OPERATION_DELAY = 0.30
DEFAULT_MOVE_TIME = 0.20

# 获取鼠标位置时的静止判定时间（秒）
delaytime: float = DEFAULT_DELAYTIME

# 操作之间的延迟（秒）
operation_delay: float = DEFAULT_OPERATION_DELAY

# 鼠标移动持续时间（秒）
move_time: float = DEFAULT_MOVE_TIME
