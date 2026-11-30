# H3CNE-RS+ 官方教材蒸馏（9 篇 PDF）

> 来源：`_distill/text/pdf/NE_01~NE_09_*.txt`（带 `[p页码]` 的课件式教材）。本文提炼知识骨架，不逐页复述。
> 术语统一：**SVI = Vlanif = Vlan-interface**；三层交换机上网关配在 **Vlan-interface**（虚拟三层 VLAN 接口）。

---

## NE_01 路由交换技术基础·实验指导书

1. **篇章主题与章节骨架**：配套实验手册，共 15 个实验 —— 实验1 网络设备基本操作；实验2 网络设备基本连接与调试；实验3 配置 VLAN；实验4 配置生成树；实验5 交换机端口安全技术；实验6 配置链路聚合；实验7 ARP；实验8 DHCP；实验9 IPv6；实验10 IP 路由基础；实验11 配置 OSPF；实验12 ACL 包过滤；实验13 配置 NAT；实验14 配置 PPPoE；实验15 综合组网。
2. **核心概念（实验任务）**：Console/Telnet 登录与系统/文件基本命令、FTP/TFTP 上传下载；ping/tracert 连通性检查与 debugging 调试；Access/Trunk 链路端口配置；STP 基本配置；802.1X 与端口隔离；静态链路聚合；ARP 表项观察与 ARP 代理；PCA 直接/经 DHCP 中继获取地址；IPv6 地址配置；路由表查看与静态路由；单区域/多区域 OSPF；基本/高级 ACL；Basic NAT、NAPT、Easy IP、NAT Server；PPPoE Server/Client；综合组网（内网/广域网/路由/安全部署）。
3. **关键配置命令**：本册为实验操作手册，命令与各理论篇一致（Console/Telnet、VLAN、STP、ACL、NAT、OSPF、PPPoE 等 Comware 命令分布见后续各篇）；每个实验固定结构为"实验内容与目标 → 组网图 → 设备与版本 → 实验过程 → 实验中的命令列表 → 思考题"。
4. **与 dengfm 实验的对应**：几乎是 dengfm 014–033 全部基础实验的原型 —— 015/016（实验1-2）、017–020（实验3-6）、021–024（实验8-9）、025–029（实验10-11）、030–033（实验12-14）、078（实验15 综合）。
   - 实验3 VLAN 含 Access/Trunk 两类任务；实验4 STP 基本配置；实验5 含 802.1X + 端口隔离；实验6 为静态链路聚合。
   - 实验7 ARP 含表项观察与 ARP 代理；实验8 DHCP 含直连获取与 DHCP 中继；实验11 OSPF 含单区域基本/增强及多区域。
   - 实验13 NAT 覆盖 Basic NAT、NAPT、Easy IP、NAT Server 四种；实验15 综合按内网、广域网、路由、网络安全四部分部署。
   - 实验1 五个任务：Console 登录、系统/文件基本命令、Telnet 登录、FTP 上传下载、TFTP 上传下载。
   - 实验2 用 ping（ICMP 回显）、tracert（TTL 超时）检查连通性，并用 debugging 观察调试信息。
   - 实验14 PPPoE 分 Server 与 Client 配置两端；实验12 ACL 分基本 ACL 与高级 ACL。

---

## NE_02 第1篇 计算机网络基础

1. **篇章主题与章节骨架**：第1章 计算机网络概述；第2章 OSI 参考模型与 TCP/IP 模型；第3章 局域网基本原理；第4章 IP 基本原理；第5章 TCP 和 UDP 基本原理。
2. **核心概念**：
   - 计算机网络 = 一组自治计算机互连的集合；功能含资源共享、综合信息服务、负载均衡与分布式处理；按地域/拓扑/交换方式分类；性能指标中**带宽与延迟**最重要。
   - OSI 七层、TCP/IP 四层；分层优点：开放标准接口、多厂商兼容、易理解与更新、模块化降低复杂度、便于排障；数据封装与层间关系。
   - 局域网分 LLC 与 MAC 子层；以太网因开放、简单、易部署而最广泛；千兆/万兆/超宽带以太网提升速率；802.11 WLAN。
   - IP 32 位地址分网络号+主机号、子网掩码；跨网段交默认网关由路由器转发；**ARP** 把 IP 解析为 MAC，**RARP** 反向解析；ICMP 定义网络层控制与消息；传输层 TCP 面向连接、UDP 无连接。
   - TCP 三次握手建连、校验和差错校验、序列号/确认/超时重传保可靠、**滑动窗口**做流控；UDP 简单、资源少、实时性强；两者用端口号标识上层应用。
