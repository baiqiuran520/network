# H3CSE-RS+ 官方教材蒸馏（15 篇 PDF）

> 来源：`_distill/text/pdf/SE_01~SE_15_*.txt`（H3CSE-RS+ 高级路由交换技术官方教材，Comware V7）。
> 每篇按「篇章主题与章节骨架 / 核心概念 / 关键配置命令 / 与 dengfm 实验对应」4 点提炼。
> 术语约定：**SVI = Vlanif = Vlan-interface**，三层交换机网关写在 `interface Vlan-interface <id>` 下。

---

## SE_01 园区网概述（第1篇，第1~3章）

**1. 篇章主题与章节骨架**：第1章企业网模型（IToIP、层级化模型、模块化架构）；第2章园区网网络模型发展历程（小型/中型/大型局域网、典型二/三级网络）；第3章典型园区网业务部署（高可靠、组播、语音、安全、网管）。

**2. 核心概念**：
- IT 系统发展三阶段：业务数字化→业务流程整合→面向战略；挑战为 IT 资源整合、IT 管理（内容/流量/安全/配置）、业务个性化。
- IToIP（IT on IP）= SOA 思想体现，四特性：**标准、融合、开放、智能**；基于 SOA 分基础设施层/服务层/应用层。
- 层级化模型三层：**接入层**（用户接入、接入控制、速率控制/分类/标记、少考虑冗余）、**汇聚层**（流量汇聚、复杂策略：路由/安全/QoS、必要冗余、常作网关）、**核心层**（高速交换、高冗余、不配复杂策略）。优点：结构清晰、易规划维护、稳定、可扩展。
- 核心层组网：双机主备、多机环网、多机 Full-Mesh；汇聚层双上行/路由备份；接入层单上行/双上行/交叉互连。备份技术 VRRP/STP/Smart Link；认证 802.1x/MAC/端口安全。
- 高可靠：STP/RRPP 消除环路、Smart Link 毫秒级倒换（配 Monitor Link 监控上行）、链路聚合扩容+备份、VRRP 网关冗余、多备份组+MSTP 负载分担、IRF 设备级 N+1。
- 组播：三层 PIM（RPF 检查）+ IGMP；二层 IGMP Snooping + 查询器 + MVR（基于 VLAN/基于端口的组播复制）；语音 Voice VLAN（OUI 识别）+ QoS + PoE；安全 802.1x/MAC/Portal/端口安全 + EAD 联动隔离；管理 SNMP/日志/集群堆叠/镜像/NTP。

**3. 关键配置命令**：本篇为概述，无具体命令；重在模型与技术选型。

**4. 与 dengfm 实验对应**：SE_01 是总纲，无独立实验；其列举的 STP/Smart Link/VRRP/IRF/组播/802.1x/SNMP/镜像/NTP 分别对应 SE_08 实验 5~20。

---

## SE_02 VLAN 技术（第2篇，第4~8章）

**1. 篇章主题与章节骨架**：第4章 VLAN 原理（802.1Q、划分方式、VLAN 信息传播）；第5章 VLAN 配置（端口/协议/IP 子网/MVRP）；第6章 VLAN 扩展（Private VLAN、Super VLAN+代理 ARP）；第7章 QinQ（基本/灵活/映射）；第8章 VLAN 路由（实现、交换机转发机制、本地/跨设备三层转发、Vlan-interface 配置与维护）。

**2. 核心概念**：
- 802.1Q 帧：在以太网帧插入 4 字节 Tag = **TPID(2B,0x8100) + TCI(2B)**；TCI 含 Priority、DEI、VID(12bit, 4094 个 VLAN)。802.1Q 链路类型：Access（不打标签）、Trunk（多 VLAN 带标签）、Hybrid。
- VLAN 划分：基于端口、基于协议（ipv4/ipv6/at 等）、基于 IP 子网、基于 MAC；VLAN 信息传播用 **MVRP**（基于 802.1ak，注册/声明动态 VLAN）。
- Private VLAN：Primary VLAN + Secondary VLAN（Isolate 隔离、Community 团体）；隔离端口间二层不通，均通过 Primary 上行。命令 `private-vlan primary` / `private-vlan secondary`。
- Super VLAN：多个 Sub VLAN 共享一个 Super VLAN 的网关 IP 与 Vlan-interface，节省地址；Sub VLAN 间通信靠**代理 ARP**。命令 `supervlan` / `subvlan`。
- QinQ（802.1ad）：在用户私网 Tag 外再封一层公网 Tag（双层 Tag）；基本 QinQ 全端口统一外层 Tag，灵活 QinQ 按内层 VLAN 分类/映射添加不同外层 Tag（`nest top-most vlan-id`）。
- VLAN 路由：三层交换机用 **Vlan-interface（SVI）** 作网关实现 VLAN 间路由；转发模型有精确匹配（二层 MAC 表）与最长匹配（三层 FIB）；一次路由、多次交换。

**3. 关键配置命令**：
`vlan 10`；`port Ethernet1/0/1`（VLAN 视图加端口）；`port link-type {access|trunk|hybrid}`；`port trunk permit vlan`；`protocol-vlan ipv4`；`ip-subnet-vlan ip x.x.x.x mask`；`mvrp enable`；`private-vlan primary` / `private-vlan secondary 2 3`；`supervlan` / `subvlan 2 3`；`nest top-most vlan-id <id>`；`interface Vlan-interface 10` + `ip address`；`display vlan` / `display vlan dynamic` / `display supervlan` / `display arp vlan 20`。

