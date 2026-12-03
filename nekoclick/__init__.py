"""NekoClick —— 轻量级自动鼠标点击器。

包结构：
- :mod:`nekoclick.core`：计划模型、文本格式、鼠标后端、执行器；
- :mod:`nekoclick.updater`：多源自动更新（GitHub API + 镜像）；
- :mod:`nekoclick.ui`：tkinter 界面。
"""

from .version import APP_NAME, GITHUB_REPO, __version__

__all__ = ["APP_NAME", "GITHUB_REPO", "__version__"]