3. **关键配置命令**：理论篇，无设备配置命令。
4. **与 dengfm 实验的对应**：014 IP 和 TCP 抓包分析（对应 OSI/TCP-IP、IP/ARP/ICMP、TCP 三次握手与滑动窗口等原理）。
   - 第1章还含网络演进、局域网/城域网/广域网、网络拓扑结构、电路交换与分组交换、标准化组织（ISO/IEEE/IETF 等）等背景知识。
   - 第3章以太网部分含介质、协商与仲裁机制（CSMA/CD），WLAN 遵循 802.11。
   - 第4章网络层还包括 RARP、IGMP 等协议及 IP 寻址基本原理；第5章含 TCP/UDP 报文结构与 TCP 连接建立/拆除过程。

---

## NE_03 第2篇 H3C 网络设备操作入门

1. **篇章主题与章节骨架**：第6章 路由器、交换机及其操作系统介绍；第7章 命令行操作基础；第8章 网络设备文件管理；第9章 网络设备基本调试。
2. **核心概念**：
   - 路由器基于三层 IP 地址转发、连接不同介质/子网并隔离广播、交换维护路由信息；交换机基于二层 MAC 交换帧；核心软件为 **H3C Comware**。
   - CLI 访问方式：Console 本地、AUX 本地/远程、Telnet、SSH、异步串口；命令视图分级，命令分读/写/执行三类，分级保护。
   - 文件系统管理启动软件包、配置文件（起始配置/当前配置）、日志；目录/文件/介质操作；指定启动文件升级操作系统；FTP/TFTP 远程加载系统文件。
   - 连通性：ping 用 ICMP 回显请求/应答，tracert 用 TTL 超时机制；debug 调试信息由**协议开关 + 屏幕开关**共同控制。
3. **关键配置命令**：
   - `system-view`；`interface GigabitEthernet 0/0`；`ip address 192.168.0.1 255.255.255.0`；`description`；`quit`；`interface Vlan-interface 1`（SVI）。
   - Telnet：`telnet server enable`；`user-interface vty 0 63`；`authentication-mode scheme`；`local-user ...`；`password { hash | simple }`；`service-type telnet`；`authorization-attribute user-role network-admin`。
   - SSH：`ssh server enable`；`protocol inbound ssh`；`public-key local create rsa`；`service-type ssh`。
   - 查看/调试：`display interface ...`、`display history-command`、`debugging ...`、`display`。
4. **与 dengfm 实验的对应**：015 Telnet 配置、016 H3C 配置管理、077 SSH（文件管理/启动升级对应 016 配置管理，ping/tracert 对应各实验通用验证）。

---

## NE_04 第3篇 配置局域网交换

1. **篇章主题与章节骨架**：第10章 以太网交换机工作原理；第11章 配置 VLAN；第12章 生成树协议；第13章 交换机端口安全技术；第14章 配置链路聚合；第15章 配置 WLAN。
2. **核心概念**：
   - 交换机依**源 MAC 地址学习**构建 MAC 地址表，依表转发/过滤帧；路由器或三层交换机的三层接口属独立广播域。
   - VLAN 限制广播范围，每个 VLAN 是一个广播域；IEEE 802.1Q 打标签区分 VLAN；端口链路类型 **Access / Trunk / Hybrid**。
   - STP 为消除路径回环，通过交换 **BPDU** 选举根桥、根端口、指定端口，阻塞其余端口，修剪成无环树；衍生 RSTP/PVST/MSTP。
   - 端口安全：**802.1X**（源于 802.11）是基于端口的网络接入控制协议，用于接入认证；端口隔离在 VLAN 内隔离端口。
   - 链路聚合：多个物理链路聚合成逻辑聚合组，增加带宽、提供可靠性、负载分担；分**静态聚合**与**动态聚合（LACP，基于 802.3ad）**；可 VLAN 级负载分担。
   - WLAN：FAT AP / 云 AP / AC+FIT AP 三种组网；FAT AP 本地配置，云 AP 云平台管理，FIT AP 由 AC 命令行配置。
