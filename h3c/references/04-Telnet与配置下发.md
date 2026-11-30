# 04 · Telnet、Comware 配置与验证

## 1. 前置条件

只有在用户确认设备已经手工开机后，才进入本阶段。

```bash
# 先查 HCL 进程 PID 监听的端口（最可靠）
netstat -ano -p tcp | findstr LISTENING | findstr <SimwareClient_PID>
# 再扫描确认 banner
python scripts/connect.py scan --host <IP> --start 2000 --end 20300
```

HCL 5.10 实测把设备 telnet 映射到 **30001、30002、30003...**（不是 2000 段）。旧版本可能用 2000 段，所以扫描范围要放宽到 2000-20300，或直接用 netstat 按 SimwareClient PID 找监听端口。端口到设备名的映射必须实测确认（看接口 UP 数量/类型），不要硬编码。

## 2. 首次启动向导（重要）

HCL 新开机的设备常停在自动配置向导，直接敲命令无反应（报 `Unrecognized command` 或提示符卡住）。**连接后必须先唤醒**：连续发 3 次回车 → 发 Ctrl+C（`0x03`）中断向导 → 再发回车，直到出现 `<H3C>`。`connect.py` 的 `open()` 已内置该逻辑。

用户也可在 Xshell 里手工做同样操作：多按两次回车，然后 Ctrl+C。

## 3. 设备类型识别

- `<H3C>`：Comware 用户视图；
- `[H3C]`：Comware 系统视图；
- `[H3C-GigabitEthernet1/0/1]`：接口视图。

注意：HCL 里 **PC 节点通常用 MSR 路由器模拟**，所以 PC 也有 `system-view`，可以下发 Comware 配置（如 `ip address dhcp-alloc`）。不要因为名字叫 PC 就当成无系统的终端。

终端类设备（真 PC/server）只做 `ping` / `tracert` 验证。

## 3. 常用命令规则

| 操作 | Comware |
| --- | --- |
| 进入系统视图 | `system-view` |
| 退出 | `quit` / `return` |
| 改名 | `sysname R1` |
| 创建 VLAN | `vlan 10` |
| 接口 | `interface GigabitEthernet1/0/1` |
| 删除配置 | `undo <原命令>` |
| 保存 | `save force` |
| 查看当前配置 | `display current-configuration` |
| 查看接口 | `display interface brief` |
| 查看三层接口 | `display ip interface brief` |
| 查看路由 | `display ip routing-table` |
| 查看 OSPF 邻居 | `display ospf peer` |
| 临时关闭分页 | `screen-length 0 temporary` |

常见报错：

- `Error: Wrong parameter.`：参数错误；
- `% Unrecognized command found at '^' position.`：命令或视图错误；
- `Ambiguous command`：命令缩写有歧义。

遇到报错不要跳过，先用 `?` 探路，确认视图和语法再重试。

### 3.1 `undo` 删除失败与 `^` 截断规则（用户实测经验，重点）

用 `undo` 删除配置时，如果设备提示删除失败、并在命令行下方用 `^` 指向某个位置，说明**这条 undo 命令在 `^` 处之后带了多余参数**，导致匹配不上原配置而删不掉。处理方法是：**把 `^` 及其后面的参数全部去掉，只 undo 到 `^` 之前的部分**，就能删除对应配置。

示例（原理示意，具体命令按设备回显的 `^` 位置而定）：

```text
[SW1]undo vlan 10 port GigabitEthernet1/0/1 ...
                          ^
Error: ... at '^' position.
# ^ 后面的参数多余，去掉后：
[SW1]undo vlan 10
```

执行要点：

- `^` 是设备给出的**精确截断位置**——从 `^` 处截断重发，不必整行照抄重试；
- 常见场景：`undo ip address <ip> <mask>` 删不掉时改 `undo ip address`；`undo <协议> <参数>` 删不掉时退到 `undo <协议>`；
- 删不掉先按 `^` 截断，仍失败再用 `display current-configuration` 确认这条配置在原视图里的**真实写法**，以真实写法重发 `undo`；
- 不要因为删不掉就反复整行重发或跳过——先用 `^` 定位，再核对原配置，属 display 自主校验（准则 1）的一部分。

> 本规则与锐捷 skill 的 `no` + `^` 截断规则同源：删除类命令的 `^` 表示"参数从这里开始多余/不匹配"，截到 `^` 之前即可。

### DHCP 配置（实测兼容性）

MSR36-20 / Comware 7.1.064 上：

- **子接口（如 `GE0/1.10`）不支持 `dhcp select interface` 和 `dhcp server dns-list`**，会报 `Unrecognized command`。
- 单臂路由场景要给子接口下的 PC 分地址，用**全局地址池**方式：

