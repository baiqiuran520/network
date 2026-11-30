---
name: h3c-skill
description: 通过脚本化生成 H3C Cloud Lab（HCL）工程拓扑、自动发现本机 HCL/VirtualBox/Xshell 路径、在用户明确确认后创建携带 --namepipe hclctrl 参数的普通权限启动脚本，并在用户手工开启设备后通过 telnet/Xshell 批量完成 H3C Comware 配置、验证与排障；内置由 183 份 RS 资料（dengfm 实验库 99 + 本地实验手册 54 + NE/SE/IE-RS+ 官方教材 30）蒸馏而成的路由交换知识库，可按主题检索实验命令、理论机制、排障方法。当用户要创建 HCL 拓扑、打开 HCL 工程、连接 HCL 设备、下发华三 Comware 配置、做 display/ping/tracert 验证，或查 H3C 路由交换协议原理/配置/排障时使用。
author: WorkBuddy
license: Attribution-NonCommercial (署名-非商业性使用；禁止商用；二创须保留原作者署名，详见 THIRD_PARTY_NOTICE.md)
version: v1.1
agent_created: true
---

# H3C / HCL 模拟器自动化 Skill

本 Skill 把 HCL 实验拆成两个可控层次：

1. **模拟器外层自动化**：自动生成 HCL 工程文件、自动发现程序路径、**AI 直接自动启动模拟器并以普通权限载入工程**（不再让用户手工双击、也不再询问是否启动）。
2. **设备内层自动化**：用户手工开机后，AI 通过 telnet / Xshell 对 Comware V7 设备批量配置、验证和排障。

**明确边界**：设备的开机一律由用户手工完成。AI 自动做的是"打开模拟器 + 载入工程"，**不碰设备开机**——AI 不提供、不承诺、不尝试任何形式的设备自动开机。

---

## 零、加载 Skill 后的强制首句（先于一切）

> 用户明确要求：**凡加载本 Skill，AI 必须在第一次响应中强制、主动告知用户下面这条规则**，不等到要生成拓扑时才提。这与用户这条消息问什么无关，也不因“看起来还没到那一步”而省略。

**必须告知的话术（原样或等价表述）**：

> 提醒：开工前你需要先告诉我——本次 HCL 工程要保存在哪个磁盘的哪个完整文件夹（例如 `D:\hcl_labs\ospf`）。我会把 `.net`、`project.json`、`DeviceConfig/*.cfg`、`topo.json`、`lab_config.json` 全部保留在那里，不会自动清理。在你确认路径之前，我不会生成任何工程、也不会创建任何启动脚本。设备开机始终由你手工完成。

- 这是**加载后的第一个动作**，优先于回答当前问题、优先于任何其他说明。
- 若用户本次会话中已给过路径，可简化为“沿用你已确认的目录 `<路径>`，对吗？”，但仍需明确回显确认。
- 对应执行规则见硬规则 9 / 准则 5 / 阶段 0：**先问后建、路径回显确认、拓扑源文件保留**。

---

## 一、必须遵守的硬规则

### 铁律（最高优先级，覆盖以下所有规则与效率考量）

> 用户明确要求：以下两条为**铁律**，任何情况下不得打折，不得因“差不多跑通了”而绕过。

**铁律 1 · 一切必须按照用户需求完成测试**

- 测试计划从用户需求**逐条推导**：用户点名的每一项（拓扑、协议、参数、验证动作、预期结果）都必须有对应测试项并**实际执行**，附上 `display` / `ping` 回显证据。
- 不许“挑着测”：不能只测容易的、只测默认项，也不能用“功能等价”替代用户指定的测试项；用户没点名但影响需求成立的关键项要主动补测。
- 结果逐条对应需求编号：每条写清“对应需求 → 测试命令 → 回显证据 → PASS/FAIL”。FAIL 项不得写成“已完成”，必须单列并给出下一步。
- 需求变更或发现冲突时按准则 2/4 挂起并统一询问，**不得自行删减测试项来换取“全绿”**。

**铁律 2 · shell 工具不绑定 Xshell，用户手上有什么就用什么**

- Xshell 只是可选的观摩工具，**不是必需前提**。SecureCRT、MobaXterm、PuTTY、WindTerm、FinalShell、Tabby 以及系统自带 telnet 客户端一律等价可用。
- 自动发现时列出本机实际存在的工具；用户用哪个就开哪个，**没有 Xshell 不算异常、不阻塞任何流程**。
- 一个终端都没发现、或用户想用别的工具时，直接给出通用 `telnet <host> <port>` 命令清单，用户手工连接即可。
- 打开任何终端窗口前必须先征得用户同意（`--yes`）；配置命令始终走独立 telnet 通道，不依赖也不敲进某个特定厂商的终端窗口。

**铁律 3 · 开工前先通读全部需求（新 + 老）并检测冲突，再动手**

> 用户明确要求：后续工作中新需求可能与老需求冲突，必须先通读一遍需求、查出冲突，然后再做。

- **通读范围（新 + 老，缺一不可）**：
  - 新需求：用户本次消息里的全部要求，逐条拆开，不漏项；
  - 老需求：本会话此前的明确要求、项目工作记忆（`h3c/.workbuddy/memory/`）与本 Skill 已固化的铁律/准则/硬规则、当前工程已有的 `topo.json` / `lab_config.json` 与既有约定。
- **先通读后动手**：在生成拓扑、改工程、下发任何配置之前，先把通读结果编号成需求清单（R1/R2…），逐条比对“新需求之间”“新需求 vs 老需求”是否矛盾；术语先做跨厂商映射核对（SVI=Vlanif=Vlan-interface，见 `06` 第 4 节），避免制造假冲突。
- **冲突先挂起、问清再开工**：发现冲突立即停止推进相关项，按准则 2/4 记入待确认清单并统一问用户；不得擅自取舍、不得“先按我理解的做”。无冲突也要把需求清单 + “当前无冲突”结论回显给用户，然后才进入阶段 1。
- **严禁边做边发现冲突**：冲突检测必须在任何写操作（生成 `.net`、改 `lab_config.json`、下发命令）之前完成；不是把这一步塞进收尾检查里补做。

---

1. **先发现路径，不硬编码路径**  
   开工先运行 `python scripts/hcl_doctor.py --json`，以发现的 `SimwareClient.exe`、`VBoxManage.exe`、终端工具和 `Projects` 目录为准。
2. **拓扑用文件生成，不用截图点击**  
   根据用户需求生成拓扑 JSON，再用 `scripts/topo_gen.py` 生成完整 HCL 工程（`.net` + `project.json` + `DeviceConfig/*.cfg`）。不要模拟鼠标拖拽。
3. **创建启动脚本前必须强制询问用户**  
   默认用**一个统一启动器**（双击后选择工程，见阶段 2）：先运行 `python scripts/hcl_launch.py create-picker`，把计划（发现的 exe / 工程目录 / 工程列表 / python）原样展示给用户。只有用户明确同意后，才允许运行 `create-picker --confirm CREATE`。  
   若用户明确要单工程专用启动器，才用 `plan --net "<工程.net>"`，把包含 `--namepipe hclctrl "工程路径.net"` 的命令展示给用户，同意后运行 `create-shortcut --confirm CREATE`。不要在未确认时创建任何快捷方式或启动脚本。