3. **关键配置命令**：
   - VLAN：`vlan 10`；`port GigabitEthernet1/0/1`；`port link-type trunk`；`port trunk permit vlan 10 20`；`port trunk pvid vlan <id>`；`port link-type hybrid`；`port hybrid vlan <list> { tagged | untagged }`。
   - STP：`stp global enable`（全局启用）、接口下 `undo stp enable`（关闭某口 STP）、`stp mode { stp | rstp | pvst | mstp }`。
   - 聚合（静态）：`interface bridge-aggregation 1`（创建聚合口）；接口下 `port link-aggregation group 1`（加入聚合组）；查看 `display link-aggregation summary`（Mode: S 静态 / D 动态）。
4. **与 dengfm 实验的对应**：017 Vlan 和 Trunk、018 STP、019 交换机端口安全、020 链路聚合；进阶 055 Hybrid、057 VLAN 排错、058 Private VLAN、059/060 QinQ、061/062 VLAN 路由、063/064 MSTP、065/066 链路聚合排错。

---

## NE_05 第4篇 高级 TCP/IP 知识

1. **篇章主题与章节骨架**：第16章 IP 子网划分；第17章 DNS；第18章 文件传输协议；第19章 DHCP；第20章 IPv6 基础。
2. **核心概念**：
   - 子网划分缓解分类地址浪费；定长子网用同一掩码；**VLSM**（变长子网掩码）与 **CIDR**（无类域间路由）进一步提高地址利用率。
   - DNS：域名与 IP 的分布式映射；域名树结构、域名解析过程、递归/迭代两种查询方式、反向查询。
   - FTP 基于 TCP、C/S 模式、双 TCP 连接（控制 21、数据 20），两种传输模式、主动/被动两种数据方式；TFTP 基于 UDP、简单无认证、有重传机制。
   - DHCP 由 BOOTP 发展而来，C/S 架构，UDP 服务器 67/客户端 68；自动分配 IP/掩码/网关/DNS，租期管理提高效率；**DHCP 中继**使 DHCP 跨子网工作。
   - IPv6：地址 128 位（约 3.4×10^38），取消广播增加任播，增强安全性与 QoS；EUI-64 格式转换；邻居发现协议（NDP）实现地址解析、路由器发现、地址自动配置。
3. **关键配置命令**：
   - DNS：`ip host <hostname> <ip>`；`dns server <ip>`；`dns domain <name>`；`dns proxy enable`；`display dns server/domain`。
   - FTP/TFTP：`ftp server enable`；`local-user ... class manage`；`service-type ftp`；`ftp <server>` 客户端子命令 `get/put/ls/cd/binary/bye`；`tftp <server> { get | put } <file>`。
   - DHCP：`dhcp enable`；`dhcp server ip-pool <name>`；`network <addr>`；`gateway-list <ip>`；`dns-list <ip>`；`dhcp server forbidden-ip <ip>`；`expired day/hour`。
4. **与 dengfm 实验的对应**：021 IP 子网划分计算、022 DHCP、023 DHCP 中继、024 IPv6（FTP/TFTP 对应各实验系统文件传输辅助操作）。

---

## NE_06 第5篇 配置 IP 路由

1. **篇章主题与章节骨架**：第21章 IP 路由原理；第22章 直连路由和静态路由；第23章 路由协议概述；第24章 OSPF 基础。
2. **核心概念**：
   - 路由是指导 IP 报文发送的路径信息；路由表表项含目的地址/掩码、下一跳、出接口、度量值、优先级；错误路由造成路由环路。
   - 直连路由：接口配 IP 且物理/链路层 up 即入表；VLAN 间路由三种方式——多物理口、**单臂路由（802.1Q 子接口）**、三层交换机；三层交换机为每 VLAN 建虚拟三层 VLAN 接口（**SVI/Vlan-interface**），配 IP 即实现 VLAN 间路由。
   - 静态路由手工配置，适用简单拓扑；静态默认路由 `0.0.0.0/0`；黑洞路由指向 null 0；用 preference 实现路由备份与负载分担。
   - 路由协议（RIP/OSPF/BGP，传输层或应用层，计算维护路由）区别于可路由协议（IPv4/IPv6，网络层）；动态协议自动发现、计算并在拓扑变化时更新。
   - OSPF：链路状态协议，IP 协议号 89、组播发送；SPF 算法算最短路径、无环；DR/BDR 选举减少邻接关系；划分区域管理；收敛快、支持 VLSM、适用中小到大型网络。
