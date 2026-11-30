# h3c-skill

> 📦 所属仓库：[network 项目导航](../README.md) ｜ 同仓库其他项目：[锐捷数据通信（GNS3）](../ruijie/)

H3C Cloud Lab（HCL）实验自动化 Skill：发现环境、生成拓扑工程、创建普通权限启动脚本，在用户手工开机后通过 telnet / Xshell 批量配置与验证 Comware V7 设备。

## 当前能力

- 自动发现 HCL、VirtualBox、Xshell 等路径；
- 从 JSON 生成完整 HCL 工程（`.net` + `project.json` + `DeviceConfig/*.cfg`）；
- 工程生成并**个性化命名**后，**用户双击 bat 开 web-ui、手工点项目开启模拟器**（AI 默认不主动 launch，仅用户说“你帮我开”才用 `hcl_launch.py launch --net "<工程.net>" --yes`）；设备开机仍手工；
- **桌面统一入口（推荐，用户明确要求）**：`python webui/hcl_launcher_ui.py --install` 建桌面唯一快捷方式 `HCL-Launcher.bat`，双击后自动开浏览器网页 UI：
  - **全局索引所有 `.net` 工程**（主目录 + 桌面/文档/下载/HCL/各盘符 + 页面里添加的任意路径，持久化到 `launcher_roots.json`），按真实路径去重；
  - **项目搜索框**按工程名/路径字母实时过滤（大小写不敏感、空格分隔多关键词 AND、`/` 聚焦、`Esc` 清空），只隐藏卡片不重建，编号与打开索引始终对应；
  - 卡片紧凑网格 + **hover 内侧青蓝渐变彩色边框**；左右三列**真实主机性能面板**（CPU/内存/磁盘/进程/句柄/TCP，每 3 秒刷新）、进场开机动画、作者信息「白虬髯」；
  - 点选即自动载入工程（普通权限 + `--namepipe hclctrl`）；设备开机仍手工；
  - 旧的命令行版 `create-picker` / `create-shortcut` 保留作兼容；
- **已有默认规则的参数直接用默认、不逐项询问**：镜像同系列取最新（列表中第一个）、常规拓扑/协议参数按最简默认生成；只在用户要特定版本、无默认或真实冲突时才问；
- 探测端口对应的设备身份（sysname / 接口 / 类型），建立端口映射；
- 设备唤醒（多次回车 + Ctrl+C）与 `---- More ----` 自动翻页；
- 用户手工开机后，扫描 telnet 端口、批量下发 Comware 配置、保存并验证；
- 用 `display` / `ping` 自主校验配置，支持期望值自动判定 PASS/FAIL；
- 自动发现并打开 Xshell / SecureCRT / PuTTY / MobaXterm / WindTerm 等终端窗口（工具不限；HCL 实测为共享 CON 0，终端与 AI 会话双向同步可见）；
- **加载 Skill 后强制首句**：第一次响应即主动告知用户"开工前先指定工程落盘目录"，不等到生成拓扑时才问（见 `SKILL.md` 第零节）；
- **三条最高优先级铁律**：① 一切必须按照用户需求完成测试（逐条推导测试项、逐条给证据、FAIL 单列，不许挑着测或删项换全绿）；② shell 工具不绑定 Xshell，CRT/PuTTY/WindTerm/任意 telnet 都一样可用，没有 Xshell 不阻塞流程；③ 开工前先通读新 + 老需求并检测冲突，查出冲突问清再动手，严禁边做边发现（见 `SKILL.md` 第一章）；
- **完整工作流程录制 + 强制性清单**：`references/07-完整工作流程与强制性清单.md` 逐阶段（0~6）录制每一步，用四类标签区分「强制·AI自动 / 强制·纪律 / 强制·人工（设备开机）/ 需用户说明」，附强制总表、逐阶段命令与判定口诀；
- 内置 7 条极限准则：需求冲突双向分析、不明确项挂起统一询问、多路径/backup 倒换测试、需求逃逸防护、工程落盘位置强制前置确认（见 `references/05-极限准则与需求守护.md`）；
- **四个历史问题 + 七条后期能力**的「问题 → 解决方案 → 通用化落点」对照表已写进 `SKILL.md` 主提示词，加载即生效；
- **一键自检**：`python scripts/h3c_skill_check.py`，静态校验 + `verify.py judge()` 单测，路径自发现、任意目录可运行；
- **整包分发**：`python scripts/pack_skill.py` 把 skill（**Web UI 已内嵌**：单文件内联 HTML/CSS/JS，无外部资源、无第三方库）打成 `dist/h3c-skill-<版本>.zip`，打包后自校验 17 个关键文件；解压后双击 `webui\HCL-Launcher.bat` 即可开 UI，无需 `pip install`；
- **内置 RS 知识库**：由 183 份资料（dengfm 实验库 99 + 本地尚文实验手册 54 + NE/SE/IE-RS+ 官方教材 30）蒸馏成 8 个分卷，按主题检索实验命令、协议理论、排障方法（见 `references/06-RS知识库.md`）；
- **实战排错留档**：后续工作每遇一次排错，在 `troubleshooting/` 下按技术点单独写一份 md（如静态路由排错 → `troubleshooting/静态路由.md`），模板 `troubleshooting/_TEMPLATE.md`，只记录真实发生的现象/排查/根因/修复/验证证据（见 `SKILL.md` 硬规则 13）。