4. **启动脚本必须是普通权限**  
   告知用户不要勾选“以管理员身份运行”，保持 HCL 与 agent 处于相同 Windows 完整性级别。

4.1. **打开模拟器载入工程：由用户手工点 web-ui 启动（用户 2026-11-30 新要求，覆盖旧自动启动）**  
工程生成并命名后，AI **默认不再主动 launch**；改为告知用户：双击桌面 `HCL-Launcher.bat` 打开 web-ui → 在页面里**手工点击对应项目**的「打开工程」→ 模拟器载入。AI 告知项目在页面的名称/序号，方便用户找到。这是**打开模拟器/载入工程**，不是设备开机——设备开机仍全部手工（硬规则 5）。

- **仅当用户明确说“你帮我开”时**，才运行 `python scripts/hcl_launch.py launch --net "<工程.net>" --yes`（普通权限）；默认不主动调用。
- **启动后必须校验存活，不能只看 `Submitted launch request`**：等 5–10 秒后用 `tasklist` 核对 SimwareClient 进程仍在、端口有推进。若进程几秒后消失或设备端口不出现，判定启动失败，如实报 FAIL，**禁止说“已打开”**。
- **GUI 窗口前提（实测）**：从 agent 会话启动的 HCL 进程虽能载入工程，但 **GUI 主窗口无法常驻**，用户看不到界面也无法手工开机。因此默认改由用户双击 `HCL-Launcher.bat` 从桌面会话启动（能常驻、可手工点）。若启动失败如实报 FAIL，请用户手工双击打开，不得伪装成功或反复重试。`WinError 10061 连 16500` 是正常启动日志非故障。详见 `troubleshooting/HCL自动启动失败.md`。
- 区分清楚：硬规则 3 的“必须询问”针对**创建桌面快捷方式/启动脚本**（改桌面）；用户手工点 web-ui 不改桌面。
- **桌面图形入口（用户最新要求）**：`webui/hcl_launcher_ui.py --install` 建桌面唯一快捷方式 `HCL-Launcher.bat`，双击开网页 UI、全局索引所有工程、点选即载入（阶段 2 详述）。

1. **设备开机一律手工完成**  
   启动脚本只负责载入工程。用户手工把设备开机并确认后，AI 才能接管 telnet 配置。AI 不得声称自己启动了设备，也不得尝试任何自动开机手段。
2. **端口映射必须重新扫描确认**  
   HCL 5.10 实测把设备 telnet 映射到 **30001、30002、30003...**，旧版本可能用 2000 段。优先用 `netstat` 按 `SimwareClient.exe` 的 PID 定位监听端口，再用 `probe_devices.py` 探测每台设备的 sysname 和接口，把“端口 → 设备名”交给用户确认。不要硬编码端口。
3. **终端工具泛化 + 自动打开全程展示（铁律 2；用户 2026-11-30 新要求）**  
   自动发现 Xshell / SecureCRT / MobaXterm / PuTTY / WindTerm 等终端后，**直接自动打开**用于把 ⑤ 的工作流全过程展示给用户，**不再逐次征问**（覆盖旧“先问再开”）。没有可用终端时给出通用 `telnet <host> <port>` 命令清单，不阻塞。AI 配置仍走 socket 直连设备 Telnet，不依赖某个终端；HCL 端口共享 `CON 0`，终端窗口与 AI 会话双向同步（2026-11-30 实测），不能再说“终端窗口看不到 AI 命令”。
4. **连接设备必须先唤醒**  
   HCL 新开机设备常停在自动配置向导，直接敲命令无反应。`connect.py` 的 `open()` 已内置“多次回车 + Ctrl+C + 回车”唤醒；`cmd()` 内置 `---- More ----` 自动按空格翻页。遇到整台设备命令都报 `Unrecognized` 且提示符仍为 `<H3C>`，先按此唤醒，再在命令列表首条显式加 `system-view`。
5. **开工前必须先问工程落盘位置，并保留拓扑文件（准则 5）**  
   加载 Skill 后第一次响应即按第零节**强制告知**用户需先指定目录；生成任何 `.net` 之前，先询问并回显确认用户指定的磁盘与完整目录，用 `--projects-dir "<用户目录>"` 落盘；`topo.json` / `lab_config.json` 必须随工程保留，不得生成后删除。
6. **需求冲突先挂起，收尾统一问（准则 2、4；铁律 3）**  
   开工前按铁律 3 **先通读新 + 老需求做第一次冲突检测**，确认无冲突（或冲突已由用户裁决）后才动手；配置前、配置后再各做一次独立冲突分析。术语先跨厂商映射核对（SVI=Vlanif=Vlan-interface，见 `04` 第 8 节）。方向不明/参数缺失/技术冲突时记入待确认清单，不猜、不擅自换方案，收尾时一次性汇总询问。
7. **配置后用 display 自主校验，禁止需求逃逸（准则 1、6）**  
   每项配置都要有 `display` / `ping` 回显证据，含“网关形态”逐字核对。锁定项（用户明确指定的技术形态）不得擅自替换；功能等价不等于需求满足，实际用什么就如实写什么。
8. **设备型号与镜像通用化：默认最新、用户指定优先、冲突问用户**  
   `topo_gen.py` 从本机 HCL 动态发现镜像版本，在型号所属系列内默认取最新（版本号大 + Release 优先）；用户显式指定 `version` 优先，跨系列冲突默认报错并停下问用户（需放行则设 `version_conflict_ok=true`）。命令层只写华三 Comware，不做跨厂商映射。详见 `references/03-拓扑工程格式.md` 第 3.1 节。

12.1. **有默认规则的参数直接用默认，不逐项反复询问（用户明确要求）**  
用户已定下通用规则的参数，AI **直接按规则执行，不逐个弹问用户**：  
\- **镜像版本**：同系列内默认取最新（即列表第一个），除非用户点名要某特定实验的特定版本，否则不问；  
\- **设备型号/拓扑形态、IP/协议常规参数**：用户说“测试两台设备配 OSPF”这类常规需求时，按最简默认（两台同型号、直连、Area 0、最简 IP 规划）直接生成，不逐项确认；只有用户要特殊拓扑/特殊参数时才问。  
\- **仍需问的只有三类**：① 工程落盘目录（准则 5，首次强制）；② 用户显式要求特定镜像/版本/拓扑；③ 铁律 3 检测出的真实冲突。  
\- 判断标准：**能用已固化规则推出唯一默认值的，就不问**；把“给默认值让用户确认”当成默认行为是错的，那是不该有的反复询问。

