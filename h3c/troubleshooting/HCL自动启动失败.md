# HCL 模拟器自动启动失败 — 实战排错记录

> 存放：`troubleshooting/`（相对 skill 根目录，skill 搬到哪跟到哪）
> 技术点：AI 从自动化会话启动 HCL 模拟器载入工程，进程初始化后退出、设备端口不出现
> 本次为真实发生的排错，非臆造；回显均为实测原样。

---

## 1. 现象（预期 vs 实际）

- **场景**：OSPF 双设备实验，工程 `ospf_2rt.net` 已生成，按硬规则 4.1 由 AI 自动启动模拟器载入工程。
- **预期**：SimwareClient.exe 后台存活，设备开机后 30001+ 端口监听，可接管配置。
- **实际**：
  - `hcl_launch.py launch --yes` 返回 `Submitted launch request. PID=...`，但几秒到十几秒后进程消失；
  - 设备 telnet 端口始终不出现（扫 30001-30150 无 banner）；
  - 期间 30098/30116 有监听，但经核实是 **WorkBuddy / sandbox-cli 自身端口**，非设备。

## 2. 环境与拓扑

- Win11，HCL 5.10.3，VirtualBox 6.0.14（装在 `G:\H3C\VirtualBox\applicantion\`）
- VBoxDrv / VBoxNetAdp 服务状态 Running、Automatic
- Agent 权限：`IsUserAnAdmin() = 0`（普通权限，未提权）
- 工程：`<用户目录>\HCL\Projects\<工程>\<工程>.net`

## 3. 排查过程（怎么发现的）

按"进程 → 端口 → 日志 → 配置"逐层定位：

1. `tasklist` / `Get-Process` 查 SimwareClient → 启动后立即消失，PID 11440、8392 均"已退出"。
2. `netstat` 扫 30000+ 端口 → 只有 30098/30116，`Get-Process -Id` 显示归属 WorkBuddy / sandbox-cli，排除设备。
3. 读 `D:\h3c\HCL\Log\HCLLog\HCL.log` 逐帧看初始化：
   - `hclVersion: 5.10.3` → `CheckVirtualboxInstall ... G:\H3C\VirtualBox\applicantion\` → `Dynagen::__init__()`
   - `Application 271 --- king~zg`
   - `ERROR: Test server create connect socket error is [WinError 10061] 由于目标计算机积极拒绝`
   - `SimwareManager: SimwareMultiCC has been started with pid 8392`
   - `SimwareManager: connecting to 127.0.0.1 on port 16500` → `SimwareCC::__init__(127.0.0.1, 16500)`
   - 之后无新日志、进程退出。
4. 尝试启动 GUI 主程序 `H3C Cloud Lab.exe` → `OSError: [WinError 740] 请求的操作需要提升`（需管理员权限）。
5. 尝试 `cmd /c start`（完全模拟桌面 bat）→ 日志 10:43:56 出现 `Workspace--load_NET_file 4`、`Successfully obtained version information`，工程**确实载入**，但进程随后仍退出。
6. 检查 HCL 配置 `%APPDATA%\H3C\HCL.ini` → 无异常锁；16500 端口空闲（无常驻控制服务）。

## 4. 根因（为什么会错，机制层）

> **重要更正**：初判"16500 控制服务缺失/GUI 提权"是**误判**——对比 11-20 成功日志发现 `connecting to 16500 → SimwareCC::__init__`、`WinError 10061` 在成功时**同样出现**，属正常启动步骤，不是错误。真正根因如下。

1. **进程组被清理（已修）**：`hcl_launch.py` 原用裸 `subprocess.Popen`，启动进程属于 agent 的作业对象/进程组，命令结束后被工具环境连带回收——表现为"提交成功但立刻退出"。已在 `cmd_launch` 加 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP`，修复后进程在 5 秒时能存活（PID 11440，258MB），这一层解决。
2. **主因：启动其实成功，但没有 GUI 主窗口维持，进程随会话退出**：`cmd /c start` 方式（10:43 批次）日志**证明工程完整载入成功**——`Passed validation`、拓扑 R1/R2 的 GE_0/0 互联解析正确、`Starting server on port 18600`、内部服务 16500/16600/18600 全部初始化。但因为没有 GUI 主窗口（`H3C Cloud Lab.exe` 提供交互界面）常驻，且启动源自 agent 会话，进程在初始化完成后不久即退出，端口随之消失，用户也无法在界面里手工开机。
3. **GUI 提权尝试未成功**：`H3C Cloud Lab.exe` 直接 Popen 报 `WinError 740`（需管理员）；`Start-Process -Verb RunAs` 提权提交后（PID 23612）UAC 未被确认或窗口未保持，最终屏幕无 HCL GUI 窗口。

> 认知修正：① `WinError 10061 连 16500` 是 HCL 正常启动日志，非故障；② 启动本身能成功，关键是**需要 GUI 主窗口常驻**供用户手工开机；③ `SimwareClient.exe` 不需提权，`H3C Cloud Lab.exe` GUI 需提权。

## 5. 修复（如何解决）

- **已做**：`scripts/hcl_launch.py` 的 `cmd_launch` 加 `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP`，解决"进程组被清理"这一层；`cmd /c start` 启动方式经日志证明能完整载入工程。
- **待用户配合（主因）**：从 agent 会话启动的进程无法保持 GUI 主窗口常驻（GUI 还需提权）。可行路径：
  - ① 用户手工双击桌面 `启动HCL.bat`（或右键管理员运行 `H3C Cloud Lab.exe`），等 GUI 窗口出现，在 GUI 内打开 `ospf_2rt` 工程并手工开机 R1/R2；AI 随后扫端口接管 telnet 配置与验证。**当前采用此路径**（用户 2026-11-30 确认屏幕无 HCL 窗口）。
  - ② 提权由 agent 启动 GUI：`Start-Process -Verb RunAs` 已试，需用户当场点 UAC"是"且窗口要保持——未成功，不建议依赖。
- **未验证**：GUI 由用户手工打开后，设备开机后的 telnet 端口段（历史上 30001+，本次未真正开机故未验证）。

## 6. 预防回写

- 硬规则 4.1"工程生成后 AI 直接 launch --yes 自动启动"需补充前提：从 agent 会话启动的 HCL 进程**无法保持 GUI 主窗口常驻**，用户看不到界面、也无法手工开机；自动启动后若进程消失/无 GUI 窗口，应如实报 FAIL 并请用户手工开 GUI，不得谎称已启动。
- `hcl_launch.py` 启动后应校验进程存活 + GUI 窗口 + 端口出现，不能只看 `Submitted launch request`；日志推进到 `Starting server on port 18600` 才算工程载入。
- 设备开机始终手工（铁律不变）；"打开模拟器"与"设备开机"是两件事。

## 7. 关联需求编号

- R-自动启动模拟器（用户 2026-11-30 批评"没自动打开模拟器"，要求 AI 自动打开）
- R-硬规则 4.1 / 12.1（v2.1）