**设备开机一律由用户手工完成。** AI 自动做的是"打开模拟器 + 载入工程"，不碰设备开机——Skill 不提供、不承诺、不尝试任何设备自动开机。

`deploy.py` 会自动进入系统视图，因此 `lab_config.json` 的 `configs` / `acl_stage` 数组中不要再写 `system-view`。HCL 里名为 PC 的节点通常是 MSR 路由器模拟，也有 `system-view`，不要当成无系统终端跳过。

## 快速开始

```bash
cd scripts

# 0) 先询问用户工程保存在哪个磁盘/目录，回显确认后再继续（强制）
#    例：D:\hcl_labs\ospf

# 1) 发现路径
python hcl_doctor.py --json

# 2) 生成拓扑工程到用户指定目录（保留 topo.json / lab_config.json）
python topo_gen.py generate --topo topo.json --projects-dir "<用户指定目录>"

# 3) 用户双击 bat 开 web-ui → 手工点项目开启模拟器（AI 默认不代开）
#    AI 可用 tasklist 协助核对进程；仅用户说“你帮我开”时才：
# python hcl_launch.py launch --net "<用户指定目录>/<工程名>.net" --yes

# 4) 可选：桌面唯一快捷方式（网页 UI，全局索引所有工程），确认后创建
python webui/hcl_launcher_ui.py --install  # 建桌面 HCL-Launcher.bat
# 用户双击它 -> 浏览器列工程 -> 点选即载入；兼容旧的命令行版：
# python hcl_launch.py create-picker --confirm CREATE

# 5) 用户手工开机后，定位端口（实测 30001+）
netstat -ano -p tcp | findstr LISTENING | findstr <SimwareClient_PID>
python connect.py scan --host 127.0.0.1 --start 30001 --end 30030
python probe_devices.py --host 127.0.0.1 --ports 30001,30002,30003

# 6) 填写 lab_config.json 后批量配置、验证、校验后备份
python deploy.py --dry-run --config lab_config.json
python deploy.py --config lab_config.json
python verify.py --config lab_config.json
python backup_config.py --config lab_config.json   # 校验后按规范命名备份
```

## 实测要点

- HCL 5.10 把设备 telnet 映射到 **30001、30002...**，每次启动需重新确认端口到设备名的映射。
- 首次开机的设备常卡在自动配置向导；`connect.py` 已内置“回车 + Ctrl+C + 回车”唤醒。
- S5820V2 交换机 0 号口是管理口（不能划 VLAN），`topo_gen.py` 已自动跳过，业务口从 `GE1/0/1` 起。
- 镜像版本通用化：`topo_gen.py` 从本机 HCL 动态发现镜像，同型号系列内默认取最新（R>A），用户显式 `version` 优先，跨系列冲突默认报错问用户（放行设 `version_conflict_ok=true`）；命令层只写华三（见 `03` 第 3.1 节）。
- MSR36-20 子接口不支持 `dhcp select interface`；单臂路由用全局地址池 + `dhcp select server`。
- SVI / Vlanif / Vlan-interface 是同一东西；遇“网关在 R1 且用 SVI”先在 R1 试 `interface Vlan-interface`，只有实测不支持才询问用户是否换方案，禁止擅自改单臂子接口还称“已按 SVI”（见 `04` 第 8 节、`05` 第 6 节）。

## 目录