```
dhcp enable
dhcp server ip-pool vlan10
network 192.168.1.0 mask 255.255.255.0
gateway-list 192.168.1.254
dns-list 114.114.114.114
quit
interface GigabitEthernet0/1.10
ip address 192.168.1.254 255.255.255.0
vlan-type dot1q vid 10
dhcp select server          # 子接口用 server，不是 interface
quit
```

- 跨网中继（池在另一台路由器）：网关侧子接口用 `dhcp select relay` + `dhcp relay server-address <对端IP>`，对端建全局池，且两边要有 OSPF/静态路由互通。
- PC（MSR 模拟）侧：`interface GE0/0` 下 `ip address dhcp-alloc` 获取地址。若刚刷新未显示地址，等待 2-3 秒再查，地址池 `display dhcp server ip-in-use` 有租约即说明分配成功。

## 4. 配置顺序

1. 基本配置：`sysname`、时间、日志、接口基础状态；
2. 二层：VLAN、Trunk、聚合、MSTP、端口安全；
3. 三层：VLAN 接口、IP 地址、VRRP；
4. 路由：静态路由、OSPF、IS-IS、BGP；
5. 服务：DHCP、NAT、ACL、IPsec、QoS；
6. 策略类最后下发；
7. 保存：`save force`。

## 5. lab_config.json 结构

```json
{
  "host": "127.0.0.1",
  "devices": {
    "R1": { "port": 2000, "type": "router" },
    "SW1": { "port": 2001, "type": "switch" }
  },
  "configs": {
    "R1": [
      "sysname R1",
      "interface GigabitEthernet0/0",
      "ip address 10.0.0.1 255.255.255.252",
      "quit"
    ]
  },
  "acl_stage": {},
  "verify_plan": {
    "before_acl": {
      "R1": ["display ip interface brief", "display ip routing-table"]
    }
  }
}
```

注意：`deploy.py` 会尝试自动进入系统视图，因此 `configs` / `acl_stage` 里一般不要写 `system-view`。但如果设备卡在首次启动向导或 `enter_system_view()` 未识别提示符，自动进入会失败，后续命令会全部报 `Unrecognized command`（提示符仍是 `<H3C>`）。

**排查方法**：若某台设备所有命令都报 Unrecognized 且提示符是 `<H3C>`，说明没进系统视图。解决办法二选一：
1. 先唤醒设备（连续回车 + Ctrl+C），确认出现 `<H3C>`，再重试；
2. 在该设备的 commands 列表第一条显式加 `system-view`（config_runner 方式）。

HCL 里 PC 节点（MSR 模拟）也需要 `system-view`，不要当成无系统终端跳过。

模板见 `scripts/lab_config.example.json`。

## 6. 下发与验证

```bash
python scripts/deploy.py --dry-run --config scripts/lab_config.json
python scripts/deploy.py --config scripts/lab_config.json
python scripts/deploy.py ACL --config scripts/lab_config.json
python scripts/verify.py before_acl --config scripts/lab_config.json
python scripts/verify.py after_acl --config scripts/lab_config.json
```

`deploy.py` 会：

- dry-run 时不连接设备；
- 正式下发前备份 `display current-configuration`；
- 检测常见 Comware 错误；
- 下发后执行 `save force`；
- 写日志到 `deploy_logs/`。

`verify.py` 会把结果写到 `verify_logs/`。

### 6.1 验证要充分：协议面展开 + 通信测试（2026-11-30 用户要求固化）

**原则**：`display` 不能只验证"通/不通"，要展开协议信息、邻居状态、数据库、路由表和接口角色，形成可解释的证据链；最后必须做通信测试。

**OSPF 展开清单**（两端都做，逐条 `display` 留证据）：

| 目的 | 命令 | 看什么 |
| --- | --- | --- |
| 邻居概览 | `display ospf peer` | State 是否 Full、Router ID / 地址、经哪个接口 |
| 邻居详情 | `display ospf peer verbose` | DR/BDR、Priority、Options、Dead timer、Up time、master/slave、state change count |
| 接口角色 | `display ospf interface` | Broadcast/PTP、DR/BDR 选举结果、Cost、Pri |
| 链路状态库 | `display ospf lsdb` | 两端 Router/Network LSA 的 LinkState ID / AdvRouter / Sequence 是否一致 |
| OSPF 路由表 | `display ospf routing` | Intra/Inter/ASE 分类、Cost、NextHop、AdvRouter |
| 协议路由 | `display ip routing-table protocol ospf` | Active/Inactive 分列，确认对端 Loopback 在 Active |
| 配置形态 | `display current-configuration` | sysname、ospf 进程 router-id、area、network |