**4. 与 dengfm 实验对应**：SE_08 实验1 VLAN、实验2 MVRP、实验3 Private VLAN、实验4 VLAN 静态路由（Vlan-interface 作网关），直接对应本篇第5/6/8章。

---

## SE_03 生成树协议（第3篇，第9~12章）

**1. 篇章主题与章节骨架**：第9章 STP（802.1D）；第10章 RSTP（802.1w）；第11章 MSTP（802.1s）；第12章 STP 保护机制（BPDU 保护、根桥保护、环路保护、TC 保护）。

**2. 核心概念**：
- STP 作用：阻塞冗余链路消除二层环路（防广播风暴/MAC 学习错误），主链路故障时启用阻塞链路。
- 桥 ID = 桥优先级 + MAC 地址，**桥 ID 最小者为根桥**；端口角色：根端口（非根桥距根桥最近，按路径开销 Path Cost 选）、指定端口（每段由指定桥担任）、Alternate 端口（备份根/指定端口，阻塞）、Backup 端口。稳定时根端口/指定端口 Forwarding，Alternate Blocking。
- BPDU：网桥交互配置 BPDU 传递 STP 计算参数；端口状态转换含禁用/阻塞/侦听/学习/转发；TC（拓扑改变）处理会缩短 MAC 表老化时间。STP 不足：收敛慢（秒级）。
- RSTP：快速收敛，端口角色细化（根/指定/Alternate/Backup）+ 边缘端口（edged-port，接入终端立即转发）；P/A 协商；与 STP 兼容（802.1w 可回退 802.1d）。
- MSTP：引入**域（MST Domain）**与**多实例**，一个实例可映射多个 VLAN，各实例独立计算生成树，实现 VLAN 间负载分担；CIST/IST。
- 保护：BPDU 保护（边缘口收 BPDU 则关闭）、根桥保护（根口收优 BPDU 则阻塞）、环路保护（收不到 BPDU 阻塞防环）、TC 保护（抑制 TC 洪泛）。

**3. 关键配置命令**：
`stp global enable`；`undo stp enable`（端口）；`stp mode {stp|rstp|mstp|pvst}`；`stp priority 4096`（桥优先级）；`stp pathcost-standard {dot1d-1998|dot1t|legacy}`；`stp cost 200`；`stp port priority 16`；`stp timer hello/max-age/forward-delay`；`stp bridge-diameter 5`；`stp edged-port`；MSTP：`stp region-configuration` → `instance <id> vlan <list>` → `active region-configuration`，`stp instance <id> root primary`；`display stp [interface ...] [brief]`。

**4. 与 dengfm 实验对应**：SE_08 实验5 RSTP、实验6 MSTP，对应本篇第10/11章。

---

## SE_04 高可靠性技术（第4篇，第13~21章）★178KB 大文件

**1. 篇章主题与章节骨架**：第13章概述（链路/设备/堆叠备份）；第14章链路聚合；第15章 Smart Link & Monitor Link；第16章 RRPP；第17章 VRRP；第18章 IRF；第19章 MAD；第20章 M-LAG；第21章 BFD。

**2. 核心概念**：
- 链路聚合（Link Aggregation）：多物理链路捆绑为逻辑 Aggregation 组，带宽叠加+负载分担+链路备份；**LACP**（802.3ad）动态协商，分静态聚合与动态 LACP 模式，成员口 Selected/Unselected。
- Smart Link：双归属网络两条上行作备份组，主端口 Master/副端口 Slave，正常阻塞一条，故障毫秒级倒换；**角色抢占**（主链路恢复后重新抢占，`preemption mode role`）。Monitor Link 监控上行，上行全故障则关闭下行触发 Smart Link 倒换，二者配合。
- RRPP：专用于环网，正常阻塞环上一段，故障快速恢复被阻塞段，收敛比 STP 快、开销小；双链路故障会断网；_domain + ring-group_ 配置，无自动选举，配置须一致。
- **VRRP**：多物理三层设备虚拟成一台虚拟路由器，选举一个 **Master** 承担网关、其余 **Backup** 监控；主机以虚拟 IP 为网关。优先级高者为主（缺省 100），抢占模式；监视接口（track）跟踪上行，故障则降优先级触发倒换；状态机 Initialize/Backup/Master；网关在三层交换机配于 **Vlan-interface**。多备份组 + MSTP 可实现负载分担。
- **IRF**（智能弹性架构）：多台设备经堆叠链路虚拟成一台，1:N 冗余，Master 负责运行、Slave 同步备份，Master 故障自动选举新 Master（配置/数据已同步）；跨设备链路聚合实现负载分担。
- **MAD**（多活跃检测）：防 IRF 分裂后多 Master 冲突，检测机制有 **LACP MAD / BFD MAD / ARP MAD / ND MAD**；冲突时保留主、其余恢复为 Recovery 状态，故障恢复后重新合并。
- **M-LAG**：跨设备链路聚合（两台独立设备虚拟为 LAG 两端），设备级+链路级冗余；含角色计算、peer-link、keepalive、故障处理。
- **BFD**（双向转发检测）：毫秒级快速故障检测，与 VRRP/路由/IRF 等联动加速倒换。