1. **排错必须留档且记录要细：一个技术点一份 md 文档（用户明确要求）**  
   后续实际工作中每遇到一次排错，必须在 **skill 根目录**（即本 Skill 所在目录，随 Skill 整体搬迁、换环境也适用）下的 `troubleshooting/` 中为**该技术点单独建/更新一个 md 文档**，文件名即技术点名（如静态路由排错 → `troubleshooting/静态路由.md`，OSPF 排错 → `troubleshooting/OSPF.md`）。**路径一律相对 skill 根目录，不写死任何个人绝对路径**（如 `C:\Users\...`）——通用环境里 skill 在哪个目录，排错文档就落在那个目录的 `troubleshooting/` 下。按 `troubleshooting/_TEMPLATE.md` 记录，**必须写清三件事**：**为什么会错**（根因挖到机制层，不是表象）、**怎么发现的**（哪条 `display`/`ping` 的哪行回显暴露的问题、逐层排除了什么）、**如何解决的**（改了什么命令、为什么这样改），另附现象原样回显、预防回写、关联需求编号。**不臆造现象、不编造回显**，只写真实发生过的排错。此目录与 `references/knowledge/` 的教材理论排障（如 `08_PDF_IE理论.md`）分开：前者是实战踩坑记录，后者是预置理论。

> 上述准则 1~7 的完整定义见 `references/05-极限准则与需求守护.md`，为强制行为准则，优先级高于“把实验跑通”。

### 历史问题与解决方案对照表（四个历史问题 + 七条后期能力，全部已通用化）

> 本表把用户复盘的历史问题与后期能力要求逐条落到提示词规则与脚本，**加载本 Skill 即生效**。准则全文见 `references/05-极限准则与需求守护.md`；禁止以“实验跑通”为由绕过任何一条。

**四个历史问题 → 解决方案 → 通用化落点**

| # | 历史问题（原始痛点）                                        | 解决方案                                                                           | 通用化落点                                             |
| - | ------------------------------------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------- |
| 1 | agent 靠截图识别 + 模拟人工点击操作 HCL，稳定性差                   | 改为脚本 + 工程文件对接；由 agent 生成 `.net` 拓扑并导入 HCL                                      | 硬规则 2；`scripts/topo_gen.py`；禁止以截图点击为主路径           |
| 2 | 控制通道对接失败：HCL 以管理员权限启动、agent 普通权限，完整性级别不一致         | 普通权限启动器 + `--namepipe hclctrl`；明确 HCL 并非必须管理员运行                                | 硬规则 3/4；`hcl_launch.py create-picker`；不提权、不改完整性级别 |
| 3 | 设备自动开机：普通权限后 namepipe 可用，但 `startAll` 无稳定回显、命令不可靠 | 彻底删除自动开机，设备开机全部手工；开机后 agent 用 Telnet 配置与验证                                     | 硬规则 5 + 边界声明；不存在任何开机脚本，禁止声称已开机                    |
| 4 | AI 接入模拟器后无法像人一样直接按 Ctrl+C，需人工提示干预                 | 连接层内置唤醒：`connect.py open()` 多次回车 + Ctrl+C + 回车；`cmd()` 遇 `---- More ----` 自动空格 | 硬规则 8；无需人工干预即可越过自动配置向导                            |

**七条后期能力 → 解决方案 → 通用化落点**

| #  | 能力要求（原文要点）                            | 解决方案                                                                      | 通用化落点                                |
| -- | ------------------------------------- | ------------------------------------------------------------------------- | ------------------------------------ |
| 1  | AI 自主校验配置，多使用 `display` 查看            | 准则 1：配置→校验配对表 + `verify.py` 的 `expect` 自动判 PASS/FAIL 并留档                  | 硬规则 11；阶段 6；`display`/`ping` 回显为唯一证据 |
| 2  | 配置前后自主分析需求冲突                          | 准则 2：需求追踪矩阵，配置前、配置后各做一次独立冲突分析                                             | 硬规则 10；阶段 1 与阶段 6 双查                 |
| 3  | 多路径/备用路径场景做 backup 测试调整               | 准则 3：ECMP/VRRP/MSTP/聚合备份逐条查 + `shutdown` 倒换测试（先征得同意）                      | 阶段 6「多路径/backup 测试」段                 |
| 4  | 方向不明确时把问题留下，最后统一询问                    | 准则 4：待确认清单 Q1/Q2，不猜、不中途打断，收尾一次性汇总                                         | 硬规则 10；阶段 6「待确认汇总」段                  |
| 5  | 拓扑文件保留，开工强制问用户留在哪个磁盘/文件夹              | 准则 5：生成 `.net` 前先问并回显绝对路径，保留 `topo.json`/`lab_config.json`                | 硬规则 9；阶段 0 强制前置提醒                    |
| 6  | 需求逃逸问题需深度分析为什么                        | 准则 6：六层根因 + 六条防护；锁定项不得擅改，形态用 `display current-configuration` 逐字核对         | 硬规则 11；`references/05` 第 6 节         |
| 7  | shell 连接工具随便选（Xshell / CRT / PuTTY 等） | 准则 7：工具泛化，自动发现多种终端；未发现则给通用 `telnet` 命令清单，工具仅作观摩                           | 硬规则 7；能力边界表；阶段 4                     |
| 8  | 新需求与老需求可能冲突，先通读一遍需求再动手                | 铁律 3：开工前通读“本次新需求 + 会话历史/记忆/既有约定”全部需求，编号成清单、逐条查冲突，问清再开工；禁止边做边发现            | 铁律 3；硬规则 10；准则 2 第 0 步；阶段 0 前置       |
| 9  | 让用户自己掌控开模拟器（2026-11-30 调整）            | 工程建好并命名后，通知用户双击 bat 开 web-ui、手工点项目开模拟器；AI 默认不主动 launch，仅用户说“你帮我开”才 launch | 硬规则 4.1；阶段 2；`hcl_launcher_ui.py`    |
| 10 | 已定默认规则的参数不要反复问（镜像取第一个等）               | 能用已固化规则推出唯一默认值的直接执行，只在用户要特定版本/无默认/真冲突时才问                                  | 硬规则 12.1；硬规则 12                      |

**通用化总纪律**（贯穿上述全部）：命令层只写华三 Comware；设备型号/镜像由本机 HCL 动态发现，同系列默认取最新、用户显式指定优先、跨系列冲突停下问用户（硬规则 12）；**能用已固化规则推出唯一默认值的参数直接执行、不逐项询问**（硬规则 12.1）；工程生成并命名后由**用户手工点 web-ui** 开模拟器、AI 默认不主动 launch（硬规则 4.1）；端口每次重新扫描（实测 30001+）不硬编码；不打包、设备开机全手工。

---

## 二、当前能力边界