- 本 HCL 镜像（Release 0427P22）**不支持** `display ospf brief`（报 `Wrong parameter`），不要放进验证计划。
- 其他协议类比：BGP 用 `display bgp peer` / `display bgp peer verbose` / `display bgp routing-table`；VRRP 用 `display vrrp` / `display vrrp verbose`；STP 用 `display stp` / `display stp brief`；DHCP 用 `display dhcp server pool` / `display ip pool`；链路聚合用 `display link-aggregation verbose`。原则相同：邻居/状态 + 表项 + 配置形态。

**通信测试清单**（必做，双向对称）：

1. `ping -a <本端Loopback> <对端Loopback>` —— 验证 OSPF 学到的路由真正可用（两端各一次）
2. `ping -a <本端互联口IP> <对端互联口IP>` —— 验证底层直连（两端各一次）
3. `tracert -a <本端Loopback> <对端Loopback>` —— 可选补充

- 判定以 **ping 丢包率 0.0%** 为准。`tracert` 全 `*` 的根因**不是模拟器限制**，而是 Comware 默认不发送 ICMP TTL 超时 / 目的不可达报文；必须每台设备单独开启两条命令（见 6.2）。开启前 `1 * *`，开启后完整一跳，已实测闭环。
- `ping` / `tracert` 采集要用更长等待：`ComwareConsole.cmd(cmd, wait=6, max_wait=25)`；`connect.py shell` 默认 wait=1 会截断回显，且上一条未完成时发下一条会串台。发下一条前确认提示符已回到 `<H3C>`，必要时先发 `Ctrl+C` 中断。

### 6.2 默认配置基线：允许追踪（用户 2026-11-30 要求，必做）

H3C Comware 默认关闭 ICMP TTL 超时与目的不可达报文的发送，路径上每台三层设备都必须**单独**开启，否则 `tracert` 每跳全 `*`（`display current-configuration | include ttl-expires` 回显为空可确认）。

| 命令 | 作用 |
| --- | --- |
| `ip ttl-expires enable` | 发送 ICMP TTL 超时报文，让中间跳能被 tracert 看到 |
| `ip unreachables enable` | 发送 ICMP 目的不可达报文，让终点/错误能被识别 |

落地位置（三处都要）：

1. `topo_gen.py` 的 `DEFAULT_CFG` —— 新工程 `.cfg` 开机启动配置自带；
2. 每个 `lab_config*.json` 的 `configs` 数组开头 —— `deploy.py` 下发时逐台配置；
3. 已经启动的设备补配：进入系统视图下发两条 + `save force`。

实测（2026-11-30，ospf_2rt）：开启前 `tracert -a 2.2.2.2 1.1.1.1` → `1  * *`；R1/R2 各下发两条并保存后 → `1  192.168.1.1 (0.569/0.705/0.320 ms)`，反向 `1  192.168.1.2 (1.619/0.908/1.211 ms)`。PC/终端节点若不支持这两条命令，单列 FAIL 不硬套。

### 6.3 校验后备份命名（用户 2026-11-30 要求）

配置与路径校验完成后，先告知用户“配置已完成”，再用 `scripts/backup_config.py` 按规范命名备份当前配置：

```bash
python scripts/backup_config.py --config lab_config.json              # 备份 configs 内全部设备
python scripts/backup_config.py --config lab_config.json --devices R1 R2
```

命名规则：`<设备名>配置文件-<YYYYMM>-<HHMMSS>.backup.<扩展名>`，例 `R1配置文件-202611-153652.backup.cfg`：

- 年月份：`YYYYMM` 6 位（如 `202611`）；
- 时间：`HHMMSS` 6 位（同一批备份共用同一时间戳）；
- `.backup.` 后接原扩展名，默认 `.cfg`；
- 统一存到 `backups/`。

与下发前备份的关系：`deploy.py` 下发前先把原 `current-configuration` 备份为 `backups/<设备名>.cfg.txt`（保留回滚用）；校验后再按上述规范备份一份“已生效的新配置”。两者不冲突、都保留。

## 7. Xshell 观摩

```bash
python scripts/terminals.py detect
python scripts/terminals.py open --config scripts/lab_config.json --yes
```

只有用户同意打开窗口时才加 `--yes`。