**3. 关键配置命令**：
链路聚合：`interface Bridge-Aggregation 1` / `port link-aggregation group 1` / `lacp system-priority` / `link-aggregation load-sharing mode`；Smart Link：`smart-link group 1` → `port <iface> master|slave` → `preemption mode role`，`monitor-link group 1` → `port <iface> uplink|downlink`；RRPP：`rrpp enable` / `rrpp domain 1` / `rrpp ring-group 1`；VRRP：`interface Vlan-interface 10` → `vrrp vrid 1 virtual-ip 192.168.0.254` / `vrrp vrid 1 priority 120` / `vrrp vrid 1 preempt-mode` / `vrrp vrid 1 track <iface>` / `display vrrp`；IRF：`irf member 1 priority 10` / `irf-port 1/2` / `port group interface` / `irf-port-configuration active`；MAD：`mad bfd enable` / `mad ip address` / `mad lacp enable`；BFD：`bfd <name> bind peer-ip` / `discriminator local/remote` / `commit`。

**4. 与 dengfm 实验对应**：SE_08 实验7 链路聚合、实验8 Smart Link & Monitor Link、实验9 RRPP、实验10 VRRP、实验11 IRF、实验12 MAD，几乎逐章对应本篇；M-LAG/BFD 为扩展补充。

---

## SE_05 IP 组播（第5篇，第22~26章）

**1. 篇章主题与章节骨架**：第22章组播概述（概念/体系架构/模型）；第23章组播组管理协议（IGMPv2/v3、版本互操作、IGMP Snooping、组播 VLAN）；第24章组播转发机制（分发树、RPF）；第25章组播路由协议（PIM-DM/SM/SSM）；第26章配置与维护（三层/二层配置实例）。

**2. 核心概念**：
- 组播：目的 IP 为组播组地址（224.0.0.0/4），一对多高效传送；体系分组成员管理（IGMP）+ 组播路由（PIM）+ 二层 Snooping。
- 组播模型：**ASM**（任意源，基于 (*,G)）与 **SSM**（指定源，基于 (S,G)，用 IGMPv3/MLDv2）。
- IGMPv2：查询器/成员报告/离开组；IGMPv3 增加源过滤（INCLUDE/EXCLUDE 源）；IGMP Snooping 在二层监听 IGMP 报文维护组播转发表，需**查询器**维持成员关系；组播 VLAN 将组播流集中在同一 VLAN 传送再复制到用户 VLAN（基于 VLAN/基于端口 MVR）。
- 分发树：**SPT**（源树，树根为组播源，路径最优）与 **RPT**（共享树，树根为 RP 汇合点）。
- **RPF**（逆向路径转发）：据单播路由表检查组播报文入接口是否为到源/RP 的最优路径，通过则转发、否则丢弃，防环。
- PIM-DM：稠密模式，洪泛+剪枝，周期泛洪；PIM-SM：稀疏模式，RP 为核心，Join/Prune 建 RPT、SPT 切换，BSR 动态选举 RP；PIM-SSM：直接从 IGMPv3 获知源，无需 RP。

**3. 关键配置命令**：
`multicast routing-enable`（全局使能）；IGMP：`interface Vlan-interface 10` → `igmp enable` / `igmp version 3`；IGMP Snooping：`igmp-snooping enable` / `igmp-snooping querier`；组播 VLAN：`multicast-vlan <id>` / `igmp-snooping enable`；PIM：`pim dm` 或 `pim sm` / `pim bsr-boundary`；RP：`c-rp <iface>` / `static-rp <addr>` / `c-bsr <iface>`；`display igmp group` / `display pim routing-table`。

**4. 与 dengfm 实验对应**：SE_08 实验13 三层组播（PIM+IGMP）、实验14 二层组播（IGMP Snooping + 组播 VLAN）对应本篇第23/25/26章。

---

## SE_06 园区网安全技术（第6篇，第27~31章）★95KB

**1. 篇章主题与章节骨架**：第27章安全概述（威胁与防范）；第28章 AAA/RADIUS/TACACS+；第29章端口接入控制（802.1X、MAC 认证、端口安全）；第30章网络访问控制（EAD、Portal 认证）；第31章 SSH/SFTP。

**2. 核心概念**：
- 园区网安全威胁与防范：接入层身份认证防止非法接入，包过滤/MQC 控制流量路径。
- **AAA**：认证（Authentication）/授权（Authorization）/计费（Accounting）架构；**RADIUS**（UDP 1812/1813，认证与授权合一、加密仅密码字段）与 **TACACS+**（TCP 49，认证授权计费分离、全报文加密）；通过 radius scheme / domain / ISP 域调用。
- **802.1X**：基于端口的网络接入控制，Supplicant 客户端—Authenticator 设备—认证服务器（RADIUS），EAPOL 承载；受控端口非授权状态仅允许 EAPOL。
- **MAC 地址认证**：以 MAC 作用户名密码认证，简化客户端；**端口安全**（port-security）：限制端口 MAC 数量、静态/动态安全 MAC、违规动作（shutdown/restrict/protect），综合 802.1X/MAC 认证/Voice VLAN。
- **EAD**（端点准入防御）：客户端+iNode+交换机+iMC/EAD 服务器联动，健康检查不合规则隔离（下发隔离 VLAN/ACL），修复后放行。
- **Portal 认证**：HTTP 重定向推送认证页面，常用于无线/访客；**SSH**（加密远程登录，替代 Telnet）+ **SFTP**（加密文件传输）。