| 能力                              | 状态       | 说明                                                                           |
| ------------------------------- | -------- | ---------------------------------------------------------------------------- |
| 自动发现 HCL / VBox / Xshell 路径     | 可用       | `hcl_doctor.py` / `terminals.py`                                             |
| 自动生成 HCL 拓扑工程                   | 可用       | `topo_gen.py` 写 `.net`、`project.json`、`.cfg`                                 |
| 打开 HCL 工程（启动模拟器）                | 可用       | 用户双击 bat 开 web-ui、手工点项目启动并载入 `.net`（硬规则 4.1）；AI 默认不代开，设备开机仍手工                |
| 桌面统一启动器（网页 UI）                  | 可用       | `hcl_launcher_ui.py --install` 建唯一快捷方式，双击开网页、全局索引所有工程、搜索框按工程名/路径字母实时过滤、点选即载入 |
| 创建统一启动器（选工程）                    | 可用       | `hcl_launch.py create-picker`，一个启动器列出所有工程供选择，推荐                              |
| 创建带 `--namepipe hclctrl` 的启动脚本  | 可用       | `create-shortcut` 单工程专用；需用户明确同意后创建，普通权限                                      |
| **设备开机**                        | **全部手工** | 用户手工开机，AI 不涉及、不尝试自动开机                                                        |
| 端口发现与设备识别                       | 可用       | `connect.py scan` + `probe_devices.py`（netstat 定位 30001+）                    |
| 设备唤醒与分页处理                       | 可用       | `connect.py open()` / `cmd()` 内置                                             |
| 设备开机后 telnet 配置                 | 可用       | `connect.py` / `deploy.py`，含备份与 `save force`                                 |
| Xshell / CRT / PuTTY 等终端批量打开窗口  | 可用       | `terminals.py`，工具泛化，仅用于观摩                                                    |
| 配置验证与排障                         | 可用       | `verify.py` + Comware `display` / `ping`，支持 `expect` 自动判 PASS/FAIL           |
| **RS 知识库检索**（实验命令/理论/排障）        | **可用**   | `references/06-RS知识库.md` 总索引 + `knowledge/` 8 分卷，183 份资料蒸馏                   |
| **实战排错留档**（一个技术点一份 md）          | **强制**   | `troubleshooting/<技术点>.md`，模板 `troubleshooting/_TEMPLATE.md`，硬规则 13          |
| 需求冲突分析 / 需求逃逸防护                 | 强制准则     | `references/05-极限准则与需求守护.md`                                                 |
| **Skill 一键自检**（静态校验 + judge 单测） | 可用       | `scripts/h3c_skill_check.py`，路径自发现、任意目录可运行                                   |

---

## 三、标准工作流

### 3.0　用户主线六步（对外流程 · 用户 2026-11-30 定稿）

> 这是对用户展示的六步主线；细节挂在后续阶段。四类标签见 3.1。

| 步 | 做什么                                                                                               | 强制性                            |
| - | ------------------------------------------------------------------------------------------------- | ------------------------------ |
| ① | AI 读完本 Skill 描述即知晓功能能力（见第二章能力边界表）                                                                 | —                              |
| ② | 询问前置条件：H3C 项目**默认存放路径 / 是否后期自己指定**；并告知需建一个 `bat` 连接 **web-ui**，说明 web-ui 用于**展示当前环境项目 + 自启动项目连接** | 【需用户说明】路径；【需用户说明】建 bat（改桌面需同意） |
| ③ | 若要建项目：询问是否**个性化命名**；命名后通知用户：双击 `bat` 连 web-ui → **手工点项目开启模拟器**                                    | 【需用户说明】命名；【强制·人工】点开模拟器         |
| ④ | 开模拟器后告知用户**自己手工开机设备**，开机完成告诉 AI                                                                   | 【强制·人工】开机                      |
| ⑤ | AI 收到开机确认后自动化：**自动对接 shell 工具、把工作流完全展示**给你，并预告后面有 `display` 校验                                    | 【强制·自动】对接+展示+预告                |
| ⑥ | 配置与路径校验完成后，告知**配置完成**，再按 `设备名配置文件-YYYYMM-HHMMSS.backup.cfg` 备份当前配置                                | 【强制·自动】校验+备份                   |


### 3.1　强制性总纲（哪些强制、哪些需用户说明）

> 完整逐步骤录制与依据见 `references/07-完整工作流程与强制性清单.md`。这里只给一眼可查的总纲。

**四类标签**：`【强制·自动】` AI 必须自己做、不打折；`【强制·纪律】` 红线/禁止项；`【强制·人工】` 只能用户做；`【需用户说明】` AI 必须停下问。

| 阶段     | 强制·自动（AI 做）                                            | 强制·人工（用户做）          | 需用户说明/同意（AI 问）                    |
| ------ | ------------------------------------------------------ | ------------------- | --------------------------------- |
| 0 环境发现 | 强制首句告知、需求通读查冲突、`hcl_doctor` 发现路径                       | —                   | **工程落盘目录（首次强制问 + 回显）**            |
| 1 拓扑生成 | 查知识库、冲突分析、`topo_gen` 生成、镜像取最新不逐项问                      | —                   | **项目是否个性化命名（D10）**、特定版本/跨系列冲突（D4） |
| 2 启动载入 | 告知 web-ui 用法、协助核对进程                                    | **手工点 web-ui 开模拟器** | 创建桌面快捷方式 / UI `--install`（D2）     |
| 3 开机   | —                                                      | **设备开机**            | 用户确认开机完成（C2）                      |
| 4 端口映射 | 重扫端口、`probe_devices` 识别、**自动打开 shell 全程展示**            | —                   | 映射判断不了（D7）                        |
| 5 批量配置 | dry-run、下发、**默认追踪基线**、`save force`、配置后复检               | —                   | 无（常规参数按默认直接做）                     |
| 6 验证交付 | display 取证、**协议面展开+通信测试**、FAIL 单列、排错留档、**校验后备份**、交付前自检 | —                   | 倒换测试改状态（D8）、待确认汇总（D6）             |

**判定口诀**：只有四类才问（落盘目录、建桌面入口、开终端窗口、真冲突/特殊参数）；其余能用固化规则推出唯一默认值的**直接做、不逐项问**。设备开机永远用户手工。跑不通如实报 FAIL，禁止包装成“已完成”。

### 阶段 0　环境发现

**开工第一步：需求通读与冲突检测（铁律 3，先于任何写操作）**

在做任何发现/生成/下发动作之前，先完整通读一遍需求：

1. **收集新需求**：用户本次消息的全部要求，逐条拆开不漏项。
2. **收集老需求**：本会话此前的明确要求、项目工作记忆（`h3c/.workbuddy/memory/`）、本 Skill 已固化的铁律/准则/硬规则、当前工程已有的 `topo.json` / `lab_config.json` 与既有约定。
3. **编号成需求清单**：R1/R2…，逐条比对“新 vs 新”“新 vs 老”是否矛盾；术语先做跨厂商映射（SVI=Vlanif=Vlan-interface），避免假冲突。
4. **有冲突先挂起**：记入待确认清单 Q1/Q2，问清用户再动手，不擅自取舍；无冲突则把需求清单 + “当前无冲突”结论回显给用户。
5. 只有完成上述通读与检测后，才进入下面的路径发现与后续阶段。

```bash
python scripts/hcl_doctor.py --json
```

