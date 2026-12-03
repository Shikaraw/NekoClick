# -*- coding: utf-8 -*-
"""NekoClick 启动入口（源码运行 / PyInstaller 打包共用）。"""

from nekoclick.bootstrap import main

if __name__ == "__main__":
    raise SystemExit(main())