**3. 关键配置命令**：
AAA：`radius scheme <name>` → `server-type extended` / `primary authentication <ip>` / `key authentication cipher <key>`；`domain <name>` → `authentication radius-scheme <name>` / `authorization` / `accounting`；802.1X：`dot1x` / `dot1x port-method portbased`；MAC 认证：`mac-authentication`；端口安全：`port-security enable` / `port-security max-mac-count <n>` / `port-security port-mode autolearn` / `port-security intrusion-mode {shutdown|blockmac}`；SSH：`ssh server enable` / `rsa local-key-pair create` / `user <name> service-type ssh`；SFTP：`sftp server enable`。

**4. 与 dengfm 实验对应**：SE_08 实验15 端口接入控制（802.1X/MAC/端口安全）、实验16 网络访问控制（EAD/Portal）、实验17 SSH，对应本篇第29/30/31章。

---

## SE_07 园区网管理维护（第7篇，第32~38章）★123KB

**1. 篇章主题与章节骨架**：第32章综述；第33章 NQA；第34章 SNMP 及日志管理；第35章 LLDP；第36章镜像技术；第37章 NTP；第38章 Telemetry。

**2. 核心概念**：
- 管理维护目标：拓扑发现、设备管理、Trap 告警、日志集中、集群/堆叠简化管理、流量镜像监控、NTP 统一时间。
- **NQA**（网络质量分析）：测试例（test）—操作（operation）机制，探测时延/丢包/抖动，可与路由/VRRP 联动（track）；测试类型 ICMP/UDP/TCP/DNS 等。
- **SNMP**：NMS—Agent—MIB 架构，版本 v1/v2c/v3（v3 支持认证加密）；操作 Get/Set/Trap；日志（info-center）按通道输出到日志主机。
- **LLDP**（链路层发现协议，802.1ab）：邻居通过 LLDPDU 交换设备/端口能力信息（ chassis ID、port ID、system name 等），用于拓扑发现。
- **镜像**：端口镜像（本地）、远程镜像（跨设备，反射口/目的端口）、流镜像（按 ACL 流分类镜像）；源端口/目的端口，观察口不能加入聚合。
- **NTP**：层级时钟（stratum），客户端/服务器/对等体模式，统一全网时间使日志与 Trap 有序。
- **Telemetry**：基于 gRPC 的主动推送（订阅 Push 模式），相比 SNMP 轮询采样更高速、细粒度。

**3. 关键配置命令**：
NQA：`nqa entry <admin> <tag>` → `type icmp-echo` → `destination ip <addr>`，启动 `nqa schedule <admin> <tag> start-time now lifetime forever`；SNMP：`snmp-agent` / `snmp-agent community read <str>` / `snmp-agent sys-info version v3` / `snmp-agent target-host trap address udp-domain <ip> params securityname <str>`；日志：`info-center loghost <ip>`；LLDP：`lldp enable` / `display lldp neighbor-information`；镜像：`mirroring-group 1 local` → `mirroring-group 1 mirroring-port <iface> both` → `mirroring-group 1 monitor-port <iface>`；NTP：`ntp-service unicast-server <ip>` / `ntp-service enable`；Telemetry：`telemetry` / `subscription <name>` / `grpc` 相关。

**4. 与 dengfm 实验对应**：SE_08 实验18 SNMP、实验19 镜像技术、实验20 NTP，对应本篇第34/36/37章；NQA/LLDP/Telemetry 为补充。

---

## SE_08 实验指导书（第1篇配套实验，实验1~20）

**1. 篇章主题与章节骨架**：H3CSE-RS+（高级路由交换技术1）配套 20 个实验，每实验结构统一：实验内容与目标 / 组网图 / 设备器材 / 实验过程 / 命令列表 / 思考题。

**2. 核心概念（实验清单）**：
- 交换基础与 VLAN（实验1~4）：VLAN、MVRP、Private VLAN、VLAN 静态路由（Vlan-interface 作网关）。
- 生成树（实验5~6）：RSTP、MSTP（多实例与负载分担）。
- 高可靠（实验7~12）：链路聚合、Smart Link & Monitor Link、RRPP、VRRP、IRF、MAD。
- 组播（实验13~14）：三层组播、二层组播。
- 安全（实验15~17）：端口接入控制、网络访问控制、SSH。
- 管理维护（实验18~20）：SNMP、镜像技术、NTP。
- 覆盖 SE_02~SE_07 六篇理论，每实验均含「内容与目标/组网图/设备器材/实验过程/命令列表/思考题」六段，是理论知识的动手验证。

**3. 关键配置命令**：各实验命令列表与对应理论篇一致，如实验4 用 `interface Vlan-interface` 配网关、实验10 用 `vrrp vrid ... virtual-ip`、实验6 用 `stp region-configuration` / `instance ... vlan`；详见各篇第3点。

**4. 与 dengfm 实验对应**：本篇即 H3CSE-RS+ 官方实验手册，与 dengfm 基础/进阶实验在 VLAN、STP/MSTP、链路聚合、VRRP、组播、安全认证、SNMP/NTP 等主题高度重合，可作为 dengfm 对应实验的标准答案参考。

---

## SE_09 大规模网络路由概述（第2篇，第1~2章）

**1. 篇章主题与章节骨架**：第1章企业网模型（复用园区网模型）；第2章大规模网络路由技术概述（三层网络模型与路由技术、大规模网络对路由的需求）。