3. **关键配置命令**：
   - 查看：`display ip routing-table [ <ip> [ mask ] | statistics ]`。
   - 静态路由：`ip route-static 10.1.0.0 255.255.255.0 10.2.0.1`；默认路由 `ip route-static 0.0.0.0 0.0.0.0 <next-hop>`；备份 `... preference 10`；黑洞 `... null 0`。
   - 单臂路由子接口：`interface GigabitEthernet0/0.2`；`vlan-type dot1q vid 2`；`ip address 10.1.2.1 255.255.255.0`。
   - OSPF：`router id <id>`；`ospf [ process-id ]`；`area <area-id>`；`network <ip> <wildcard>`；`ospf dr-priority <n>`；`ospf cost <value>`。
4. **与 dengfm 实验的对应**：025 单臂路由、026 三层交换、027 静态路由、028 RIP、029 OSPF；进阶 035/036 路由备份&聚合、037–040 OSPF 综合与排错、061/062 VLAN 路由。

---

## NE_07 第6篇 构建安全的分支网络

1. **篇章主题与章节骨架**：第25章 用访问控制列表实现包过滤；第26章 网络地址转换。
2. **核心概念**：
   - ACL 用于数据包识别，应用于包过滤防火墙、NAT、QoS 数据分类、路由策略与过滤、按需拨号；规则匹配顺序影响过滤结果。
   - **基本 ACL（2000-2999）按源 IP 过滤；高级 ACL（3000-3999）可按 IP、协议号、端口号等过滤**；另有二层 ACL（4000-4999）；配置位置应靠近源、避免不必要流量入网。
   - NAT 缓解 IPv4 短缺并提高安全性；私有地址段 10.0.0.0/8、172.16.0.0/12、192.168.0.0/16 在 Internet 不可路由。
   - NAT 类型：**Basic NAT** 一对一转换；**NAPT** 多对一（端口复用）；**Easy IP** 适用于出接口地址无法预知；**NAT Server** 使公网主机主动访问私网服务器；FTP 等应用需 **ALG** 处理。
3. **关键配置命令**：
   - ACL：`acl basic 2000`；`acl advanced 3000`；`rule [ id ] { deny | permit } source <ip> <wildcard>`；`rule deny ip source ... destination ...`；`packet-filter 3000 inbound`（接口下应用）；`display acl`；`match-order { config | auto }`。
   - NAT：`nat address-group 1`；`address 198.76.28.11 198.76.28.20`；接口下 `nat outbound <acl-number>`（Easy IP 用 `nat outbound <acl>` 不带地址组）；NAT Server 用 `nat server`。
4. **与 dengfm 实验的对应**：030 ACL 实验、031 NAT 实验。

---

## NE_08 第7篇 广域网接入和互连

1. **篇章主题与章节骨架**：第27章 广域网基本原理；第28章 配置 PPP；第29章 配置 PPPoE；第30章 SR 技术基础；第31章 配置 4G/5G。
2. **核心概念**：
   - WAN 对应 OSI 物理层/数据链路层/网络层；连接方式分裸光纤、专线、VPN。
   - PPP 是点到点链路层协议，支持同步/异步线路、验证与地址协商、易扩展；组成含 LCP/NCP；会话建立经链路建立（LCP）→认证→网络层协商（NCP）阶段。
   - PPP 两种验证：**PAP**（明文两次握手，客户端发起）与 **CHAP**（挑战-应答三次握手，更安全）。
   - PPPoE 将 PPP 帧封装在以太网帧中，用于宽带接入（AN/HG/AGG 架构）；分发现阶段与会话阶段，经虚拟模板（virtual-template）与拨号器（dialer）实现。
   - SR（Segment Routing）源于 IP/MPLS 转发难以满足广域网需求，适用于 SDN 场景实现业务定义网络；4G=LTE、5G=NR，全球统一频段/制式/无缝漫游，5G 超低时延高可靠。
