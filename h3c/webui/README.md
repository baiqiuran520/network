# webui —— HCL 项目索引启动器（Web UI）

本目录专放图形化启动器，**唯一职责：索引本机所有 HCL 工程，点选即载入**。命令行、配置下发、验证等逻辑仍在 `../scripts/`。

```
webui/
├── hcl_launcher_ui.py    # 单文件 Web UI（HTML/CSS/JS 内联，纯标准库，无第三方依赖）
├── HCL-Launcher.bat      # 便携启动入口（%~dp0 自解析路径 + 解释器三级回退）
└── README.md
```

## 启动

| 方式 | 命令 |
| --- | --- |
| 双击（推荐） | `webui\HCL-Launcher.bat` |
| 命令行 | `python webui/hcl_launcher_ui.py` |
| 只起服务不起浏览器 | `python webui/hcl_launcher_ui.py --no-browser --port 18765` |
| 只验证命令不真启动 | `python webui/hcl_launcher_ui.py --dry-run` |
| 建桌面快捷方式 | `python webui/hcl_launcher_ui.py --install`（改桌面，需用户同意） |

## 路径与通用性

- 所有路径**运行时推导**，不写死盘符或用户名：
  - `HERE` = 本目录，`SKILL_ROOT` = 上一级，`SCRIPTS_DIR = SKILL_ROOT/scripts`
  - 依赖模块用 `sys.path` 动态加入，skill 整体搬到别的盘/目录仍可运行
  - `launcher_roots.json` 落在 skill 根目录，随 skill 一起移动
- 工程位置不要求在 skill 内：自动扫主工程目录 + 桌面/文档/下载/HCL/各盘符，也可在页面里添加任意根目录并持久化
- `HCL-Launcher.bat` 解释器回退顺序：`PATH 里的 python` → `py -3` → 本机记录的解释器路径

## 页面能力

- 全局索引所有 `.net` 工程，按真实路径去重，卡片编号即打开索引
- 顶部搜索框：按工程名/路径字母实时过滤，空格分隔多关键词 AND，`/` 聚焦、`Esc` 清空
- 卡片 hover 内侧青蓝渐变边框；左右三列主机性能面板（CPU/内存/磁盘/进程/句柄/TCP，3 秒刷新）
- 进场开机动画、作者信息
- 端点：`/`、`/open`、`/status`、`/sysinfo`、`/roots/add`、`/roots/remove`、`/quit`（GET 自动转发 POST）

## 边界

- 只负责"打开模拟器 + 载入工程"，**设备开机永远由用户手工完成**
- 仅监听 `127.0.0.1`，不对外网开放