**2. 核心概念**：
- 三层网络模型与路由分工：接入层二层隔离广播，汇聚层网关+策略+路由聚合隔离拓扑变化，核心层高速转发+动态路由冗余。
- 大规模网络路由需求：**可扩展性**（层次化地址+路由聚合减少路由表）、**快速收敛**（动态路由+ECMP 负载分担）、**稳定性**（路由聚合隔离拓扑变化）、**可控性**（路由策略/过滤）。
- 网关置于汇聚层，核心与汇聚运行动态路由协议（OSPF/IS-IS/BGP），实现负载分担与冗余备份；汇聚层做路由聚合降低核心路由数量。

**3. 关键配置命令**：本篇为概述，无具体命令。

**4. 与 dengfm 实验对应**：无直接实验；是 SE_10~SE_14 路由篇的引子，对应 dengfm 进阶路由实验中 OSPF 多区域/路由聚合/ECMP 场景。

---

## SE_10 路由基础（第2篇，第3~6章）

**1. 篇章主题与章节骨架**：第3章路由控制与转发（控制/转发平面、路由表与 FIB、快速转发表）；第4章路由协议基础（分类、静态路由、动态协议、选择原则、协议比较）；第5章路由负载分担与备份；第6章路由聚合与 CIDR。

**2. 核心概念**：
- **控制平面**：路由协议/静态配置生成路由表（RIB）；**转发平面**：由路由表下发 **FIB**（转发信息库）+ **快速转发表**指导硬件高速转发；最长匹配原则。
- 路由分类：直连路由、静态路由、动态路由（IGP：RIP/OSPF/IS-IS；EGP：BGP）；管理距离/路由优先级（Direct 0、OSPF 10、Static 60、RIP 100、BGP 255 等），优先级小者优；同优先级比较开销（Metric）。
- 路由选择原则：先比优先级，再比开销，最长掩码匹配优先。
- 负载分担（等价多路径 ECMP）：多条等价路由同时转发；路由备份：浮动静态路由（提高优先级值作备份）。
- **路由聚合**：将多条连续网段聚合成一条（减少路由条目），RIP 支持自动/手动聚合；聚合可能产生环路，靠 Null0 黑洞路由避免。CIDR 无类域间路由 + VLSM 支持灵活掩码。

**3. 关键配置命令**：
`ip route-static <dest> <mask> <next-hop> [preference <n>]`（浮动静态路由 preference 大）；`ip route-static <dest> <mask> NULL 0`（防环黑洞）；`display ip routing-table` / `display fib`；RIP 聚合 `summary`；`undo rip split-horizon` 等。

**4. 与 dengfm 实验对应**：对应 dengfm 静态路由/默认路由、浮动静态路由备份、ECMP 负载分担类基础实验。

---

## SE_11 OSPF（第2篇，第7~9章）★84KB

**1. 篇章主题与章节骨架**：第7章 OSPF 基本原理（概述、分层结构、Router ID/网络类型、报文、邻居状态迁移、LSDB 更新）；第8章配置与优化 OSPF；第9章高级特性（虚连接、LSA 与路由选择、特殊区域、路由聚合、安全）。

**2. 核心概念**：
- OSPF：链路状态 IGP，基于 **SPF/Dijkstra** 算法；区域内用 LSA 描述拓扑，LSDB 同步后各自计算路由。
- **分层结构**：骨干区域 **Area 0** 负责区域间路由转发；非骨干区域必须与骨干连通，骨干自身也须连通。路由器角色：内部路由器、**ABR**（连接骨干与非骨干）、**ASBR**（引入外部路由）、骨干路由器。
- **Router ID**：32bit，手工配置优先，否则取 Loopback 最大 IP→物理接口最大 IP。
- **网络类型**：Broadcast（Ethernet，组播 224.0.0.5/6，选 DR/BDR）、NBMA（帧中继/ATM，单播手工邻居）、P2P（PPP，组播 224.0.0.5，不选 DR）、P2MP（需由其他类型强制改）。DR/BDR 选举：接口优先级高者优（0 不参与），相同比 Router ID 大者；选举非抢占。
- 五种报文：**Hello**（发现/维持邻居，组播 224.0.0.5）、**DD**（LSA 摘要）、**LSR**（请求 LSA）、**LSU**（发送 LSA）、**LSAck**（确认）。
- 邻居状态迁移：Down → Init（收到 Hello）→ 2-Way（双向通信，DR/BDR 选举）→ ExStart（主从协商 DD 序列号）→ Exchange（交换 DD）→ Loading（LSR/LSU）→ **Full**（LSDB 同步，邻接建立）。Hello/Dead 定时器须一致。
- **LSA 类型**：1 类 Router LSA（所有路由器，区域内直连链路）；2 类 Network LSA（DR 产生，广播/NBMA 网段）；3 类 Summary LSA（ABR 产生，区域间子网）；4 类 ASBR Summary LSA（ABR 产生，指向 ASBR 的 Router ID）；5 类 AS External LSA（ASBR 产生，外部路由）；7 类 NSSA LSA（NSSA 区域内外部路由）；11 类 Opaque（AS 范围）。
- **特殊区域**：Stub（不接受 4/5 类 LSA，用 3 类默认路由）、Totally Stub（仅默认路由）、NSSA（引入外部路由用 7 类，ABR 转 5 类）、Totally NSSA。
- **虚连接**（Virtual Link）：两台 ABR 经非骨干区域建立的逻辑通道，用于非骨干区不连骨干或骨干不连通；两端须配 `vlink-peer`。
- OSPF 路由选路优先级：区域内 > 区域间 > 外部 Type1 > 外部 Type2；聚合在 ABR（`abr-summary`）与 ASBR（`asbr-summary`）配置。

