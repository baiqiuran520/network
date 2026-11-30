<div align="center">

# 🌐 锐捷数据通信实验 Skill

### Ruijie Datacom Lab Skill · GNS3 + RGOS

**一张拓扑图进去，一份跑通的实验报告出来。**

一个给 AI 用的锐捷数据通信实验技能包，跑在 GNS3 模拟器里的 RGOS 设备上：建拓扑、对端口、下发、验证、出报告，整条链路它来做，你负责看。

<br>

<p><a href="https://github.com/baiqiuran520/network-ruijie/releases"><img src="https://img.shields.io/badge/Version-v1.1-ee3f4d?style=for-the-badge&logo=github" alt="Version v1.1"></a> <a href="https://github.com/baiqiuran520/network-ruijie/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-%E7%BD%B2%E5%90%8D--%E9%9D%9E%E5%95%86%E7%94%A8-1e80ff?style=for-the-badge" alt="License 署名-非商用"></a> <a href="https://github.com/baiqiuran520/network-ruijie/tree/main/scripts"><img src="https://img.shields.io/badge/Python-3.x-3776ab?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.x"></a> <a href="https://github.com/baiqiuran520/network-ruijie/tree/main/scripts"><img src="https://img.shields.io/badge/%E9%9B%B6%E4%BE%9D%E8%B5%96-%E6%A0%87%E5%87%86%E5%BA%93_only-2ea44f?style=for-the-badge" alt="零依赖 标准库 only"></a> <a href="https://github.com/baiqiuran520/network-ruijie/blob/main/SKILL.md"><img src="https://img.shields.io/badge/Status-%E5%AE%8C%E5%85%A8%E6%89%98%E7%AE%A1-f5a623?style=for-the-badge" alt="Status 完全托管"></a></p>

<br>