记录并告知用户：

- HCL 真正受控程序：`SimwareClient.exe`；
- HCL 启动器：`H3C Cloud Lab.exe`；
- VirtualBox 管理程序：`VBoxManage.exe`（若发现）；
- HCL 工程目录：`projects_dir`；
- 终端工具：优先 Xshell，其次 SecureCRT / MobaXterm / PuTTY / WindTerm。

不要依赖历史路径；每次重新发现。

**强制前置提醒（准则 5）**：发现路径后、生成拓扑前，必须询问用户：

> 本次拓扑工程保存在哪个磁盘的哪个文件夹？请给出完整路径（如 `D:\hcl_labs\ospf`）。我会把 `.net`、`project.json`、`DeviceConfig/*.cfg`、`topo.json`、`lab_config.json` 全部保留在这里，不会自动清理。

回显确认绝对路径后再进入阶段 1。

---

### 阶段 1　需求确认与拓扑生成

1. 把拓扑拆成设备清单和连接表：设备名、类型、接口、连线。
2. **查 RS 知识库**：按技术主题在 `references/06-RS知识库.md` 第 3 节检索表定位分卷，读对应实验的命令骨架与易错点，作为配置与校验的参考基线。教程接口名/IP 是原环境的，必须按实测改写。
3. **需求冲突双向分析（准则 2）**：逐条拆成原子命题，检查两两矛盾；术语先跨厂商映射核对（SVI=Vlanif=Vlan-interface，见 `06` 第 4 节）。锁定用户明确指定的技术形态（SVI / 单臂 / VRRP 等）为不可擅改项。歧义记入待确认清单，不猜。
4. **询问是否个性化命名（D10，用户 2026-11-30 要求）**：问用户“项目是否用自定义名称？默认 `<topo 名>`”。要自定义就用其名称作为工程名、目录名、`.net` 文件名；不要自己编名字。命名确认后再写 `topo.json`。
5. 写 `topo.json`，格式参考 `scripts/topo.example.json`，保存到阶段 0 用户指定的目录。
6. 生成工程（**必须用 `--projects-dir` 指向用户指定目录，不要用 `--install` 偷偷写到默认位置**）：
   ```bash
   python scripts/topo_gen.py generate --topo topo.json --projects-dir "<用户指定目录>"
   ```
7. 向用户汇报生成的设备数、连线数、工程目录和 `.net` 路径，并确认 `topo.json` / `lab_config.json` 已随工程保留。

拓扑格式、型号映射和工程目录说明见 `references/03-拓扑工程格式.md`。

**已实测的拓扑规则**：

- S5820V2 等交换机的 0 号口是管理口 `M-GE0/0/0`（三层，不能划 VLAN），业务口从 `GE1/0/1` 起。`topo_gen.py` 已让交换机端口自动从 1 开始分配；用 `a_port`/`b_port` 显式指定时也会拒绝交换机端口 0。

---

### 阶段 2　用户手工点 web-ui 启动模拟器

**默认：AI 生成工程并命名后不再主动启动，由用户双击 bat 打开 web-ui、手工点项目开启模拟器（用户 2026-11-30 新要求）。** AI 的职责：

1. 工程建好后，告知用户项目在 web-ui 里的**名称/序号**；
2. 通知用户操作：双击桌面 `HCL-Launcher.bat` → 浏览器打开 web-ui（展示当前环境项目 + 自启动项目连接）→ 在页面里**手工点击该项目的「打开工程」** → 模拟器载入；
3. 用户点开后，AI 可用 `tasklist` 协助核对 SimwareClient 进程是否存活、端口是否出现；**若失败如实报 FAIL**，请用户检查 bat/GUI，不伪装成功。

```bash
# 只有用户明确说“你帮我开”时才用：
python scripts/hcl_launch.py launch --net "<工程.net>" --yes
```

- 这是**打开模拟器/载入工程**，不是设备开机——设备开机仍全部手工（硬规则 5）。
- 从 agent 会话直接 launch 的 HCL 进程 **GUI 主窗口无法常驻**；用户从桌面双击 bat 启动能常驻、可手工点。排错见 `troubleshooting/HCL自动启动失败.md`。
- **创建桌面快捷方式/统一启动器仍须用户同意**（硬规则 3）：`create-picker` / `create-shortcut` / `--install` 会改用户桌面，先展示计划、问同意。

**桌面统一入口：网页 UI 启动器（用户明确要求，一个快捷方式管所有工程）**

用户要的是"桌面只有一个快捷方式，双击后出现图形页面、列出全部工程、点选即自动打开"。实现：`webui/` 专栏目录（`hcl_launcher_ui.py` 单文件网页 UI + `HCL-Launcher.bat` 便携入口 + `README.md`），纯标准库、无第三方依赖；UI 运行时把 `../scripts` 动态加入 `sys.path` 取 `hcl_common` / `hcl_picker`，**不写死盘符或用户名**，skill 整体移动后仍可直接运行。

```bash
# 首次创建桌面唯一快捷方式 HCL-Launcher.bat（改桌面，需用户同意 → 见 D2）
python webui/hcl_launcher_ui.py --install
# 日常：用户双击该 bat → 自动开浏览器 → 页面列出所有工程 → 点“打开工程”即载入
# 调试：--no-browser 只起服务；--port <n> 固定端口；--dry-run 点开只显示命令不真启动
```

- **全局项目索引**：自动扫描主工程目录 + 桌面/文档/下载/HCL/各盘符 + 用户在页面里添加的任意路径（持久化到 `launcher_roots.json`，随 skill 移动）。工程放不同目录也能全部列出，按真实路径去重。
- 页面点选后复用 `hcl_common.build_hcl_command` 的启动逻辑（普通权限 + `--namepipe hclctrl` + `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` 脱离进程组），设备开机仍全部手工。
- 快发现 `discover()` 用注册表 + 已知路径直接 stat（毫秒级），**不要**在启动路径里调 `hcl_common.discover_all()` 全盘扫描（实测 40 秒超时）。仅当快发现失败才回退慢发现。
- 旧的 `create-picker`（命令行编号菜单）保留作兼容，但**默认推荐网页 UI 版**；详见 `references/02-路径发现与快捷方式.md` 第 7.1 节。

**整包分发（Web UI 已内嵌，随 skill 一起带走）**

Web UI 是**单文件内联**实现（HTML/CSS/JS 全在 `hcl_launcher_ui.py` 里），只依赖同目录的 `hcl_common.py` / `hcl_picker.py`，没有外部图片、CSS、JS 或第三方库，因此 skill 目录本身就是可运行包。

```bash
python scripts/pack_skill.py            # → dist/h3c-skill-v2.5.zip
python scripts/pack_skill.py --list     # 只列清单，不生成
python scripts/pack_skill.py --out D:/x.zip
```