**3. 关键配置命令**：
`ospf 1 router-id <x.x.x.x>`；`area 0` → `network <ip> <wildcard>`；接口 `ospf cost <n>` / `ospf dr-priority <n>` / `ospf network-type {broadcast|p2p|nbma|p2mp}`；`default-route-advertise`；`stub [no-summary]` / `nssa`；`abr-summary <ip> <mask>` / `asbr-summary`；`vlink-peer <router-id>`；认证 `authentication-mode md5`；`display ospf peer` / `display ospf routing` / `display ospf lsdb` / `display ospf vlink`。

**4. 与 dengfm 实验对应**：对应 dengfm OSPF 单区域/多区域、邻居与邻接建立、DR/BDR 选举、LSA 分析、Stub/NSSA 特殊区域、路由聚合、默认路由下发、虚连接等核心实验。

---

## SE_12 IS-IS（第2篇，第10~12章）

**1. 篇章主题与章节骨架**：第10章基本概念（概述、分层、与 OSPF 比较）；第11章协议原理（OSI 地址、报文、网络类型、LSDB 同步、拓扑计算）；第12章配置 IS-IS（基本/单区域/多区域/高级/聚合与验证/次优路由/显示维护）。

**2. 核心概念**：
- IS-IS：ISO 提出链路状态 IGP，原为 CLNS 设计，后支持 IP（集成 IS-IS）；用 **LSP**（链路状态 PDU） flooding 同步 LSDB。
- **OSI 地址**：NSAP（网络服务接入点）；**NET**（网络实体标题）= 区域地址 + **System ID**(6B) + SEL(00)；同一区域内 System ID 唯一标识路由器。
- **分层**：Level-1（区域内路由，只维护 L1 LSDB，出区域交给最近 L1/L2）、Level-2（区域间路由，维护 L2 LSDB，组成骨干）、Level-1-2（同时维护 L1/L2 LSDB，类似 ABR）。
- 报文：IIH（Hello，建邻居）、LSP（链路状态）、CSNP（完全序列号报文，数据库同步）、PSNP（部分序列号，请求/确认）。
- 网络类型：广播网选 **DIS**（指定中间系统，类似 DR，无备份；优先级 64，LSP 由 DIS 周期 flooding）；点到点网不选 DIS。
- 与 OSPF 比较：IS-IS 基于 CLNS/TTL 大、区域边界在链路（非路由器）、仅 Level-2 骨干、扩展性强（TLV），适合运营商大规模网络。

**3. 关键配置命令**：
`isis 1`；`network-entity 10.0001.0001.0001.00`；`is-level {level-1|level-1-2|level-2}`；接口 `isis enable 1` / `isis circuit-level level-1|level-2` / `isis cost <value>`；`cost-style {narrow|wide|compatible}`；`auto-cost enable`；路由聚合 `summary <ip> <mask>`；验证 `authentication-mode md5`；`display isis route` / `display isis lsdb` / `display isis peer`。

**4. 与 dengfm 实验对应**：对应 dengfm IS-IS 单区域/多区域、Level-1/Level-2 邻居、DIS 选举、路由聚合与验证类实验。

---

## SE_13 控制 IGP 路由（第2篇，第13~16章）

**1. 篇章主题与章节骨架**：第13章路由过滤（概述、静默接口、地址前缀列表、filter-policy）；第14章路由策略（Route-policy 组成原理、配置、应用）；第15章路由引入（多协议、规划、配置）；第16章 PBR 策略路由（概述、配置、应用）。

**2. 核心概念**：
- 路由过滤工具链：**ACL** → **地址前缀列表（ip prefix-list）**（按网络号+掩码范围精确匹配，支持 `less-equal/greater-equal`）→ **filter-policy** → **Route-policy**。
- 静默接口（silent-interface）：不发送 OSPF/IS-IS 报文，用于连接用户侧，过滤路由发布。
- **filter-policy**：在路由协议接收（import）/发布（export）方向对路由过滤，可引用 ACL 或 prefix-list；RIP 可过滤整个路由表，OSPF/IS-IS 过滤 LSA 计算的路由（入路由表）。
- **Route-policy**：按 node 匹配（`permit|deny node <n>`），`if-match` 匹配条件（ACL/prefix-list/cost/tag 等），`apply` 修改属性（cost/tag/type 等）；按节点号从小到大匹配，一旦命中停止。
- **路由引入**（import-route）：多协议互通时把一种协议的路由引入另一种；需规划避免环路与次优路由，引入时用 route-policy 过滤并设 cost/tag。
- **PBR**（策略路由）：基于源地址/协议/端口等按策略转发，优先于路由表；用流分类（traffic classifier）→ 流行为（traffic behavior）→ 流策略（traffic policy）应用于接口，或用 `ip policy-based-route`。