```text
h3c-skill/
├── SKILL.md
├── README.md
├── THIRD_PARTY_NOTICE.md
├── launcher_roots.json            # UI 启动器持久化的自定义搜索路径（随 skill 移动）
├── webui/                          # ★Web UI 专栏：项目索引启动器（独立目录）
│   ├── hcl_launcher_ui.py         # 单文件 Web UI：全局索引所有工程 + 搜索 + 性能面板 + 点选即载入
│   ├── HCL-Launcher.bat           # 便携启动入口：%~dp0 自解析 + 解释器三级回退，双击即开 UI
│   └── README.md                  # Web UI 目录说明 / 端点 / 通用性约定
├── scripts/
│   ├── hcl_doctor.py             # 路径发现
│   ├── hcl_common.py             # 公共发现逻辑（webui 依赖）
│   ├── hcl_launch.py             # 命令展示 + 启动器创建（create-picker / create-shortcut）
│   ├── hcl_picker.py             # 统一启动器后端：列工程、编号菜单、按选择载入（webui 依赖）
│   ├── pack_skill.py             # ★整包打包器：dist/h3c-skill-<版本>.zip，含 Web UI，打包后自校验
│   ├── topo_gen.py               # HCL 工程生成
│   ├── connect.py                # telnet 扫描、设备唤醒与执行
│   ├── probe_devices.py          # 端口对应设备探测
│   ├── deploy.py                 # 批量配置下发
│   ├── config_runner.py          # 按计划逐条下发并打印回显
│   ├── verify.py                 # display 验证（支持 expect 自动判定）
│   ├── backup_config.py          # 校验后按规范命名备份（设备名配置文件-YYYYMM-HHMMSS.backup.cfg）
│   ├── h3c_skill_check.py        # 一键自检：静态校验 + judge() 单测（路径自发现）
│   ├── terminals.py              # Xshell/CRT/PuTTY 等终端发现/打开
│   ├── hcl_xshell_keepalive.py   # 后台常驻持有 Xshell 会话（防被回收）
│   ├── hcl_xshell_console.bat    # 登录自启：自动打开两个设备 Telnet 标签
│   ├── topo.example.json
│   ├── lab_config.example.json
│   └── lab_config.dhcp_ospf.example.json  # 实测通过的 VLAN+DHCP+OSPF 完整示例
└── references/
    ├── 01-工作流与能力边界.md
    ├── 02-路径发现与快捷方式.md
    ├── 03-拓扑工程格式.md
    ├── 04-Telnet与配置下发.md
    ├── 05-极限准则与需求守护.md   # 7 条准则 / 需求冲突 / 逃逸归因
    ├── 06-RS知识库.md             # 知识库总索引 / 主题检索 / 命令速查 / 缺陷清单
    ├── 07-完整工作流程与强制性清单.md  # ★逐阶段录制 + 四类标签（强制自动/纪律/人工/需用户说明）
    └── knowledge/                 # 8 个蒸馏分卷（183 份资料）
        ├── 01_dengfm_基础.md       # dengfm 014-033
        ├── 02_dengfm_路由进阶.md   # dengfm 034-056
        ├── 03_dengfm_交换进阶.md   # dengfm 057-078
        ├── 04_dengfm_专家.md       # dengfm 079-091
        ├── 05_本地实验手册.md      # 尚文网络 54 份
        ├── 06_PDF_NE理论.md        # NE-RS+ 9 篇教材
        ├── 07_PDF_SE理论.md        # SE-RS+ 15 篇教材
        └── 08_PDF_IE理论.md        # IE-RS+ 6 篇教材 + 分层排障
└── troubleshooting/               # 实战排错记录（一个技术点一份 md）
    └── _TEMPLATE.md               # 排错文档模板；如 静态路由.md / OSPF.md / VRRP.md
```

安装时把整个 `h3c-skill` 目录放到 `~/.workbuddy/skills/` 或项目的 `.workbuddy/skills/` 即可。

## 打包与分发

Web UI 独立成 `webui/` 专栏目录，是**单文件内联**实现：HTML / CSS / JS 全部写在 `webui/hcl_launcher_ui.py` 里，运行时自动把 `../scripts` 加入 `sys.path` 去 import `hcl_common.py`、`hcl_picker.py`，不含外部图片/样式/脚本，也不依赖任何第三方库——所以 skill 目录本身就是一个可运行包。

```bash
cd h3c-skill
python scripts/pack_skill.py          # → dist/h3c-skill-v1.1.zip
python scripts/pack_skill.py --list   # 只列清单不打包
python scripts/pack_skill.py --out D:/share/h3c-skill.zip
```

- **不进包**：`__pycache__/`、`backups/`、`deploy_logs/`、`dist/`、`*.pyc` / `*.zip` / `*.log`（运行时产物）
- **打包后自校验**：`SKILL.md`、`README.md`、UI 三件套（`hcl_launcher_ui.py` + `hcl_common.py` + `hcl_picker.py`）、`HCL-Launcher.bat`、`pack_skill.py`、`deploy/connect/verify/backup_config`、`references/06` + 知识库首卷，共 17 项；缺任一项直接 `exit 2`
- **给别人用**：解压 → 双击 `webui\HCL-Launcher.bat` → 浏览器开 UI → 点项目载入；设备开机仍需手工（这条边界不因分发而放宽）

`HCL-Launcher.bat` 用 `%~dp0` 自解析路径，解释器按 `PATH python` → `py -3` → 本机记录路径三级回退，因此 skill 移动到别的盘/目录也能直接跑；桌面那个 `HCL-Launcher.bat` 只是 `call` 转发到它，逻辑只有一份。