- 排除：`__pycache__`、`backups/`、`deploy_logs/`、`dist/`、`*.pyc/*.zip/*.log`（运行时产物不进包）
- 打包后**自校验 17 个关键文件**：`SKILL.md`、`README.md`、`webui/` 三件（`hcl_launcher_ui.py` + `HCL-Launcher.bat` + `README.md`）、依赖 `hcl_common.py` / `hcl_picker.py`、`pack_skill.py`、配置/验证脚本、`references/06` + 知识库首卷；缺任一项即 `exit 2`，避免发出去才发现跑不起来
- 拿到包的人解压后**双击 `webui\HCL-Launcher.bat`** 即可开 UI，无需 `pip install`；设备开机仍手工

**UI 页面能力（v2.3 已固化，均需保持）**

| 模块           | 说明                                                                                                                              |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------- |
| 工程卡片         | 紧凑网格（`minmax(204px,1fr)`），编号 + 名称 + 路径 + 打开按钮                                                                                   |
| 项目搜索框        | 输入工程名/路径字母**实时过滤**，大小写不敏感、空格分隔多关键词 AND；只隐藏卡片不重建 DOM，编号与 `openProject(idx)` 原始索引始终对应；`/` 聚焦、`Esc` 清空、“清除”按钮                      |
| hover 内侧彩色边框 | 鼠标移入卡片内侧 4px 浮出青→天蓝→蓝→浅青 1px 渐变边框（`pointer-events:none` 不挡按钮），只用青蓝、不用紫                                                          |
| 科技大屏两侧面板     | 左 `HOST SYSTEM`/`RESOURCE`（CPU/内存/磁盘进度条）/`UPTIME`，右 `HCL ENGINE`/`NETWORK`/`SESSION`；每 3 秒拉 `/sysinfo` 显示真实进程数/句柄/TCP/CPU/内存/磁盘 |
| 开机动画         | 进场全屏覆盖层：旋转圆环 + 自检日志 + 进度条 + 扫描线，约 2 秒自动淡出，无音效                                                                                   |
| 作者信息         | hero 右侧 `AUTHOR · GITHUB` + `白虬髯`                                                                                               |