[**🇨🇳 中文**](#-中文-chinese) · [**🇬🇧 English**](#-english)

</div>

```text
给它一个 GNS3 主机地址 + 一张拓扑 → 建工程 · 扫端口 · 认设备
它把设备清单摆给你，你点头（只有这一步归你）
下发 → 分阶段验证 → 报告 + running-config 备份，全自动
```

---

## 目录 / Table of Contents

- [这是什么](#-这是什么)
- [为什么做这个](#-为什么做这个)
- [它解决什么问题](#-它解决什么问题)
- [核心亮点](#-核心亮点)
- [和手动做的区别](#-和手动做的区别)
- [一次实验怎么跑](#-一次实验怎么跑)
- [覆盖范围](#-覆盖范围)
- [目录结构](#-目录结构)
- [使用条件](#-使用条件)
- [快速开始](#-快速开始)
- [配置外置](#-配置外置)
- [实测踩坑](#-实测踩坑)
- [边界与不适用](#-边界与不适用)
- [版权与许可](#-版权与许可)
- [版本说明](#-版本说明)

---

## <a id="-中文-chinese"></a>🇨🇳 中文

![01 这是什么](assets/sec/01-cn.svg)

### 📌 这是什么

一个用于驱动 **GNS3 模拟器**完成锐捷数据通信实验的技能包（Skill）。设备侧是运行在 GNS3 里的 **锐捷 RG-NSE（RGOS）** 镜像，也可以接同类 RGOS 模拟器。

里面装三样东西：一套怎么做的办法（`SKILL.md`）、一份查得到的资料（`references/` 22 篇蒸馏参考）、一堆能直接跑的脚本（`scripts/`）。一次实验从读拓扑到最后出报告，都在这三样里。

> [!IMPORTANT]
> 中间只留一道人工闸门：**下发前确认设备清单**。脚本先把「哪台设备、哪个端口、准备下发什么」列给你，你点头它才动手。

整条链路长这样——除了橙色那一步，其余全由脚本完成：

```mermaid
flowchart LR
    A["读拓扑<br/>截图 / 描述 / 场景"] --> B["建拓扑<br/>GNS3 API: project/node/link"]
    B --> C["扫端口<br/>5000+ 试探"]
    C --> D["认设备<br/>提示符 → 设备名"]
    D --> E["确认清单<br/>唯一人工闸门"]
    E --> F["逐台下发<br/>dry-run → 逐条回显 → write"]
    F --> G["分阶段验证<br/>show / ping / tracert"]
    G --> H["报告 + 备份<br/>backups/*.cfg"]
    style E fill:#fef3c7,stroke:#f59e0b,stroke-width:2px,color:#92400e
```

![02 为什么做这个](assets/sec/02-cn.svg)

### 🌱 为什么做这个

最早的想法很单纯：实验步骤太多，想让人替我记着。

锐捷的考纲是往里长的。RGSA 还只是 VLAN、STP、静态路由，配完一台就懂；到 RGSP、RGSE，一次实验五到八台设备：OSPF 多区、BGP、IS-IS、VRRP、ACL/NAT、IPv6、VXLAN，命令上百条，`show` 十几屏，课件几百页，蒸馏出来的参考也有二十多篇。命令量不是线性涨的，是叠着涨的——一台设备上配错一条，现象可能跑到三台设备之外。

一个人做这种实验，瓶颈很快不是「不会」，是**精力**。GNS3 里光是把拓扑拖出来、连好线、改好设备名、一台台找 telnet 端口，就能吃掉半小时；然后每台设备一个窗口，配 SW1 的时候在想 R1，切回来已经忘了刚才那条有没有敲进去；盯 `show ip ospf neighbor` 找一个没起来的邻居，眼睛花了还没定位到是 area 配错还是网络类型不对。

所以我想要的不是一个「帮我查命令的工具」，是**一个能和我同时开工的助手**：我读拓扑、判断现象、决定下一步查什么；它建拓扑、扫端口、逐台下发、逐条留证。我没法同时看八个窗口，它可以；我推演到第二层就累了，它可以一轮一轮往回捋，直到把「为什么这个网段不通」定位到某一台、某一个接口、某一条 `no`。

AI 的精力是无限的——这是它相对人真正压倒性的优势，比「知道得多」重要得多。**我想把这份不知疲倦，用在我会累的地方。**

后来的事是另一回事：它确实不知疲倦，但不知疲倦地犯错。于是有了下面四条，和这个 skill。

![03 它解决什么问题](assets/sec/03-cn.svg)

### 💥 它解决什么问题

接上一节——那个「让 AI 和我同时开工」的想法，落到具体做法上就是：**让它直接接进 GNS3 和这些设备。**

你给一张拓扑，它建节点、连线、启动；你给一个地址，它扫端口、认设备、逐台下发。理论上你只要看着。

> 先把话说清：**命令敲错了就是敲错了，那不是这个 skill 要解决的事。** 下面四条全是 AI 接进模拟器和网络设备之后才长出来的新毛病。

**问题 1｜它把「设备在跑」当成「我能配」**

GNS3 里节点变绿只代表虚拟机起来了，telnet 那一头可能还停在启动画面，或者要先进 `enable` 才有配置权限。AI 连上端口、没看到报错，就认为「设备就绪，开始下发」。结果第一条命令就掉进启动横幅里，后面全错位。

**解决**：拔掉「连接成功 = 可以配置」这个假设。先扫端口段，再发唤醒序列，再用提示符回读设备名——认出「这是 SW1，不是 R1」，两边对上才允许下发；对不上就停下来报「端口 5003 上是 R2，不是你期望的 SW1」。

**问题 2｜它记不住你的拓扑**

设备名、端口、网段一多，AI 会自己补全；GNS3 重建项目后端口号还会变。上一轮记着 `SW1 -> 5001`，这一轮可能已经是 `5004`。它不会告诉你「我假设的」，它会直接按记忆下发。

**解决**：所有实验参数外置到 `scripts/lab_config.json`——`host`、`devices`（设备名 → 端口/类型）、`configs`（设备名 → 命令数组）。端口每次现扫现填，不写死；改实验只改这个 JSON，脚本一行不动。

**问题 3｜它汇报「配完了」，不汇报「通了」**

RGOS 里回车不代表成功：`% Invalid input detected at '^' marker`、`% Incomplete command`、`% Ambiguous command` 都会安静地夹在回显中间。AI 容易只看「有没有输出」，于是把一条掉进错误上下文的命令当成配上了。ACL 更危险——顺序写反，可能把管理流量一起 deny 掉。

**解决**：逐条下发、逐条回收显，命中错误关键字立即中止并报出第几条；正式下发前先 `--dry-run` 空跑，把完整命令清单摊给你看；下发前自动备份每台设备的 `running-config` 到 `backups/`，出问题能回滚。

**问题 4｜它照抄别人机器上的地址**

文档里写 `192.168.1.100`，你的 GNS3 在另一台机器上；或者 GNS3 API 只监听 `127.0.0.1`，远程脚本根本连不上。AI 没有「这是别人的环境」这个概念，它只看见那串 IP，就照着连。

**解决**：`host` 一律从阶段 0 的扫描结果来，不写死；API 只绑 localhost 时明确提示改成 `0.0.0.0`，而不是反复重试到超时。

**四条堵完，才真的能「同时开工」。** 分工是这样的：它建拓扑、扫端口、翻十几屏 `show`，不知疲倦；你读拓扑、判断现象、决定下一步查哪。它不许做的那四件事，恰好也是人最容易大意的地方——后面每一节，基本都在给这四条边界补证据。

![04 核心亮点](assets/sec/04-cn.svg)

### ✨ 核心亮点

六个阶段不是功能罗列，是上面四条边界的具体落法——每一格都能对回一个坑：

| 阶段 | 自动完成 | 堵的是哪条 |
|:---:|:---|:---:|
| 🏗️ 建拓扑 | 走 GNS3 v2 API：建工程 → 建节点 → 连线 → 启动设备 | 问题 1 |
| 🔌 端口映射 | 扫 `5000+` 端口段，按提示符认设备名，出「端口—设备」对照表 | 问题 1 |
| 🖥️ 观摩窗口 | 自动发现 Xshell / SecureCRT / PuTTY 等并批量弹窗，配置过程全程可见 | 问题 2 |
| ⚙️ 逐台下发 | `--dry-run` 空跑 → 逐条下发 + 回显错误检测 → `write` + 备份 | 问题 3 |
| ✅ 分阶段验证 | 按阶段（`before_acl` / `after_acl`）跑 `show` / `ping` / `tracert` 并留档 | 问题 3 |
| 📄 报告输出 | 把验证结果汇成交付报告，附设备清单与备份位置 | 问题 3 |

再往下是它的底子：**22 篇蒸馏参考 + 三级考纲覆盖**。`references/` 不是把课件搬进来，是把 RGSA / RGSP / RGSE 三级课件和 7 份实战笔记压成能查的东西——机制、命令、易错点、考点、报告模板，各有分工。开箱即用，不依赖任何外部文件。

> [!TIP]
> **你只做两件事：给一个 GNS3 地址和一张拓扑、点一次「可以下发」。**

![05 和手动做的区别](assets/sec/05-cn.svg)

### 🆚 和手动做的区别

同一套五设备实验，手动和用它，差别主要在这几个环节：

| 环节 | 手动做 | 用它 |
|:---|:---|:---|
| 建拓扑 | 拖节点、连线、改名、挑镜像、逐个启动，半小时起 | 给拓扑，API 建好并启动 |
| 对端口 | 一个个 telnet 试，看提示符猜是哪台 | 扫端口 + 认设备名，出对照表 |
| 开窗口 | 手动为每台设备开一个终端，切来切去 | 自动发现终端并批量弹窗 |
| 敲配置 | 逐台逐条，粘错了自己找 | 逐条下发 + 逐条回显 + 错误即停 |
| 判断通没通 | `ping` 一下，通了就算完 | 分阶段 `show` + 双向 `ping` / `tracert` 留档 |
| 备份 | 手动 `show run` 再复制，名字随手起 | 下发前自动备份每台 `running-config` |
| 写报告 | 事后凭记忆补 | 验证结果直接汇总 |

省下来的不是敲键盘的时间——一百条命令手动敲也就十几分钟。省的是**切窗口**和**核对**：八台设备八个窗口，切一次丢一次上下文；配完还要逐台回头确认「刚才那条到底进去了没有」。

手动做的时候这些活全靠你的注意力；用它的时候，注意力只花在两处：给地址和拓扑，看设备清单点头。

![06 一次实验怎么跑](assets/sec/06-cn.svg)

### 🧭 一次实验怎么跑

以五台设备（两台路由器 + 两台交换机 + 一台 PC）跑 OSPF + ACL 为例，完整走一遍。先看「谁做什么」：

```mermaid
flowchart TD
    A["① AI 读拓扑<br/>截图 / 描述 → 设备与链路清单"]
    B["② AI 建拓扑<br/>GNS3 API 建工程 · 节点 · 连线 · 启动"]
    subgraph YOU["这两步由你完成"]
        C["③ 给 GNS3 主机地址"]
        D["④ 确认设备清单<br/>哪台设备 / 哪个端口 / 下发什么"]
    end
    subgraph BOT["最后三步回到 AI"]
        E["⑤ 逐台下发<br/>dry-run → 回显检测 → write + 备份"]
        F["⑥ 分阶段验证<br/>show / ping / tracert 留档"]
        G["⑦ 出报告<br/>结果 + 备份位置"]
    end
    A --> B --> C --> D --> E --> F --> G
    style D fill:#fef3c7,stroke:#f59e0b,stroke-width:2px,color:#92400e
```

| 步 | 谁做 | 做什么 |
|:---:|:---:|:---|
| ① | AI | 读拓扑，整理出设备名、接口、网段、协议清单 |
| ② | AI | 调 GNS3 API 建工程/节点/连线并启动 |
| ③ | 你 | 给 GNS3 主机地址（或确认扫描到的地址） |
| ④ | 你 | **确认设备清单**，点头才下发 |
| ⑤ | AI | 空跑 → 逐条下发 + 回显检测 → `write` + 备份 |
| ⑥ | AI | 分阶段验证，逐条留证 |
| ⑦ | AI | 汇总成报告，附备份路径 |

「配完了」不等于「通了」。取证链路是固定的六层，少一层都不算完：

```mermaid
flowchart TD
    S["配置下发完成"] --> L1["① 接口<br/>show interfaces status"]
    L1 --> L2["② 邻居 / 协议<br/>show ip ospf neighbor"]
    L2 --> L3["③ 路由表<br/>show ip route"]
    L3 --> L4["④ 策略命中<br/>show access-lists"]
    L4 --> P["⑤ 双向 ping"]
    P --> T["⑥ 双向 tracert"]
    T --> Q{"全部符合预期?"}
    Q -->|是| OK["出报告 + 备份留档"]
    Q -->|否| NG["FAIL 单列<br/>原始回显保留"]
    style Q fill:#e0f2fe,stroke:#0284c7
    style OK fill:#dcfce7,stroke:#16a34a
    style NG fill:#fee2e2,stroke:#dc2626
```

![07 覆盖范围](assets/sec/07-cn.svg)

### 📚 覆盖范围

之所以把范围列这么细，是因为它不只用来敲配置——你报一个主题，它得知道该翻哪篇参考、该敲哪几条、验证时该看哪几个字段。范围之外的题，它会直接说「这个我不覆盖」，而不是编一套出来。

三级考纲全量对齐：

| 级别 | 主题 |
|:---:|:---|
| **RGSA** | VLAN / Trunk / Hybrid、链路聚合、STP / MSTP、静态路由、单臂路由与 SVI、DHCP 与中继、NAT（静态 / 动态 / NAPT / NAT Server）、ACL、端口安全 |
| **RGSP** | OSPF 单区 / 多区 / 虚连接 / 认证、VRRP、BGP 基础、路由策略与 PBR、BFD / RLDP、AAA、端口隔离、Super-VLAN / Private-VLAN |
| **RGSE** | IS-IS、MPLS、IPv6 与 OSPFv3 / DHCPv6、SR、EVPN VXLAN、QoS、组播、IPSec、无线与广域网 |
| 排障 | 邻居不建立、路由不优、VLAN 不通、聚合不齐、VRRP 双主、ACL 误阻断 |

配套 22 篇蒸馏参考：`references/01~09` 讲怎么做（连接发现、冲突检查、命令规则、二层、三层与路由、DHCP/NAT/ACL、验证排障、高级技术），`10` 是易错点速查，`11~22` 是能力框架、术语对照、考点辨析、报告模板、拓扑截图解析、GNS3 搭建、考纲矩阵和高级技术深化。

> 命令以锐捷 RGOS 标准语法为准；高级技术（无线 / VXLAN / SR / MPLS VPN / IPSec）版本间差异较大，统一标注「以设备 `?` 实测为准」。

![08 目录结构](assets/sec/08-cn.svg)

### 📁 目录结构

日常只会碰两个地方：**改 `scripts/lab_config.json`**（换实验），和**看 `backups/`**（回滚）。其余目录是给 AI 和排障用的。

```
ruijie-datacom-skill/
├── SKILL.md                      # 技能主文档：工作流 / 思考方式 / 命令规则 / 按需路由表
├── README.md                     # 本文件
├── LICENSE
├── references/                   # 22 篇分级参考（蒸馏自课件 + 实战笔记）
│   ├── 01-连接与发现.md
│   ├── 02-需求冲突检查.md
│   ├── 03-命令规则与基本配置.md
│   ├── 04-二层技术.md            # VLAN / Trunk / 聚合 / MSTP / 端口安全 / BPDU
│   ├── 05-三层与路由.md          # SVI / VRRP / OSPF / Loopback
│   ├── 06-DHCP与NAT与ACL.md
│   ├── 07-验证与排障.md
│   ├── 08-高级技术概览.md        # BGP / IS-IS / MPLS / 组播 / QoS / IPv6 / VSU
│   ├── 10-蒸馏速查-易错点.md     # 高频踩坑速查
│   ├── 11~22                    # 框架对照 / 术语 / 考点 / 模板 / 考纲矩阵 / 高级深化
│   └── knowledge_index.md
└── scripts/                      # 可运行脚本（仅标准库，零 pip 依赖）
    ├── topo_build.py             # GNS3 API 自动建拓扑
    ├── connect.py                # telnet 客户端 + 端口扫描 + 唤醒 / 进特权
    ├── deploy.py                 # 批量下发 + 错误检测 + write + 备份 + dry-run
    ├── verify.py                 # 分阶段 show 验证留档
    ├── open_console.py           # 观摩窗口（自动发现 Xshell / CRT / PuTTY）
    ├── fetch_courseware.py       # 可选：用你自己的课件重建知识库
    ├── gen_section_banners.py    # 文档用：重建 assets/sec/*.svg 横幅
    └── lab_config.example.json   # 配置模板
```

三个入口对应三个时刻：改 `lab_config.json` 是**换实验**；翻 `references/10-蒸馏速查-易错点.md` 是**命令不生效的时候**；看 `backups/` 是**要回滚的时候**。

`references/` 是资料，`scripts/` 是工具，这两块你不用背；AI 用到时会自己去读。

![09 使用条件](assets/sec/09-cn.svg)

### ✅ 使用条件

跑之前先确认这几样在不在。缺哪一样，它都会停在对应那一步把话说清，不会硬着头皮往下做、最后给你一份假报告：

| 条件 | 必需/可选 | 缺了会怎样 |
| --- | :---: | --- |
| Python 3 | 🔴 **必需** | 脚本全是 `.py`，第一步就过不去；只用标准库，不必 `pip` |
| GNS3 + 锐捷 RG-NSE（RGOS）镜像 | 🔴 **必需** | 镜像没导入，拓扑建得出来但设备起不来 |
| GNS3 Server API 可达 | 🔴 **必需**（自动建拓扑时） | 默认 `http://<GNS3主机>/v2`；API 只绑 localhost 时远程连不上，需改 `0.0.0.0` |
| telnet 端口可达 | 🔴 **必需**（配置设备时） | 扫不到端口就认不出设备，卡在「认设备」 |
| 终端工具（Xshell / CRT / PuTTY…） | 🟡 可选 | 只是不能开观摩窗口；脚本会打印手动连接清单 |
| `slidep`（PPT 提取） | 🟡 可选 | 只有 `fetch_courseware.py` 重建知识库时才需要 |

![10 快速开始](assets/sec/10-cn.svg)

### 🚀 快速开始

把整个 `ruijie-datacom-skill/` 放进 skill 目录即可，**无需 `pip install`，也不用改任何路径**：

- 用户级：`~/.workbuddy/skills/ruijie-datacom-skill/`
- 项目级：`<你的项目>/.workbuddy/skills/ruijie-datacom-skill/`

在 WorkBuddy 里调用 `/ruijie-datacom-lab`（或自然语言触发）即可加载。

下面几步**顺序不能反**：先扫端口，再填配置，先空跑，最后才真下发。每一步都能单独重跑，某一步挂了不会污染下一步——这是刻意留的，方便你卡住时只重来那一段。

```bash
cd ruijie-datacom-skill/scripts

# 0) 拿到 GNS3 主机 IP 后，扫开放端口，发现设备
python connect.py scan --host <GNS3模拟器IP> --start 5000 --end 5020

# 1) 复制配置模板，按你的实验填 host / devices / configs
cp lab_config.example.json lab_config.json

# 2) 空跑预览（不连设备、不下发），核对命令清单
python deploy.py --dry-run

# 3) 正式下发（先备份 running-config，再让你确认设备清单）
python deploy.py
python deploy.py ACL          # 仅下发策略阶段

# 4) 分阶段验证
python verify.py before_acl
python verify.py after_acl
```

脚本只是它手里的工具。不想记命令，把拓扑和需求说清楚，Agent 会按主文档的流程走完。

![11 配置外置](assets/sec/11-cn.svg)

### 🔧 配置外置

所有实验参数都在 `scripts/lab_config.json`，脚本本身**不写死任何实验**：

| 字段 | 说明 |
|:---|:---|
| `host` | GNS3 主机 IP（按阶段 0 扫描结果填，不要写死） |
| `devices` | `设备名 -> {port, type}`，`type` 取值 `vpcs` / `switch` / `router` |
| `configs` | `设备名 -> 命令数组`；带前导空格的字符串表示子上下文 |
| `acl_stage`（可选） | 策略阶段命令，建议最后下发 |
| `verify_plan`（可选） | 分阶段验证命令集 |

**改实验 = 只改这个 JSON，脚本一行都不用动。** 这条规则是刻意的：脚本一旦为了某个实验改一次，第二次就会写死第二个实验，最后没人敢动。

![12 实测踩坑](assets/sec/12-cn.svg)

### 🔬 实测踩坑

下面每一条都是真撞过的，也都写进了脚本或参考文档。表格按「你看到什么 → 真实原因 → 最后怎么处理」写：

| 你看到的现象 | 真实原因 | 处理 |
|:---|:---|:---|
| 按 `30001+` 扫不到任何设备 | 锐捷模拟器不是 HCL，端口段在 `5000+` | `connect.py scan --start 5000 --end 5020` |
| 扫到端口，连上却一直不出提示符 | 首次登录还停在启动横幅，或需要唤醒 | 唤醒序列：回车 + 等提示符，必要时进 `enable` |
| 远程登录成功，但敲配置被拒 | 设备没设 `enable` 密码，权限不够 | 先在本地给设备设 `enable password` / `secret` |
| 回显里夹着 `% Invalid input detected at '^' marker` | 视图不对或语法错，`^` 指向出错位置 | 从 `^` 处截断重发；先确认当前在哪个子视图 |
| 命令当时生效，重启后全没了 | 只改了 `running-config`，没 `write` | `deploy.py` 下发后自动 `write`，并先备份 |
| 脚本连 GNS3 API 一直超时 | API 只监听 `127.0.0.1`，跨机访问不到 | 把 GNS3 的 API 绑定改为 `0.0.0.0`，或在本机跑 |
| ACL 下发后自己也连不上设备了 | 匹配自上而下，大范围写在小范围前面会先命中 | 顺序改「先小后大」；先 `--dry-run` 检查顺序，再下发 |

> [!WARNING]
> ACL、NAT、策略路由这类「会改自己路」的配置，一定先 `--dry-run` 看清楚，再确认已备份。设备被自己锁在外面，模拟器里还能重启救回来；真机上不一定。

![13 边界与不适用](assets/sec/13-cn.svg)

### 🚧 边界与不适用

三条原则，比功能清单更能说明它是什么：

- **证据优先于结论** —— 没回显、回显报错，就算不过；FAIL 单列，不允许删项换全绿。
- **人工闸门只有一个** —— 下发前必须你确认设备清单，其余全部交给脚本。
- **配置外置** —— 实验只写在 JSON 里，脚本不为了某个实验改一次。

适用边界：

- ✅ **适用**：锐捷 RGOS 数据通信基础与可靠性 / 安全实验、GNS3 模拟器连接与验证、教学 / 实训排障、锐捷认证备考。
- ❌ **不适用**：真实物理设备的带外管理（需 SSH / Console 方案）、非锐捷命令集、RCIE / 无线 / 安全产品专项（本包不含）。

> [!CAUTION]
> 面向模拟器实验与学习。上真机前请自行评估风险并先行备份；原始课件与笔记**不随包分发**（体积与版权考量），需要时可用 `fetch_courseware.py` 用你自己的课件重建。

反过来说：**如果它哪次越过了这三条线**——回显报错还写「成功」、没等你确认就下发、脚本里又冒出写死的 IP 或设备名——那不是「特性」，是 bug，可以直接提 issue。

![14 版权与许可](assets/sec/14-cn.svg)

### 📜 版权与许可

**作者**：白虬髯（Bai Qiuran）· GitHub [@baiqiuran520](https://github.com/baiqiuran520) · B 站 [白虬髯](https://space.bilibili.com/668295086)

本作品采用 **署名-非商业性使用** 许可（全文见 [LICENSE](./LICENSE)）：

| | 说明 |
|:---:|:---|
| ✅ **可以** | 免费用于学习、教学、个人实验、内部实训等**非商业**用途；可修改、二次开发、打包分发 |
| ⛔ **禁止商用** | 未经书面授权，不得出售、出租、付费分发、商业培训或捆绑进收费产品 |
| 🔗 **二创必须署名** | 任何衍生 / 再分发须显著保留：作者「白虬髯（Bai Qiuran）」、原作品名称「锐捷数据通信实验 Skill（ruijie-datacom-lab）」、原仓库链接与本许可声明 |
| 🔒 **延续本协议** | 衍生作品须沿用本协议，不得去除约束后再分发 |

> 本作品「按现状」提供，作者不对其正确性与适用性作任何担保；对真实生产网络设备执行配置前，请务必自行评估风险并做好备份。商业使用请联系原作者另行授权。

![15 版本说明](assets/sec/15-cn.svg)

### 🏷️ 版本说明

| 版本 | 说明 |
| --- | --- |
| **v1.1** | 独立为锐捷专属仓库 `network-ruijie`；单项目根级结构；22 篇蒸馏参考 + 三级考纲覆盖 + 完全托管闭环 + 观摩窗口 |
| **v1.0** | 第一版：三级考纲全量覆盖、配置外置、按需路由表（省 token） |

> 命令以锐捷 RGOS 标准语法为准；高级技术在不同版本间命令差异较大，文档统一标注「以设备 `?` 实测为准」。

---

## <a id="-english"></a>🇬🇧 English

![01 What is this](assets/sec/01-en.svg)

### 📌 What is this

A skill package that drives **GNS3 simulators** through Ruijie data-communication labs. The devices are **Ruijie RG-NSE (RGOS)** images running in GNS3, or a compatible RGOS simulator.

It bundles three things: a method (`SKILL.md`), a reference set (`references/`, 22 distilled docs) and a set of runnable scripts (`scripts/`). One lab, from reading the topology to delivering the report, lives inside those three.

> [!IMPORTANT]
> There is exactly one manual gate: **confirming the device list before anything is pushed.** The script lays out which device, which port, which commands — you nod, then it acts.

The whole chain, with only the amber step left to you:

```mermaid
flowchart LR
    A["Read topology<br/>image / text / scenario"] --> B["Build<br/>GNS3 API: project/node/link"]
    B --> C["Scan ports<br/>probe 5000+"]
    C --> D["Identify<br/>prompt → device name"]
    D --> E["Confirm list<br/>the only manual gate"]
    E --> F["Push<br/>dry-run → per-line echo → write"]
    F --> G["Staged verify<br/>show / ping / tracert"]
    G --> H["Report + backup<br/>backups/*.cfg"]
    style E fill:#fef3c7,stroke:#f59e0b,stroke-width:2px,color:#92400e
```

![02 Why this exists](assets/sec/02-en.svg)

### 🌱 Why this exists

The original idea was simple: too many steps to hold in my head, so let something else hold them.

The Ruijie syllabus grows inward. RGSA is VLANs, STP, static routes — one device and you're done. By RGSP and RGSE a single lab is five to eight devices: multi-area OSPF, BGP, IS-IS, VRRP, ACL/NAT, IPv6, VXLAN — a hundred-plus commands, a dozen screens of `show`, hundreds of pages of courseware and twenty-odd distilled references. The volume is not linear, it compounds: one wrong line on one device shows up three devices away.

Working alone, the bottleneck stops being "I don't know it" and becomes **stamina**. Just building the topology in GNS3 — dragging nodes, cabling, renaming, hunting each telnet port — eats half an hour before any configuration starts. Then it's one window per device: while configuring SW1 you're thinking about R1, and by the time you switch back you can't remember whether that line actually went in. Stare at `show ip ospf neighbor` hunting a neighbor that never came up, and you still can't tell whether it's the area or the network type.

So what I wanted was not "a tool that looks up commands for me". It was **an assistant that can work at the same time as me**: I read the topology, judge the symptoms, decide what to check next; it builds, scans, pushes device by device, and keeps the evidence line by line. I cannot watch eight windows at once; it can. I get tired after two layers of deduction; it can walk the chain back round after round until "why this subnet doesn't pass" is pinned to one device, one interface, one `no`.

An AI's energy is unlimited — that is its one genuinely overwhelming advantage over a person, far more important than "knowing more". **I wanted that tirelessness applied exactly where I get tired.**

What happened next was a different story: it is tireless, and it makes mistakes tirelessly. Hence the four sections below, and hence this skill.

![03 What problem does it solve](assets/sec/03-en.svg)

### 💥 What problem does it solve

To continue from the previous section — "let the AI work alongside me" lands, concretely, on this: **wire it straight into GNS3 and the devices.**

Give it a topology and it builds nodes, links and boots them. Give it an address and it scans ports, identifies devices, pushes per device. In theory you just watch.

> To be clear: **a mistyped command is a mistyped command — that is not what this skill is for.** All four below are new failure modes that only appear once an AI is wired into a simulator and network devices.

**Problem 1 — it treats "the device is running" as "I can configure it"**

A green node in GNS3 only means the VM booted. The telnet side may still be sitting on the boot banner, or wait for `enable` before accepting configuration. The model connects, sees no error, and concludes "device ready, starting push" — then the first line lands inside the banner and everything after it is misaligned.

**Fix** — drop the assumption "connected = configurable". Scan the port range, send a wake-up sequence, then read the prompt back to identify the device. Only when "this is SW1, not R1" matches on both sides is the push allowed; otherwise it stops and reports "port 5003 is R2, not the SW1 you expected".

**Problem 2 — it can't remember your topology**

With enough device names, ports and subnets, the model starts filling gaps by itself; and GNS3 reassigns ports when a project is rebuilt. Last round it remembered `SW1 -> 5001`; this round it may be `5004`. It won't say "this is my assumption" — it pushes from memory.

**Fix** — every lab parameter lives in `scripts/lab_config.json`: `host`, `devices` (name → port/type), `configs` (name → command array). Ports are scanned fresh every run, never hardcoded; changing a lab means editing this JSON and nothing else.

**Problem 3 — it reports "pushed", not "passing"**

On RGOS, Enter does not mean success: `% Invalid input detected at '^' marker`, `% Incomplete command`, `% Ambiguous command` all sit quietly inside the echo. A model that only checks "was there output" will mark a line dropped into the wrong context as configured. ACLs are worse — a reversed order can deny the management traffic too.

**Fix** — push line by line and read the echo back each time; on an error keyword it stops immediately and names the line number. `--dry-run` first, so you can read the whole command list; and every device's `running-config` is backed up to `backups/` before the push, so there is something to roll back to.

**Problem 4 — it copies addresses off someone else's machine**

The doc says `192.168.1.100`; your GNS3 lives on another host. Or the GNS3 API only binds `127.0.0.1`, so a remote script can never connect. The model has no notion of "another environment" — it sees a string and dials it.

**Fix** — `host` always comes from the stage-0 scan, never hardcoded; when the API is bound to localhost it says so plainly instead of retrying until timeout.

**With those four closed, working in parallel actually works.** The split is: it builds, scans and scrolls through a dozen `show` screens without tiring; you read the topology, judge the symptoms, decide where to look next. And the four things it is forbidden to do happen to be the four places a person gets careless — most of what follows is evidence for those boundaries.

![04 Highlight](assets/sec/04-en.svg)

### ✨ Highlight

These six stages are not a feature list — they are how the four boundaries above are actually enforced. Every row maps back to one of them:

| Stage | Automated | Closes |
|:---:|:---|:---:|
| 🏗️ Build | GNS3 v2 API: project → nodes → links → boot | Problem 1 |
| 🔌 Port mapping | Scan `5000+`, identify devices by prompt, print the port-to-device table | Problem 1 |
| 🖥️ Observation | Detect Xshell / SecureCRT / PuTTY and open windows so the whole push is visible | Problem 2 |
| ⚙️ Push | `--dry-run` → per-line push with echo checking → `write` + backup | Problem 3 |
| ✅ Staged verify | Run `show` / `ping` / `tracert` per stage (`before_acl` / `after_acl`) with logs | Problem 3 |
| 📄 Report | Consolidate results, device list and backup paths into a delivery report | Problem 3 |

Underneath sits **22 distilled references covering the full three-level syllabus**. `references/` is not courseware copied in — it is RGSA / RGSP / RGSE courseware plus seven sets of hands-on notes compressed into something you can actually query: mechanisms, commands, pitfalls, exam points, report templates. Works out of the box, no external files.

> [!TIP]
> **You do exactly two things: give a GNS3 address and a topology, click "push it".**

![05 Manual vs. this skill](assets/sec/05-en.svg)

### 🆚 Manual vs. this skill

For the same five-device lab, here is where the work differs:

| Step | By hand | With this skill |
|:---|:---|:---|
| Build topology | Drag, cable, rename, pick images, boot each one — 30 minutes and up | Give the topology; the API builds and boots |
| Map ports | Telnet each port, guess from the prompt | Scan + identify by prompt, print the table |
| Open windows | One terminal per device, switching constantly | Auto-detected terminals opened in a batch |
| Push config | Device by device, line by line, hunt your own typos | Per-line push, per-line echo, stop on error |
| Judge success | One `ping` and call it done | Staged `show` + bidirectional `ping` / `tracert` with logs |
| Back up | `show run` and copy by hand, name it whatever | Every `running-config` backed up before the push |
| Write the report | Reconstruct from memory afterwards | Results consolidated automatically |

What you save is not typing time — a hundred commands take fifteen minutes by hand. What you save is **window switching** and **double-checking**: eight devices, eight windows, one lost context per switch; then going back device by device to confirm the line actually went in.

By hand, all of that runs on your attention. With this skill, your attention goes to two places: handing over the address and topology, and reading the device list.

![06 How a lab runs](assets/sec/06-en.svg)

### 🧭 How a lab runs

A five-device lab (two routers, two switches, one PC) running OSPF plus ACL, end to end. First, who does what:

```mermaid
flowchart TD
    A["① AI reads the topology<br/>image / text → devices and links"]
    B["② AI builds it<br/>GNS3 API: project · nodes · links · boot"]
    subgraph YOU["these two are yours"]
        C["③ give the GNS3 host address"]
        D["④ confirm the device list<br/>which device / which port / what goes in"]
    end
    subgraph BOT["the last three come back to AI"]
        E["⑤ push<br/>dry-run → echo check → write + backup"]
        F["⑥ staged verify<br/>show / ping / tracert with logs"]
        G["⑦ report<br/>results + backup paths"]
    end
    A --> B --> C --> D --> E --> F --> G
    style D fill:#fef3c7,stroke:#f59e0b,stroke-width:2px,color:#92400e
```

| Step | Who | What |
|:---:|:---:|:---|
| ① | AI | Read the topology, produce device / interface / subnet / protocol list |
| ② | AI | Call the GNS3 API to build project, nodes, links and boot |
| ③ | You | Give the GNS3 host address (or confirm the scanned one) |
| ④ | You | **Confirm the device list** — the push waits for your nod |
| ⑤ | AI | Dry-run → per-line push with echo checking → `write` + backup |
| ⑥ | AI | Staged verification, evidence logged per item |
| ⑦ | AI | Consolidate into a report with backup paths |

"Pushed" is not "passing". Evidence is collected in a fixed six-layer chain:

```mermaid
flowchart TD
    S["Push complete"] --> L1["① interfaces<br/>show interfaces status"]
    L1 --> L2["② neighbors / protocol<br/>show ip ospf neighbor"]
    L2 --> L3["③ routing table<br/>show ip route"]
    L3 --> L4["④ policy hits<br/>show access-lists"]
    L4 --> P["⑤ bidirectional ping"]
    P --> T["⑥ bidirectional tracert"]
    T --> Q{"all as expected?"}
    Q -->|yes| OK["report + backups"]
    Q -->|no| NG["FAIL listed separately<br/>raw output kept"]
    style Q fill:#e0f2fe,stroke:#0284c7
    style OK fill:#dcfce7,stroke:#16a34a
    style NG fill:#fee2e2,stroke:#dc2626
```

![07 Coverage](assets/sec/07-en.svg)

### 📚 Coverage

The list is this detailed because the skill isn't only for pushing commands — name a topic and it has to know which reference to open, which lines to push, and which fields to read back. Outside this range it says "I don't cover that" instead of inventing something.

Aligned with all three certification levels:

| Level | Topics |
|:---:|:---|
| **RGSA** | VLAN / Trunk / Hybrid, link aggregation, STP / MSTP, static routing, router-on-a-stick and SVI, DHCP and relay, NAT (static / dynamic / NAPT / NAT Server), ACL, port security |
| **RGSP** | OSPF single/multi-area, virtual link, auth; VRRP; BGP basics; route policy and PBR; BFD / RLDP; AAA; port isolation; Super-VLAN / Private-VLAN |
| **RGSE** | IS-IS, MPLS, IPv6 with OSPFv3 / DHCPv6, SR, EVPN VXLAN, QoS, multicast, IPSec, wireless and WAN |
| Troubleshooting | Neighbors not forming, suboptimal routes, VLAN unreachable, aggregation mismatch, VRRP dual-master, ACL false blocking |

Backed by 22 distilled references: `01~09` cover how to do it (connection discovery, conflict check, command rules, L2, L3 and routing, DHCP/NAT/ACL, verify and troubleshoot, advanced overview); `10` is the pitfall cheatsheet; `11~22` add the capability framework, terminology, exam points, report templates, topology-image parsing, GNS3 build, syllabus matrix and advanced deep dives.

> Commands follow Ruijie RGOS standard syntax; advanced topics (wireless / VXLAN / SR / MPLS VPN / IPSec) vary across versions and are marked "verify with `?` on the device".

![08 Directory structure](assets/sec/08-en.svg)

### 📁 Directory structure

Day to day you touch two things: **edit `scripts/lab_config.json`** (change the lab) and **look at `backups/`** (roll back). Everything else serves the AI and troubleshooting.

```
ruijie-datacom-skill/
├── SKILL.md                      # Main skill doc: workflow / thinking / command rules / on-demand routing table
├── README.md                     # This file
├── LICENSE
├── references/                   # 22 tiered references (distilled from courseware + notes)
│   ├── 01-connection-and-discovery.md
│   ├── 02-requirement-conflict.md
│   ├── 03-command-rules.md
│   ├── 04-layer-2.md             # VLAN / Trunk / LACP / MSTP / port security / BPDU
│   ├── 05-layer-3-routing.md     # SVI / VRRP / OSPF / Loopback
│   ├── 06-dhcp-nat-acl.md
│   ├── 07-verify-troubleshoot.md
│   ├── 08-advanced-overview.md   # BGP / IS-IS / MPLS / multicast / QoS / IPv6 / VSU
│   ├── 10-pitfall-cheatsheet.md
│   ├── 11~22                     # framework / terminology / exam points / templates / matrix / deep dives
│   └── knowledge_index.md
└── scripts/                      # Runnable scripts (stdlib only, zero pip deps)
    ├── topo_build.py             # GNS3 API auto topology build
    ├── connect.py                # telnet client + port scan + wake / enable
    ├── deploy.py                 # batch push + error detect + write + backup + dry-run
    ├── verify.py                 # staged show verification logging
    ├── open_console.py           # observation windows (Xshell / CRT / PuTTY)
    ├── fetch_courseware.py       # optional: rebuild the knowledge base from your own courseware
    ├── gen_section_banners.py    # docs only: rebuild assets/sec/*.svg banners
    └── lab_config.example.json   # config template
```

Three entries for three moments: editing `lab_config.json` is **changing the lab**; opening `references/10-pitfall-cheatsheet.md` is **when a command doesn't take**; looking at `backups/` is **when you need to roll back**.

`references/` holds the material, `scripts/` holds the tools. You don't need to memorise either — the AI reads them when it needs them.

![09 Requirements](assets/sec/09-en.svg)

### ✅ Requirements

Check these before starting. If one is missing it stops at the matching step and says so — it never pushes ahead and hands you a report that looks fine:

| Requirement | Required/Optional | What happens without it |
| --- | :---: | --- |
| Python 3 | 🔴 **Required** | Every script is a `.py`; step 0 dies immediately. Stdlib only, no `pip` |
| GNS3 + Ruijie RG-NSE (RGOS) image | 🔴 **Required** | Without the image imported, the topology builds but nothing boots |
| GNS3 Server API reachable | 🔴 **Required** (auto-build) | Default `http://<host>/v2`; if it binds localhost only, a remote run can't connect — switch to `0.0.0.0` |
| telnet port reachable | 🔴 **Required** (configure) | No ports, no device identification — stuck before the push |
| Terminal tool (Xshell / CRT / PuTTY etc.) | 🟡 Optional | Only the observation windows are lost; a manual connection list is printed |
| `slidep` (PPT extractor) | 🟡 Optional | Only needed when rebuilding the knowledge base with `fetch_courseware.py` |

![10 Quick start](assets/sec/10-en.svg)

### 🚀 Quick start

Drop the whole `ruijie-datacom-skill/` into a skill directory — **no `pip install`, no path edits**:

- User-level: `~/.workbuddy/skills/ruijie-datacom-skill/`
- Project-level: `<your-project>/.workbuddy/skills/ruijie-datacom-skill/`

In WorkBuddy, invoke `/ruijie-datacom-lab` (or trigger it in natural language).

The order below **cannot be shuffled**: scan ports, fill config, dry-run, then a real push. Each step can be re-run on its own, and a failure in one does not contaminate the next — that is deliberate, so a stuck step only costs you that step.

```bash
cd ruijie-datacom-skill/scripts

# 0) After getting the GNS3 host IP, scan open ports to discover devices
python connect.py scan --host <GNS3-SIMULATOR-IP> --start 5000 --end 5020

# 1) Copy the config template and fill in host / devices / configs
cp lab_config.example.json lab_config.json

# 2) Dry-run preview (no connection, no push) and read the command list
python deploy.py --dry-run

# 3) Real push (backs up running-config first, then asks you to confirm the device list)
python deploy.py
python deploy.py ACL          # push only the policy stage

# 4) Staged verification
python verify.py before_acl
python verify.py after_acl
```

The scripts are just tools the agent holds. Describe the topology and the requirement and it walks the workflow for you.

![11 Externalized config](assets/sec/11-en.svg)

### 🔧 Externalized config

All lab parameters live in `scripts/lab_config.json`; the scripts never hardcode a lab:

| Field | Description |
|:---|:---|
| `host` | GNS3 host IP (from the stage-0 scan each time, never hardcoded) |
| `devices` | `device-name -> {port, type}`; `type` is `vpcs` / `switch` / `router` |
| `configs` | `device-name -> command list`; leading-space strings denote sub-context |
| `acl_stage` (optional) | policy-stage commands, best pushed last |
| `verify_plan` (optional) | staged verification command sets |

**Change the lab = change this JSON only; not one line of script.** The rule is deliberate: the moment a script is edited for one lab, the second lab gets hardcoded too, and after that nobody dares touch it.

![12 Field notes](assets/sec/12-en.svg)

### 🔬 Field notes

Every item below was hit for real and has been written into the scripts or the references. Read it as "what you see → why it really happens → what was done":

| What you see | Real cause | Handling |
|:---|:---|:---|
| Scanning `30001+` finds nothing | Ruijie simulators are not HCL — ports live in `5000+` | `connect.py scan --start 5000 --end 5020` |
| Port found, connected, but no prompt ever appears | First login is still on the boot banner, or needs a wake-up | Send Enter, wait for the prompt, enter `enable` if required |
| Login works, but every config line is rejected | No `enable` password set on the device, insufficient privilege | Set `enable password` / `secret` locally first |
| Echo contains `% Invalid input detected at '^' marker` | Wrong context or bad syntax; `^` points at the offending column | Resend from the `^` position; check which sub-view you're in |
| Command took effect, gone after reload | Only `running-config` was changed, never `write` | `deploy.py` runs `write` after pushing, and backs up first |
| Script times out against the GNS3 API | API bound to `127.0.0.1`, unreachable from another host | Rebind to `0.0.0.0`, or run on the same machine |
| After the ACL push, you can't reach the device either | Matching is top-down; a wide rule placed before a narrow one matches first | Order "narrow before wide"; check the order in `--dry-run` before pushing |

> [!WARNING]
> ACL, NAT and policy routing can cut off your own path to the device. Always look at `--dry-run` first and confirm a backup exists. Inside a simulator you can power-cycle back; on real hardware maybe not.

![13 Scope](assets/sec/13-en.svg)

### 🚧 Scope

Three principles explain it better than a feature list:

- **Evidence over claims** — no echo, or an error in the echo, is not a pass. Failures are listed, never deleted to make the report green.
- **One manual gate** — the device list must be confirmed before anything is pushed; everything else is scripted.
- **Externalized config** — a lab lives in the JSON, and no script is ever edited for one particular lab.

Where it fits:

- ✅ **Suitable**: Ruijie RGOS datacom fundamentals plus reliability / security labs, GNS3 simulator connection and verification, teaching / training troubleshooting, Ruijie certification prep.
- ❌ **Not suitable**: out-of-band management of real physical devices (needs SSH / Console), non-Ruijie command sets, RCIE / wireless / security-product specializations (not included).

> [!CAUTION]
> Aimed at simulator labs and learning. Before touching real hardware, assess the risk yourself and back up first. Original courseware and notes are **not redistributed** (size and copyright); rebuild them from your own material with `fetch_courseware.py` if needed.

And conversely: **if it ever crosses one of those three lines** — writes "success" over an erroring echo, pushes without waiting for your confirmation, or a hardcoded IP / device name reappears in a script — that is a bug, not a feature. Open an issue.

![14 Copyright & License](assets/sec/14-en.svg)

### 📜 Copyright & License

**Author**: 白虬髯 (Bai Qiuran) · GitHub [@baiqiuran520](https://github.com/baiqiuran520) · Bilibili [白虬髯](https://space.bilibili.com/668295086)

Licensed under **Attribution-NonCommercial** (full text in [LICENSE](./LICENSE)):

| | Description |
|:---:|:---|
| ✅ **Allowed** | Free for learning, teaching, personal labs and internal training — **non-commercial**; modification, derivative work and redistribution permitted |
| ⛔ **No commercial use** | Without written permission: no selling, renting, paid distribution, commercial training, or bundling into a paid product |
| 🔗 **Attribution required** | Any derivative or redistribution must prominently keep the author "白虬髯 (Bai Qiuran)", the original name "锐捷数据通信实验 Skill (ruijie-datacom-lab)", the repository link and this licence |
| 🔒 **Same licence** | Derivatives must keep this licence; constraints may not be stripped before redistribution |

> Provided "AS IS", with no warranty of correctness or fitness. Before configuring real production devices, assess the risk and back up. Contact the author for commercial licensing.

![15 Version notes](assets/sec/15-en.svg)

### 🏷️ Version notes

| Version | Description |
| --- | --- |
| **v1.1** | Split into its own repository `network-ruijie`; single-project root layout; 22 distilled references, full three-level syllabus, hands-off loop, observation windows |
| **v1.0** | First release: full three-level syllabus coverage, externalized config, on-demand routing table (token saving) |

> Commands follow Ruijie RGOS standard syntax; advanced topics differ across versions and are marked "verify with `?` on the device".

---

<div align="center">

**Made with ❤️ by [白虬髯 (Bai Qiuran)](https://github.com/baiqiuran520)** · 署名-非商业性使用 · v1.1

</div>