**3. 关键配置命令**：
`ip prefix-list <name> [index <n>] {permit|deny} <ip> <mask> [less-equal <n>]`；`filter-policy {acl-number|prefix-list <name>|route-policy <name>} import|export`（协议视图，如 `[H3C-ospf-1] filter-policy ... import`）；`route-policy <name> {permit|deny} node <n>` → `if-match ip address prefix-list <name>` → `apply cost 100` / `apply tag 20`；`import-route {static|ospf|isis|bgp} [route-policy <name>]`；PBR：`traffic classifier <name>` → `if-match acl <n>`，`traffic behavior <name>` → `redirect next-hop <ip>`，`traffic policy <name>` → `classifier <name> behavior <name>`，接口 `traffic-policy <name> inbound`；`ip policy-based-route <name>`。

**4. 与 dengfm 实验对应**：对应 dengfm 路由过滤/route-policy 路由策略/路由引入/策略路由 PBR 类实验（prefix-list + filter-policy + route-policy 组合）。

---

## SE_14 BGP-4（第2篇，第17~21章）★112KB

**1. 篇章主题与章节骨架**：第17章 BGP 基本原理（概述、术语、消息与状态机、路由属性、选路规则）；第18章基本配置；第19章控制 BGP 路由（基本属性、过滤器）；第20章增强配置（对等体组、团体、聚合、反射与联盟、衰减、多出口）；第21章综合配置实例。

**2. 核心概念**：
- BGP：自治系统间 EGP 路由协议，TCP 179，路径矢量；EBGP（不同 AS）/IBGP（同 AS）；特点：丰富路由属性、强过滤策略、防环（AS_PATH）、增量更新、适合大规模。
- **五种消息**：Open（建连协商：版本/AS/Router ID/Hold Time）、Keepalive（保活+确认 Open）、Update（发布/撤销路由，携带属性）、Notification（错误通知并断连回 Idle）、Route-refresh（请求重发指定地址族路由）。
- **状态机 6 状态**：Idle → Connect（TCP 连接）→ OpenSent（发 Open）→ OpenConfirm（收 Keepalive）→ Established（邻居建立，交换 Update）；Active 为连接失败后的活跃重试态。
- 关键术语：对等体（Peer）、AS、Router ID、EBGP/IBGP、 next-hop（向 IBGP 发布需 `peer next-hop-local`）、 synchronization。
- **路由属性四类**：公认必遵（ORIGIN、AS_PATH、NEXT_HOP）；公认可选（LOCAL_PREF、ATOMIC_AGGREGATE）；可选传递（COMMUNITY、AGGREGATOR）；可选非传递（MED、CLUSTER_LIST、ORIGINATOR_ID）。
  - AS_PATH：经过 AS 的有序列表，防环+选最短；向 EBGP 通告加本地 AS，向 IBGP 不改。
  - LOCAL_PREF：本地优先级，越大越优，仅在 AS 内传播，控制出 AS 流量。
  - MED：多出口鉴别，越小越优，仅相邻两 AS 间传递，控制进入 AS 流量。
  - ORIGIN：i(IGP) > e(EGP) > ?(Incomplete)。COMMUNITY：团体属性（NO_EXPORT/NO_ADVERTISE 等）批量控制。
- **选路规则（顺序）**：①丢弃下一跳不可达；②Preferred-value 最大；③LOCAL_PREF 最高；④本地生成（network> import-route >聚合）；⑤AS_PATH 最短；⑥ORIGIN 最优（i>e>?）；⑦MED 最小；⑧EBGP>联盟 EBGP>联盟 IBGP>IBGP；⑨下一跳 Metric 最小；⑩CLUSTER_LIST 最短；⑪ORIGINATOR_ID 最小；⑫Router ID 最小；⑬对等体 IP 最小。
- 增强：**对等体组**（peer group 简化配置）、**路由反射器 RR**（reflector，打破 IBGP 全互联，CLUSTER_LIST/ORIGINATOR_ID 防环）、**联盟**（confederation 拆分大 AS）、**聚合**（aggregate 产生聚合路由）、**路由衰减**（dampening 抑制震荡路由）、团体属性、多出口部署。

**3. 关键配置命令**：
`bgp <as-number>`；`peer <ip> as-number <as>`；`network <ip> <mask>`；`import-route <protocol>`；`peer <ip> next-hop-local`；`peer <ip> reflect-client` / `reflector cluster-id`；`confederation id <as>` / `confederation peer-as <as>`；`aggregate <ip> <mask> [detail-suppressed]`；`default-med <n>`；`peer <ip> route-policy <name> import|export`；`ip community-list` / `apply community`；`dampening`；`group <name> internal|external` + `peer <ip> group <name>`；`display bgp peer` / `display bgp routing-table`。

**4. 与 dengfm 实验对应**：对应 dengfm BGP 邻居建立（EBGP/IBGP）、network/import 发布路由、next-hop-local、LOCAL_PREF/MED 选路、路由反射器、路由聚合、团体属性等进阶实验。

---

## SE_15 IPv6 基础（第2篇，第22~25章）

**1. 篇章主题与章节骨架**：第22章 IPv6 邻居发现（ND 协议、地址解析、无状态自动配置、ND 配置）；第23章 IPv6 路由协议（OSPFv3、IPv6 IS-IS、BGP4+）；第24章过渡技术（概述、隧道、NAT-PT）；第25章 SRv6（背景、原理、IGP 扩展、配置）。