|                                                                                                                             |                                  |                                    |                                                                                                                                         |
| --------------------------------------------------------------------------------------------------------------------------- | -------------------------------- | ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| **本地端点（仅监听 `127.0.0.1`）**：`GET /` 页面、`GET /status` SimwareClient 是否在跑、`GET /sysinfo` 主机性能、`GET /open?idx=N` 打开第 N 个工程、\`GET | POST /roots/add?path=` 加搜索根、`GET | POST /roots/remove?index=` 移除、`GET | POST /quit`退出服务。前端用`fetch`默认 GET，故`do_GET`必须把`/open`、`/roots/add`、`/roots/remove`、`/quit`转发给`do_POST`（历史 bug：只写在 `do_POST\` 导致按钮全 404）。 |

**实现坑（改 UI 必看）**：① 页面是一个 Python `%` 格式化字符串，CSS/JS 里所有 `%` 必须写 `%%`（含 JS 正则 `/\s+/` 源码写 `/\\s+/`），否则渲染报错；② 读中文 Windows 的 `tasklist`/`netstat` 输出必须 `.decode('gbk','ignore')`，用 `text=True`(UTF-8) 会 `UnicodeDecodeError` 导致进程/句柄/TCP 全 0；③ `GetProcessHandleCount` 必须先设 `argtypes`/`restype`，否则返回 0。

---

### 阶段 3　等待用户手工开机

话术：

> 启动脚本已经把拓扑载入 HCL。请你手工把设备开机，开机完成后告诉我，我会扫描 telnet 端口并接管配置。

用户确认开机后再继续。此阶段 AI 不主动尝试任何开机操作。

---

### 阶段 4　端口发现与设备映射

先定位 HCL 监听端口（最可靠）：

```bash
# 1) 找 SimwareClient 的 PID，再看它监听的端口（实测设备 telnet 在 30001+）
netstat -ano -p tcp | findstr LISTENING | findstr <SimwareClient_PID>
# 2) 或放宽范围扫描
python scripts/connect.py scan --host 127.0.0.1 --start 30001 --end 30030
# 3) 探测每个端口的设备身份与真实接口名
python scripts/probe_devices.py --host 127.0.0.1 --ports 30001,30002,30003
```

把结果整理成表并请用户确认：

| 端口    | 设备  | 类型     |
| ----- | --- | ------ |
| 30001 | R1  | router |
| 30002 | R2  | router |
| 30003 | SW1 | switch |

端口到设备名的映射必须实测确认（看 sysname / 接口 UP 数量与类型），不要硬编码。然后把映射写入 `scripts/lab_config.json`。模板见 `scripts/lab_config.example.json`。

**自动打开 shell 全程展示（用户 2026-11-30 新要求）**：发现终端后**直接打开、不再逐次问**：

```bash
python scripts/terminals.py detect
python scripts/terminals.py open --config scripts/lab_config.json --yes
```

`--yes` 现在默认直接带（自动打开、把工作流全过程展示给用户）；无终端环境给通用 `telnet <host> <port>` 清单，不阻塞。

|                                                                                                                                                                                                                                                 |                                                                                                       |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| **实测结论（2026-11-30，推翻旧结论）**：HCL 设备 Telnet 端口共享同一个 `CON 0` 控制台，不是各自独立的 VTY。Xshell 与 AI 的 socket 会话**双向同步**：Xshell 里敲的命令 AI 能读到，AI 下发的命令与回显也会逐行出现在 Xshell 窗口。已用 Xshell 输入 `display clock` → AI 侧读到同一命令与时间，以及 AI 输入 \`display current-configuration | include sysname`→ Xshell 截图显示`sysname H3C\` 双向验证。不要再对用户说“Xshell 看不到配置命令”；但配置流程仍不依赖 Xshell，它只是镜像/旁听窗口。 |

若用户要求 Xshell 一直开着：后台常驻运行 `scripts/hcl_xshell_keepalive.py`（父进程是常驻后台任务，不会随单条自动化命令结束被回收），并把 `scripts/hcl_xshell_console.bat` 放入当前用户启动文件夹实现登录自动打开。本机安全策略禁止 `schtasks.exe`，不要再用计划任务方案。

---

### 阶段 5　批量配置

先空跑：

```bash
python scripts/deploy.py --dry-run --config scripts/lab_config.json
```

再正式下发：

```bash
python scripts/deploy.py --config scripts/lab_config.json
python scripts/deploy.py ACL --config scripts/lab_config.json
```

Comware 命令顺序（由 `deploy.py` 自动进入系统视图，配置数组里不要再写 `system-view`）：

- `sysname`、`vlan`、`interface` 等基础配置；
- 二层 → 三层 → 路由 → 服务 → ACL/策略；
- 保存用 `save force`；
- HCL 里的 PC 节点通常用 MSR 路由器模拟，**也有 `system-view`**，可以下发 Comware 配置（如 `ip address dhcp-alloc`），不要当成无系统终端跳过。

**已实测的 DHCP 兼容性（MSR36-20 / Comware 7.1.064）**：

- 子接口（如 `GE0/1.10`）不支持 `dhcp select interface`，会报 `Unrecognized command`；
- 单臂路由要给子接口下的 PC 分地址，用**全局地址池 + 子接口 `dhcp select server`**；
- 地址池在另一台路由器时，网关侧子接口用 `dhcp select relay` + `dhcp relay server-address <对端IP>`，对端建全局池，两边靠 OSPF/静态路由互通；
- PC 侧用 `ip address dhcp-alloc` 取地址。刚刷新若显示 `--`，等 2-3 秒再查，地址池 `display dhcp server ip-in-use` 有租约即说明成功。

**默认配置基线：允许 tracert（用户 2026-11-30 要求，必做）**：H3C Comware 默认不发送 ICMP TTL 超时 / 目的不可达报文，导致 `tracert` 每跳全 `*`（实测开启前 `1 * *`）。**每台 Comware 设备都要单独开启** `ip ttl-expires enable` 与 `ip unreachables enable`：`topo_gen.py` 的 `DEFAULT_CFG`（开机启动配置）与每个 `lab_config*.json` 的 `configs` 数组开头都必须包含这两条；PC/终端节点按实际能力，不支持则单列 FAIL。开启后双向 `tracert -a <源Loopback> <目的>` 应显示完整一跳。详见 `references/04-Telnet与配置下发.md` 第 6.2 节。

详细规则见 `references/04-Telnet与配置下发.md`。

---

### 阶段 6　验证、排障与交付

```bash
python scripts/verify.py before_acl --config scripts/lab_config.json
python scripts/verify.py after_acl --config scripts/lab_config.json
```

验证命令以 Comware `display` 为主：

- `display interface brief`
- `display ip interface brief`
- `display vlan`
- `display ip routing-table`
- `display ospf peer`
- `display dhcp server ip-in-use`
- `display current-configuration`
- 如果遇到别的高端协议依然需要进行邻居路由和标签的验证

**协议面展开 + 通信测试（用户 2026-11-30 要求，必做）**：`display` 不能只看通/不通。OSPF/动态路由类至少再展开 `display ospf peer verbose`（邻居详情 / DR-BDR / Dead timer）、`display ospf interface`（接口角色 / DR-BDR / Cost）、`display ospf lsdb`（两端 LSA 一致）、`display ospf routing`、`display ip routing-table protocol ospf`（Active/Inactive），并做双向带源 ping（Loopback→Loopback 与互联口→互联口，各 5 包 0% 丢包）。完整命令表、其他协议类比与 HCL 限制（不支持 `display ospf brief`、`tracert` 常全 `*`、ping 需长等待）见 `references/04-Telnet与配置下发.md` 第 6.1 节。

跨 VLAN 场景最终要做数据面验证：在 PC 上 `ping` 对端 PC 与网关，确认 0% 丢包。

**自主校验（准则 1）**：每项配置必须有 `display` / `ping` 回显证据；`display current-configuration` 逐字核对“网关形态”等锁定项实际是什么（SVI / 子接口）。校验 FAIL 项单列，不写成“已完成”。

**多路径/backup 测试（准则 3）**：存在 ECMP / VRRP / MSTP 备链路 / 聚合备份 / 路由 preference 时，逐条查备路径并做倒换测试（`shutdown` 主路径验证切到备路径，征得用户同意后执行），结果写明主/备/倒换后。

**待确认汇总（准则 4）**：把全程挂起的问题一次性编号汇总（Q1/Q2…）统一询问用户，不中途逐个打断、不“先按理解做”。

排障顺序：**设备是否开机 → 端口映射 → 设备唤醒 → 接口状态 → 二层 VLAN/Trunk → 三层地址/路由 → 服务 DHCP → 策略 ACL/NAT**。

**排错留档（硬规则 13）**：本次工作每遇到一次排错，按 `troubleshooting/_TEMPLATE.md` 在 `troubleshooting/<技术点>.md` 建/更新一份文档——现象原样回显、分层排查、根因分类、修复命令、修复后 `display`/`ping` 证据、预防回写、关联需求编号。只写真实发生的排错，不臆造；交付时列出本次新增/更新的排错文档。

**校验后备份（用户 2026-11-30 要求）**：配置与路径校验完成后，先告知用户“配置已完成”，再按规范命名备份当前配置：

```bash
python scripts/backup_config.py --config lab_config.json
```

命名规则：`<设备名>配置文件-<YYYYMM>-<HHMMSS>.backup.<扩展名>`，例 `R1配置文件-202611-153652.backup.cfg`（年月份 6 位、时间 HHMMSS 6 位、`.backup.` 后接原扩展名），统一存到 `backups/`。下发前 `deploy.py` 仍保留原配置备份，两者不冲突。


最终交付包含：

1. 拓扑与设备清单；
2. 端口映射；
3. 已下发配置摘要；
4. 验证命令与结果（含 ping 证据）；
5. 用户仍需手工完成的步骤（如设备开机）；
6. **校验后备份文件路径**（`backups/<设备名>配置文件-YYYYMM-HHMMSS.backup.cfg`）。

**Skill 自检（交付前跑一次）**：

```bash
python scripts/h3c_skill_check.py
```

静态校验 + `verify.py judge()` 单元测试全 PASS 才算健康；FAIL 项按提示修复后重跑。脚本自身位置推导根目录，无个人路径硬编码，任意目录可执行。

---

## 四、脚本索引

| 脚本                                          | 用途                                                                                                                                                  |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `scripts/hcl_doctor.py`                     | 自动发现 HCL / VBox / 终端工具 / 工程目录                                                                                                                       |
| `scripts/hcl_common.py`                     | 公共发现工具，供其他脚本调用                                                                                                                                      |
| `scripts/hcl_launch.py`                     | 展示启动命令、确认后创建启动器；`create-picker` 建统一启动器，`create-shortcut` 建单工程启动器                                                                                    |
| `scripts/hcl_picker.py`                     | 统一启动器后端：扫描工程、编号菜单、按选择载入工程；`--list` / `--select --yes`                                                                                               |
| `webui/hcl_launcher_ui.py`                | ★网页 UI 启动器：全局索引所有工程、搜索框过滤、hover 内侧彩色边框、三列主机性能面板、开机动画、作者信息；`--install` 建桌面快捷方式，`--no-browser`/`--port`/`--dry-run` 调试（见阶段 2、`references/02` 第 7.1 节） |
| `webui/HCL-Launcher.bat`                  | ★skill 内置便携启动器：路径用 `%~dp0` 自解析，解释器三级回退（PATH python → `py -3` → 本机记录），双击即开 Web UI；桌面 bat 只是转发到它 |
| `scripts/pack_skill.py`                     | 整包打包器：把 skill（含 Web UI）打成 `dist/h3c-skill-<版本>.zip`，排除缓存/备份/日志，打包后自校验关键文件，缺项非零退出；`--list` 只列清单 |
| `launcher_roots.json`（skill 根目录）            | UI 启动器持久化的自定义搜索根目录（随 skill 移动）                                                                                                                      |
| `scripts/hcl_xshell_keepalive.py`           | 后台常驻持有 Xshell 会话窗口（父进程常驻，不随单条命令被回收）                                                                                                                 |
| `scripts/hcl_xshell_console.bat`            | 登录自启脚本，放入用户 Startup 后自动打开两个设备 Telnet 标签                                                                                                             |
| `scripts/topo_gen.py`                       | 生成完整 HCL 工程；镜像版本动态发现+同系列取最新+用户指定优先+冲突问用户                                                                                                            |
| `scripts/connect.py`                        | telnet 端口扫描、设备唤醒、单设备命令执行                                                                                                                            |
| `scripts/probe_devices.py`                  | 探测端口对应设备的 sysname、接口、类型                                                                                                                             |
| `scripts/deploy.py`                         | 批量下发 Comware 配置，带备份和 dry-run                                                                                                                        |
| `scripts/config_runner.py`                  | 按设备计划 JSON 逐条下发并打印回显（可视化配置过程）                                                                                                                       |
| `scripts/verify.py`                         | 分阶段 display 验证，支持 `expect` 自动判 PASS/FAIL 并留档                                                                                                        |
| `scripts/backup_config.py`                  | 校验后按规范命名备份设备配置：`<设备名>配置文件-YYYYMM-HHMMSS.backup.cfg`                                                                                                 |
| `scripts/h3c_skill_check.py`                | 一键自检：静态校验 + judge() 单测，路径自发现、任意目录可运行                                                                                                                |
| `scripts/terminals.py`                      | 发现并打开 Xshell/CRT/PuTTY 等多种终端窗口                                                                                                                      |
| `scripts/topo.example.json`                 | 拓扑 JSON 模板                                                                                                                                          |
| `scripts/lab_config.example.json`           | 设备端口、配置、验证计划模板                                                                                                                                      |
| `scripts/lab_config.dhcp_ospf.example.json` | 实测通过的 VLAN+单臂路由+DHCP+OSPF 完整配置示例                                                                                                                    |
| `troubleshooting/_TEMPLATE.md`              | 实战排错文档模板（一个技术点一份 md，见硬规则 13）                                                                                                                        |

---

## 五、参考文档路由

**按需读取纪律（节省 token，强制）**：不要一次读取/加载全部文档。先读本节路由表或 `references/06-RS知识库.md` 的索引（相当于目录/介绍），判断本次任务真正需要哪一份，再只读取那一两份；用到哪卷读哪卷，没用到的一概不读。具体：

- 先读**索引/介绍**：主看本节路由表 + `06-RS知识库.md` 第 3 节主题检索表，定位该读哪份；
- 再读**用到的分卷**：8 卷知识库按主题命中才读对应卷（如“OSPF 邻居起不来”读 `02` 路由进阶 + `07` SE 理论），不相关卷不读；
- 排错文档同理：先按技术点名定位 `troubleshooting/<技术点>.md`，只读命中的那一份，不遍历整个目录；
- 禁止把 `references/` + `knowledge/` 全量塞进上下文，禁止“为了保险先全读一遍”。

路由表：

| 任务                                                     | 参考文档                                                         |
| ------------------------------------------------------ | ------------------------------------------------------------ |
| 理解能力边界、标准流程、何时停下问用户                                    | `references/01-工作流与能力边界.md`                                  |
| **完整工作流程逐步骤录制 + 哪些强制 / 哪些需用户说明（四类标签 + 强制总表）**          | `references/07-完整工作流程与强制性清单.md`                              |
| 路径发现、权限、统一启动器/单工程启动脚本、网页 UI 端点与实现坑、namepipe 参数         | `references/02-路径发现与快捷方式.md`                                 |
| `.net` / `project.json` / 设备型号映射 / 交换机管理口坑             | `references/03-拓扑工程格式.md`                                    |
| Telnet、设备唤醒、Comware 命令、DHCP 兼容性、下发与保存、校验后备份命名、SVI 术语映射 | `references/04-Telnet与配置下发.md`                               |
| 7 条极限准则、需求冲突分析、需求逃逸归因、待确认汇总                            | `references/05-极限准则与需求守护.md`                                 |
| **实战排错记录**（本次工作踩坑，按技术点一份）                              | `troubleshooting/<技术点>.md`，模板 `troubleshooting/_TEMPLATE.md` |
| **RS 知识库总索引**：主题检索、分卷路由、命令速查、术语铁律、原文缺陷清单               | `references/06-RS知识库.md`                                     |
| 某技术的实验命令与回显（按主题/编号定位）                                  | `references/knowledge/01`~`04`（dengfm 实验）、`05`（本地手册）         |
| 某协议的理论机制（OSPF LSA/BGP 选路/MSTP/VRRP 等）                  | `references/knowledge/06`（NE）、`07`（SE）                       |
| 排障方法论、分层 display 定位命令、预置故障点                            | `references/knowledge/08`（IE 排障）                             |

---

## 六、不要做的事

- 不要使用截图识别和模拟点击作为主路径；
- 不要硬编码 `D:\h3c`、`C:\Users\Administrator` 等个人路径；
- 不要在未展示 `--namepipe hclctrl "<工程.net>"` 命令前创建快捷方式；
- 不要把启动脚本设成管理员权限；
- 不要尝试、承诺或声称任何形式的设备自动开机——设备开机一律手工；
- 不要在设备未开机时尝试 telnet 配置；
- 不要把 HCL 端口映射当成固定不变（实测为 30001+，但需每次确认）；
- 不要因为设备名字叫 PC 就当成无系统终端跳过 `system-view`（HCL 里多为 MSR 模拟）；
- 不要在用户未指定工程落盘目录前生成 `.net`，也不要生成后删除 `topo.json` / `lab_config.json`（准则 5）；
- 不要把 SVI / Vlanif / Vlan-interface 当成不同技术而制造假冲突，也不要因不熟悉就擅自换成别的网关形态（准则 2、6）；
- 不要把“功能等价”当成“需求满足”，不要把未确认的替代方案在报告里说成“已按要求配置”（准则 6）；
- 不要删减、挑拣或跳过用户点名的任何测试项来换取“全绿”——一切必须按用户需求完成测试（铁律 1）；
- 不要把 Xshell 当必需前提——用户没有 Xshell 时，任何终端或通用 telnet 命令都一样可用，不阻塞流程（铁律 2）。
- 不要一次读取/加载全部文档——先读索引/路由表定位，只读取本次用到的那一两份（见第五章按需读取纪律），节省 token；
- 不要把排错记录写成“配错了/已修复”一句话——必须写清为什么错、怎么发现的、如何解决的（硬规则 13）。

---

## 七、溯源与许可

本 Skill 的工作流组织方式参考了用户的 `ruijie-datacom-skill`。锐捷 Skill 作者署名与许可说明见 `THIRD_PARTY_NOTICE.md`。本 Skill 的 HCL 工程格式、权限处理和设备配置命令兼容性来自本机 HCL 5.10.3 实测。