3. **关键配置命令**：
   - PPP：`link-protocol ppp`；`ppp authentication-mode { pap | chap }`；`local-user <name> class network`；`password simple <pwd>`；`service-type ppp`；`ppp pap local-user <name> password simple <pwd>`；`ppp chap user <name>`；`ppp chap password simple <pwd>`；查看 `display interface Serial 1/0`、`display ppp mp`。
   - PPPoE Server：`interface virtual-template 1`；`pppoe-server bind virtual-template ...`；Client：`interface dialer 1`；`ip address ppp-negotiate`；`dialer bundle enable`；`dialer-group <n>`；接口 `pppoe-client dial-bundle-number <n>`。
4. **与 dengfm 实验的对应**：032 PPP 实验、033 PPPOE 实验；034 Segment Routing 演示实验（SR 章节）。

---

## NE_09 第8篇 网络技术发展

1. **篇章主题与章节骨架**：第32章 虚拟化技术基础；第33章 SDN 概述；第34章 NFV 概述。
2. **核心概念**：
   - 虚拟化：应对传统数据中心竖井式架构、扩容难、部署慢、运维成本高等挑战；分**计算虚拟化、存储虚拟化、网络虚拟化**，各有定义、分类与技术特点。
   - SDN：传统网络"分布控制、协同工作"，转发路径由各节点预配置决定、无法动态智能调整；SDN 起源于 **OpenFlow** 协议；架构分**控制层、转发层、应用层**；显著特点是**转控分离**与**开放可编程接口**（后者尤为重要），目标是让网络更快、更好、更简单。
   - NFV：利用虚拟化技术将各类网络设备功能运行在工业标准硬件上，是电信网络设备部署形态的革新；应对流量增长而收入承压、专用硬件空间/电力/维护成本高、业务交付慢等挑战；涉及相关标准组织与 H3C NFV 产品架构。
3. **关键配置命令**：理论篇，无设备配置命令。
4. **与 dengfm 实验的对应**：无直接对应基础实验；SDN/Overlay 思想与进阶 089 VXLAN、090 EVPN 相关（属后续 H3CSE/IE 内容）。
   - 虚拟化篇章从传统数据中心挑战切入（竖井式 IT 架构、扩容困难、部署缓慢、管理策略分散、运维成本上升），分别讲计算/存储/网络虚拟化的定义、分类与技术特点。
   - SDN 以计算机产业从软硬件一体化走向标准开放架构类比，说明转控分离与开放可编程接口的价值，目标是让网络"更快、更好、更简单"。
   - NFV 关注标准组织与 H3C NFV 产品/架构，核心是把专用设备功能迁移到工业标准硬件上运行。

---

## NE 理论→实验映射表

| 理论篇章 | 主题 | 对应 dengfm 实验编号 |
|---|---|---|
| NE_01 实验指导书 | 全套基础实验原型 | 014–033（全部基础实验） |
| NE_02 计算机网络基础 | OSI/TCP-IP、IP/ARP/ICMP、TCP/UDP 原理 | 014（IP 和 TCP 抓包分析） |
| NE_03 H3C 设备操作入门 | CLI/登录/文件管理/调试 | 015（Telnet）、016（H3C 配置管理）、077（SSH） |
| NE_04 配置局域网交换 | VLAN/Trunk、STP、端口安全、链路聚合、WLAN | 017、018、019、020；进阶 055、057–066 |
| NE_05 高级 TCP/IP | 子网划分、DHCP/中继、IPv6、FTP/TFTP、DNS | 021、022、023、024 |
| NE_06 IP 路由 | 直连/静态路由、单臂路由、三层交换、OSPF | 025、026、027、028、029；进阶 035–040、061–062 |
| NE_07 安全分支网络 | ACL 包过滤、NAT | 030（ACL）、031（NAT） |
| NE_08 广域网接入互连 | PPP、PPPoE、SR、4G/5G | 032（PPP）、033（PPPOE）、034（Segment Routing） |
| NE_09 网络技术发展 | 虚拟化、SDN、NFV | 无直接实验；相关 089（VXLAN）、090（EVPN） |

> 说明：014–033 为 dengfm 基础实验（H3CNE 对应层），034+ 为进阶/路由/交换/安全/VPN 专题实验；理论篇章与实验编号按主题对应，部分理论（如 DNS、WLAN、虚拟化）在 dengfm 中无独立实验。