**2. 核心概念**：
- **ND（邻居发现，RFC4861）**：ICMPv6 报文实现，五种：RS（路由请求）/RA（路由通告）/NS（邻居请求）/NA（邻居通告）/Redirect（重定向）；功能：地址解析（NS/NA 替代 ARP）、无状态地址自动配置 **SLAAC**（据 RA 前缀 + 接口 ID 生成地址）、重复地址检测 DAD、邻居可达性、默认路由发现。
- IPv6 地址：128bit，单播/组播/任播；链路本地地址 FE80::/10，全球单播 2000::/3；无状态自动配置（SLAAC）与 DHCPv6（有状态）。
- **OSPFv3**：基于 OSPF 改进支持 IPv6，按链路运行、Router ID 仍为 32bit、用链路本地地址作下一跳、新增 Link LSA/Intra-Area Prefix LSA、认证依赖 IPSec。
- **IPv6 IS-IS**：通过新增 TLV（IPv6 Reachability/Interface Address）支持 IPv6，与 IS-IS 共用拓扑。
- **BGP4+**：MP-BGP 通过 MP_REACH_NLRI/MP_UNREACH_NLRI 属性携带 IPv6 路由（地址族 IPv6）。
- **过渡技术**：双栈（Dual Stack）、**隧道**（手工配置 IPv6 over IPv4 隧道、GRE、6to4、ISATAP）、**NAT-PT**（网络地址转换-协议转换，IPv6/IPv4 互通，已逐步被 NAT64 取代）。
- **SRv6**（Segment Routing over IPv6）：源路由，用 **SID**（128bit IPv6 地址形式）= Locator（定位节点）+ Function（功能）+ Argument（参数）；Segment List 压入 IPv6 扩展头（SRH），中间节点按 SID 转发；IGP（IS-IS/OSPFv3）扩展发布 SID 信息，实现流量工程。

**3. 关键配置命令**：
`ipv6`；`interface Vlan-interface 10` → `ipv6 address 2001::1/64` / `ipv6 address auto`；`ipv6 nd ra enable` / `undo ipv6 nd ra halt`；OSPFv3：`ospfv3 1` → `router-id <x.x.x.x>`，接口 `ospfv3 1 area 0`；IPv6 IS-IS：`isis 1` → `network-entity ...` + `ipv6 enable`，接口 `isis ipv6 enable 1`；BGP4+：`bgp <as>` → `address-family ipv6` → `peer <ip> activate` / `network <ipv6/prefix>`；隧道：`interface Tunnel 0` → `tunnel-protocol ipv6-ipv4` / `source <ip>` / `destination <ip>` / `ipv6 address`；SRv6：`segment-routing ipv6` / `locator <name> prefix <ipv6-prefix>` / `opcode <n> ...`，IS-IS `segment-routing ipv6 enable`。

**4. 与 dengfm 实验对应**：对应 dengfm IPv6 基础类实验（IPv6 地址配置、ND/SLAAC、OSPFv3、IPv6 over IPv4 隧道）；SRv6 为进阶扩展。

---

## SE 理论→实验映射表

| 理论篇 | 主题 | SE_08 官方实验（1~20） | dengfm 实验对应 |
|---|---|---|---|
| SE_01 | 园区网概述/业务部署 | 总纲（无独立实验） | 各主题总览 |
| SE_02 | VLAN / VLAN 扩展 / VLAN 路由 | 1 VLAN、2 MVRP、3 Private VLAN、4 VLAN 静态路由 | VLAN 划分/Trunk/SVI 网关/Private VLAN 基础实验 |
| SE_03 | STP / RSTP / MSTP / 保护 | 5 RSTP、6 MSTP | STP/RSTP/MSTP 多实例负载分担实验 |
| SE_04 | 高可靠性（聚合/Smart Link/RRPP/VRRP/IRF/MAD） | 7 链路聚合、8 Smart Link & Monitor Link、9 RRPP、10 VRRP、11 IRF、12 MAD | 链路聚合、VRRP 网关冗余、IRF 堆叠类实验 |
| SE_05 | IP 组播 | 13 三层组播、14 二层组播 | PIM-DM/SM、IGMP Snooping 组播实验 |
| SE_06 | 园区网安全 | 15 端口接入控制、16 网络访问控制、17 SSH | 802.1X/端口安全、RADIUS 认证、SSH 实验 |
| SE_07 | 管理维护 | 18 SNMP、19 镜像技术、20 NTP | SNMP/日志、端口镜像、NTP 时间同步实验 |
| SE_08 | 官方实验指导书 | 实验1~20 全集 | dengfm 对应主题的标准配置参考 |
| SE_09 | 大规模网络路由概述 | 无 | 路由概览（引子） |
| SE_10 | 路由基础（RIB/FIB/静态/聚合/CIDR） | 无 | 静态路由/默认路由/浮动路由/ECMP 基础实验 |
| SE_11 | OSPF | 无（属第2篇，官方另有配套） | OSPF 单/多区域、邻居状态、LSA、特殊区域、聚合实验 |
| SE_12 | IS-IS | 无 | IS-IS 单/多区域、Level-1/2、DIS、聚合实验 |
| SE_13 | 控制 IGP 路由 | 无 | 路由过滤 prefix-list/filter-policy/route-policy/PBR 实验 |
| SE_14 | BGP-4 | 无 | BGP 邻居、选路（LP/MED）、反射器、聚合实验 |
| SE_15 | IPv6 基础 / SRv6 | 无 | IPv6 地址/ND/SLAAC/OSPFv3/隧道实验 |