**2026-11-30 实测纠正**：HCL 的 Telnet 端口是共享 `CON 0`，Xshell 窗口与 AI 的 telnet 通道**不是互不可见，而是双向同步**——Xshell 输入的命令 AI 能收到，AI 下发的命令和回显也会出现在 Xshell 窗口。验证证据：Xshell 输入 `display clock` 后 AI 侧读到同一命令与时间；AI 输入 `display current-configuration | include sysname` 后 Xshell 截图出现 `sysname H3C`。此前“Xshell 只会看到设备状态、不会看到配置命令”的说法已作废。

**Xshell 常驻**：单条自动化命令拉起的 GUI 子进程会被命令结束时回收；用 `scripts/hcl_xshell_keepalive.py` 作为后台常驻任务持有窗口，并用启动文件夹的 `HCL-XShell-Console.bat` 实现登录自启。`schtasks.exe` 在本机被安全策略黑名单拦截，不要重试。

## 8. 网关接口：SVI / Vlanif / Vlan-interface 是同一个东西（重要）

### 8.1 必须先记住的术语映射

跨厂商**基于 VLAN 创建的三层接口**是同一概念的标准映射，不是两种东西：

| 厂商 | 基于 VLAN 的三层接口 | 典型写法 |
| --- | --- | --- |
| 锐捷 / 思科 | SVI | `interface vlan 10` |
| 华为 | Vlanif | `interface Vlanif 10` |
| H3C / Comware | Vlan-interface | `interface Vlan-interface 10` |

用户说“SVI”，在锐捷/思科语境下就是 `interface vlan X`；映射到华为是 `Vlanif`，映射到华三是 `Vlan-interface`。**不要把它们当成不同技术，也不要说“华三里没有一样的东西”。**

### 8.2 遇到“网关在 R1 + 用 SVI 接口”要求时的正确处理

这类要求的字面含义是：在 R1 上创建基于 VLAN 的三层接口作为网关。正确顺序：

1. **先当作字面需求执行**：在 R1 上尝试
   ```text
   system-view
   vlan 10
   vlan 20
   interface Vlan-interface 10
     ip address 192.168.1.254 255.255.255.0
   interface Vlan-interface 20
     ip address 192.168.2.254 255.255.255.0
   ```
   并把 R1 连接 SW1 的物理口配成 trunk、允许 VLAN 10/20。
2. **用回显判定设备是否支持**：如果 `interface Vlan-interface 10` 被接受、接口 UP，就按用户要求继续，网关同时在 R1 且是 SVI——两条要求其实并不冲突。
3. **只有实测确实不支持时**（命令报 `Unrecognized`、设备型号确实无二层交换能力），才停下来问用户：是接受把网关挪到 SW1 的 `Vlan-interface`，还是接受改用单臂子接口。

### 8.3 单臂路由是另一种方案，不是 SVI 的“等价替代”

单臂子接口（router-on-a-stick）是**另一套技术**，命令和所在设备都不同：

```text
interface GigabitEthernet0/1.10
  ip address 192.168.1.254 255.255.255.0
  vlan-type dot1q vid 10        # H3C
  # 华为为 dot1q termination vid 10 + arp broadcast enable
```

- 功能上都能做 VLAN 间网关，**但字面要求“SVI”时不能擅自换成单臂子接口**；
- 更不能换完之后在报告里声称“已按 SVI 配置”——这是需求逃逸；
- 若最终用了单臂路由，必须在报告里明确写出“实际为单臂子接口，非 SVI/Vlan-interface”，并说明原因与用户确认结果。

详见 `references/05-极限准则与需求守护.md` 第 6 节对该类逃逸的深度归因。

## 9. 通用性边界（不要让使用者误以为拿来即用）

本 Skill 的**流程**是通用的（发现 → 生成拓扑 → 确认启动 → 手工开机 → 探测 → 配置 → 验证），但以下**参数与命令必须现场实测**，不可假定通用：

| 维度 | 本机实测值 | 其他环境可能不同 |
| --- | --- | --- |
| telnet 端口 | 30001、30002… | 旧版本 HCL 可能是 2000 段 |
| 接口命名 | MSR=`GE0/x`；S5820=`GE1/0/x` | 其他型号前缀/槽位不同 |
| 交换机 0 号口 | 管理口 `M-GE0/0/0` | 部分型号无此约定 |
| DHCP 命令 | 子接口不支持 `dhcp select interface` | Comware 版本间有差异 |
| 配置内容 | 取决于实验需求 | 每次实验都不同 |

结论：**流程通用，参数与配置现场定。** 每次都要重新发现路径、重新扫描端口、重新探测设备映射、按设备实际回显调整命令。`scripts/lab_config.dhcp_ospf.example.json` 是“已验证场景”的参考，不是可直接套用的通用配置。
