# H3CIE-RS+ 官方教材蒸馏（6 篇 PDF）

> 来源：`_distill/text/pdf/IE_01~IE_06`（课件式教材 + 排障手册）。仅提炼原文要点，不臆造。
> 通用排障闭环：现象观察→信息收集→经验判断与理论分析→列可能原因→逐项实施→文档化；配合"先 display 静态快照、后 debugging 动态变化"。

---

## IE_01 H3C网络规划与排障实验手册

**1. 篇章主题与章节骨架**
- 第1章"大中型网络排障案例"：1.1 案例说明（组网图/使用设备/组网要求/故障点/参考配置）；1.2 案例参考排障过程与思路（排障前准备/排障过程/排障整体总结）。
- 第2章"高可靠网络规划与部署"：拓扑与 IP 规划、可靠性配置、路由协议、业务、路由引入选路过滤、其他规划 → 查看与验证 → 实验扩展。
- 第3章"MPLS VPN 网络规划与部署"：拓扑 IP、VPN 规划、第一数据平面、第二/三数据平面 → 查看与验证 → 扩展。
- 第4章"VXLAN EVPN 网络规划与部署"：数据中心 EVPN、路由协议、业务、其他规划 → 查看与验证 → 扩展。

**2. 核心概念**
- 案例拓扑：A/B 两省企业广域网，5 台路由器 + 3 台交换机；业务 S(172.0.0.0/8)、Q(192.0.0.0/8) 负载分担与互访控制。
- 路由：广域 BGP（AS65131/65132），总部 OSPF10，广域 OSPF1 仅发布 LoopBack；RT1/RT2 配置为路由反射器。
- 可靠性：VRRP + MSTP 双实例（SW1/SW2 分业务主网关）、主备链路切换；安全：PPP 双向 CHAP、GRE over IPSec（分支二）、OSPF 认证与 silent-interface。

**3. 排障思路**
- 原文 10 个预置故障点：①PPP CHAP 用户名错/未启用认证；②MSTP 域名不统一、根桥实例错；③OSPF1 掩码错致 LoopBack 与 BGP 邻居异常；④业务网段未 silent-interface 出现 OSPF 报文。
- ⑤VRRP 实 IP 冲突、缺 Track、优先级错；⑥OSPF 认证应在 Tunnel 口而非物理口、进程未启用；⑦ip-prefix / IGP cost / 节点配置错；⑧未向 SW1/SW2 发布 OSPF 缺省路由。
- ⑨IPSec local/remote identity 错、policy 下发端口错；⑩BGP 缺路由过滤、未使能 RR、router-id 冲突。
- 总结两种思路："按需求逐项验证（遇山开山）"与"熟悉需求后自底向上（先链路层→网络层→安全可靠性，大多数情况更合理）"。

**4. 关键 display 验证命令**
- 二层/网关：`display vlan 101/102`（VLAN 与 tagged/untagged 口）、`display stp region-configuration` / `display stp root`、`display vrrp`、`display link-aggregation verbose`、`display m-lag summary/system/mad verbose`。
- 三层/路由：`display ip interface brief`（PPP/MP 状态）、`display ospf peer/interface/error/statistics error`、`display ip routing-table`、`display ip routing-table vpn-instance 1/2/vpn1`、`display bgp peer ipv4` / `display bgp routing-table ipv4`、`display route-policy`、`display acl 3001`。
- Overlay/其他：`display bgp l2vpn evpn`、`display interface Tunnel`、`display ipsec sa`、`display nat session verbose`、`display qos policy interface`。

---

## IE_02 H3C网络规划与排障基础知识

**1. 篇章主题与章节骨架**
- 第一讲"网络规划基础知识"：网络拓扑结构设计 / 容量、性能和收敛比规划设计 / 网络安全规划设计 / 网络管理规划设计。
- 第二讲"故障排除基础知识"：故障排除概述 / 常用故障诊断工具 / 故障排除常用方法 / 故障排除能力要求。

**2. 核心概念**
- 拓扑演进：星型→双星型(VRRP+STP，阻塞半带宽)→网关堆叠(IRF/DRNI，跨框聚合替代 STP)→M-LAG(控制面解耦)；园区核心/汇聚/接入三层（网关在汇聚），数据中心可两层 Spine-Leaf。
- WAN 全网状/部分网状/星形/分层星形；裸光纤/专线/VPN 按可靠性与成本取舍；区域规模受 ARP/MAC/路由表规格、带宽、端口数限制，规格使用率≤60%、端口带宽≤70%。
- 收敛比：园区可高（20:1），数据中心低（40G 骨干一般≤3:1）；安全：RADIUS/HWTACACS AAA、802.1x+EAD、VLAN/防火墙/物理三级隔离、SSH 替 Telnet+ACL、ARP/ND 防御、路由认证+静默接口、日志 syslog。
- 网管：统一命名（地点-逻辑位置-厂商-型号-编号）、编号与描述、带内/带外（DC 带外、园区带内）、SNMPv2c 推荐、超大规模分级网管。

**3. 排障思路**
- 故障分类：连通性问题（硬件/媒介/电源、配置错误、兼容性）与性能问题（拥塞、非最佳路由、供电不足、路由环路、不稳定）。
- 5 步流程：现象描述（时间/连续性/中断还是性能/影响地址）→信息收集（访谈、网管/display/debug、与基线比较）→经验判断列可能原因（一次只改一个变量）→实施排错并观察→文档化。
- 四类工具 ping/tracert/display/debugging；四种方法：分层、分块（配置分管理/端口/路由协议/策略/接入/其他）、分段（逐段缩小）、替换法。
- ping 判读：丢包=连通性问题；大时延=性能/拥塞；小包通大包不通=MTU/TCP MSS（以太网 MSS=1460，Overlay 需更小）；单向通=路由单通。tracert 发现负载分担路径差异与静态路由环路。

**4. 关键 display 验证命令**
- `display version`（版本/硬件/内存/启动，排障起点）、`display current-configuration` / `display saved-configuration`。
- `display interface brief` / `display interface` / `display interface link-info` / `display interface brief down`、`display ip interface`、`display ip routing-table`、`display debugging`。
- `reset counters interface` / `reset ip statistics` 清统计 → ping 触发 → display 复核错包；debugging 需 info-center enable + terminal debugging/monitor，定位后 `undo debugging xx`；`display logbuffer` 看拓扑变化。

---

## IE_03 H3C网络规划与排障（二层协议）

**1. 篇章主题与章节骨架**
- STP 规划与排障；STP 协议故障排除（含 MSTP）与 MSTP 排障案例；M-LAG 规划与排障及故障排除。
- VXLAN 规划与排障（基本概念、二三层转发）；VXLAN 数据中心互联（DCI）；VXLAN 查看及排障（常用命令、排障方法）。

**2. 核心概念**
- STP/RSTP/MSTP 阻塞端口消除二层环路；根桥选核心、另一核心备份，配根保护/环路保护/BPDU 保护与边缘端口。
- MSTP 兼容 STP/RSTP；同域需域名、实例、摘要一致（非 H3C 设备开 config-digest-snooping）。
- M-LAG 基于 P802.1AX 跨设备链路聚合，peer-link 跑 DRCP、Keepalive 检测，双归接入把可靠性从链路级提升到设备级；M-LAG+VRRP 心跳经 peer-link 传输需放通 VLAN。
- VXLAN 为 MAC-in-UDP 二层 VPN（VNI/VSI/VTEP）；DCI 隧道端点 ED 解封装后按目的网络重新封装实现跨数据中心互通。

**3. 排障思路**
- MSTP 6 类：①广播风暴（查全局/端口 stp enable、logbuffer 拓扑变化、stp history 中 Aged→调 stp timer-factor）；②无法快速迁移（边缘端口、模式改 MSTP、上游模式、双工）；③长期 Discarding（自环 debugging stp packet、根保护 ROOT-Protected、环路保护 LOOP-Protected 查单向链路/拥塞）。
- ④STP DOWN（BPDU 保护，区分对端交换机配错还是攻击）；⑤流量不稳定（状态/角色震荡，display stp tc 逐跳追溯 TC 源）；⑥域不一致（域配置、运行模式、摘要侦听）。
- M-LAG 3 类：系统无法建立（系统编号/MAC/优先级、peer-link 与 M-LAG 口配置一致性、Keepalive 参数）；业务流量不通（State UP 与 Peer 信息、MAD DOWN 是否为 No、ARP/MAC 同步）；VRRP 双主（系统状态→M-LAG 口→VRRP 配置→报文收发）。
- VXLAN 4 类：本地 MAC/ARP 异常（AC 口、VSI 状态、模式、软硬件限制）；远端异常（tunnel 状态/两端 IP/VSI-tunnel 绑定）；转发丢包（大包 MTU、错包/拥塞）；隧道不 UP（mode/源目 IP、地址重复、目的 IP 路由）。

**4. 关键 display 验证命令**
- STP：`display stp` / `display stp brief` / `display stp interface` / `display stp instance` / `display stp history` / `display stp abnormal-port` / `display stp down-port` / `display stp tc` / `display stp root` / `display stp region-configuration`、`display logbuffer`。
- M-LAG：`display m-lag system` / `display m-lag mad verbose` / `display m-lag keepalive` / `display m-lag summary` / `display m-lag verbose interface bridge-aggregation` / `display m-lag troubleshooting history`。
- VXLAN：`display vxlan tunnel`、`display interface tunnel`、`display l2vpn mac-address`、`display l2vpn vsi name XXX verbose`、`display interface vsi-interface XXX`、`display arp`、`display current-configuration interface XXX`。

---

## IE_04 H3C网络规划与排障（三层协议）

**1. 篇章主题与章节骨架**
- IPv4/v6 地址规划与设计；IGP 协议规划与排障（OSPF&IS-IS 路由控制、增强可靠性、进程/区域/Router ID 规划、故障排查）。
- BGP 协议规划与排障（BGP 简介、路由规划、增强可靠性、排障）。

**2. 核心概念**
- IP 规划 5 原则（唯一、连续、扩展、实意、节约），影响路由效率/性能/扩展性/管理；地址按用途分管理地址（LoopBack/32 位、核心用小地址）、互联地址（/30）、业务地址（网关统一末位）。
- IGP 选择：静态（简单拓扑）、RIP（防环差）、OSPF（机制完善最广泛）、IS-IS（TLV 易扩展、骨干网）。
- OSPF：进程/Router ID（v2 建议 LoopBack、v3 必须手工）/区域规划，6 类 LSA、Stub/Totally Stubby、FA 非零三条件、BFD 毫秒级探测、LFA/Remote LFA FRR、GR；IS-IS：System ID/Level-1-2/开销类型/cost-style。
- BGP 为路径矢量 EGP、TCP 179、AS_PATH/LOCAL_PREF/MED、RR/联盟；EBGP 用直连接口建邻、IBGP 用 LoopBack + connect-interface。

**3. 排障思路**
- OSPF 5 类：①无法形成邻居（接口未启用/静默口/ACL 拒绝 Hello 224.0.0.5/掩码/计时器/验证/区域 ID/从地址/NBMA 未指定邻居）；②邻接停滞（ATTEMPT=NBMA 邻居 IP 错；ExStart=MTU 不匹配、Router ID 重复；Exchange=路径 MTU 小于接口 MTU）。
- ③路由无法通告（从地址区域不同、ABR 脱离骨干或骨干分割、Stub/NSSA 限制、NSSA 多 ABR 仅大 Router ID 做 7→5 转换）；④路由无法加入表（网络类型不匹配、P2P 单边无编号、FA 有效性失败）；⑤SPF 重复计算（链路抖动、Router ID 重复）。
- IS-IS 3 类：无法建邻（接口故障/CPU 高/协议状态/同网段/MTU/System ID 冲突/Level/区域/认证）；路由学习异常（IP 表优先级、LSP 是否携带、开销类型一致、LSDB Seq Num 判冲突或丢包）；路由震荡。
- BGP 5 类：邻居无法建立（AS/地址、扩展 ping 源、TCP179 ACL、connect-interface、ebgp-max-hop、能力协商）；邻居中断（MTU、QoS 限速致大 Update 丢弃抑制 keepalive、拥塞）；路由无法发布（Established、IGP 精确匹配、引入与策略、IBGP 全连接）；路由无法接收（AS_PATH 等自环、迭代下一跳不可达、优先级、入口策略）；未选最优（MED/IGP Metric/Router ID 比较）。

**4. 关键 display 验证命令**
- `display ip routing-table`、`display ospf` / `display ospf interface` / `display ospf peer`（Full/2-Way、DR/BDR）/ `display ospf lsdb` / `display ospf statistics error`（Netmask/MTU mismatch 计数）。
- `display isis` / `display isis interface` / `display isis peer` / `display isis route`。
- `display bgp peer` / `display bgp peer ipv4 x.x.x.x verbose`（Established、state/event）/ `display bgp routing-table` / `display bgp group` / `display bgp paths`、`display current-configuration`；配合 `debugging ospf event/packet`、`debugging bgp open`、`reset bgp` 软复位。

---

## IE_05 H3C网络规划与排障（网络应用）

**1. 篇章主题与章节骨架**
- DHCP 规划与故障排查（简介/规划设计/常见故障/排障步骤/相关命令/案例）。
- VRRP 规划与故障排查（概述/规划设计/常见故障/排障步骤/相关命令/案例）。
- QoS 规划与故障排查（QoS 规划与设计：部署位置/处理顺序/优先级；QoS 故障排查：流量监管等）。

**2. 核心概念**
- DHCP Server/Relay/Snooping 三类应用；固定与动态地址段连续、租约一般一天、跨网段启用 Relay、避免双服务器与非法服务器、接层开 Snooping + ARP 绑定。
- VRRPv2 仅 IPv4、v3 支持 IPv4/v6 且 Comware V7 缺省 v3、v3 IPv4/v6 均不支持认证、通告间隔可不同、IPv4 v3 可负载均衡；规划含抢占+延时、认证、Track 监视上行接口（Negative 时降优先级）。
- QoS 含流分类/监管/整形/拥塞管理/拥塞避免，部署在拥塞点（互联网出口/运营商线路）；MQC（classifier+behavior+policy 应用到接口）与非 MQC。
- 优先级映射需接口信任；多 QoS 命中按"接口 QoS > VLAN QoS > 全局 QoS"；令牌桶 CIR/CBS/EBS。

**3. 排障思路**
- DHCP 4 类：①Server 无法分配（dhcp enable、地址池有可用地址、到网关路由可达、debugging）；②Relay 无法分配（两端启用 DHCP、server-address 配置、互达路由、Server 有对应网段地址池，Offer 单播须 Server→网关可达）。
- ③Snooping 后无法获取（先关 Snooping 对比确认、到合法 Server 方向配 trust）；④有地址但域名不通（确认从正确 Server 获取、DNS 正确、先 ping 实际 IP 再 ping 域名区分连通性与 DNS 故障）。
- VRRP 3 类：多主（ping 实 IP→版本一致→CPU 过高排查）；主从频繁切换（Track 被监视端口不稳致优先级变化，排查线路或用非抢占）；Log 配置错误（IP 冲突/虚 IP 不同/组 ID 不一致）。
- QoS：监管不生效查方向、ACL、if-match 规则、CIR/CBS/EBS 参数。

**4. 关键 display 验证命令**
- `display current-configuration`、`display dhcp server pool` / `display dhcp server free-ip` / `display dhcp server ip-in-use`、`display dhcp relay server-address`。
- `display dhcp snooping` / `display dhcp snooping trust` / `display dhcp snooping binding`、`display ip routing-table`、`debugging dhcp snooping packet`。
- `display vrrp` / `display vrrp verbose`（State/Priority/抢占延迟/Track）/ `display cpu-usage` / `display track 1` / `display logbuffer`。
- `display qos car interface` / `display qos policy interface` / `display qos queue ... interface` / `display traffic classifier` / `display acl all`。

---

## IE_06 H3C网络规划与排障（Overlay 网络）

**1. 篇章主题与章节骨架**
- GRE VPN 规划与排障；IPSec VPN 规划与排障。
- MPLS L3VPN 规划与排障（单域/跨域 Option A/B/C、多域分层运营商场景）。
- EVPN VXLAN（MPLS VPN 类型、EVPN 概念术语、起源模型、EVPN 组网中的 M-LAG 应用及故障处理机制）。
- SRv6 VPN 部署演进（基本原理、应用实现、骨干/城域部署）。

**2. 核心概念**
- GRE 最简单三层隧道、IP 协议号 47，4 字节 GRE 头 + 20 字节外层 IP = 多占 24 字节。
- IPSec 介于网络层与传输层，AH/ESP 封装，IKE 动态协商 SA（IKEv2 简化交互），提供完整性/真实性/机密性/防重放。
- MPLS L3VPN 单域用 MP-BGP 交换 VPNv4 路由与私网标签、LDP 生成公网标签，RD/RT 隔离；跨域 Option A（标签不连续、ASBR 当 CE）/B（ASBR 间 MP-BGP，ASBR 压力）/C（端到端路径调度，配置复杂）；私网标签按每路由/每下一跳/每 VPN 实例分配，POP/POPGO 转发。
- EVPN 作为 VXLAN 控制平面（MP-BGP EVPN 路由自动发现 VTEP、发布主机信息抑制泛洪），EVI/ES/ESI，EVPN+M-LAG 两台 VTEP 共享虚拟 VTEP 地址、peer-link 可为以太聚合或 VXLAN 隧道；SRv6 VPN 控制面 MP-BGP、数据面 SRv6，BE（仅 PE 发布 Locator，简单）vs TE（SRH SID List + Color 引流、控制器下发、主备与负载分担），End.DT4 SID 匹配 VPN 实例。

**3. 排障思路**
- GRE 5 步：Tunnel 源目 IP 参数 → 外层 IP 可达（ping/tracert+路由表）→ 两端 key 一致 → 两端路由表指向 Tunnel → MTU（降为 1476 时调 Tunnel MTU 1500 或 `tcp mss 1436`）；典型故障：隧道不 UP、大包不通、一端 UP 一端 DOWN。
- IPSec 5 步：外层 IP 可达 → Security ACL 互为镜像（否则 SA 协商失败）→ ACL 模式一致（V3 每 ACL 一个 SA、V5/V7 每规则一个 SA）→ 安全提议一致 → 预共享密钥相同。
- IPSec 其它：ESP 隧道模式多约 40 字节，MTU1500 时原始报文≤1460；小包通大包不通基本判定 MTU/MSS；案例：ping 通、IKE Phase1 正常 Phase2 失败，debug ike 发现 Security ACL 未镜像。
- MPLS/EVPN/SRv6 侧重规划设计与可靠性故障处理机制（AC/隧道故障走 peer-link、上行故障逃生链路、peer-link+Keepalive 双故障），验证侧重路由/标签/隧道状态。

**4. 关键 display 验证命令**
- `display interface Tunnel 0`（source/destination、UDP_VXLAN/IP、MTU）、`display current-configuration`、`display ip routing-table`、`display ospf peer` / `display ospf lsdb summary` / `display ospf lsdb ase`。
- `display ike sa`（flag 应为 RD/ST）、`display ipsec sa` / `display ipsec sa brief`、`debugging ike` / `debugging ipsec`。
- `display bgp routing-table vpnv4 x.x.x.x`、`display ip routing-table vpn-instance`、`display evpn routing-table`（查 VPN 实例关联 L3VNI）、`display bgp l2vpn evpn`、`display vrrp`。

---

## 分层排障方法论总表

| 层次 | 典型故障（原文要点） | 关键定位 display / 工具命令 | 修复方向 |
|---|---|---|---|
| 物理层 | 端口 down：电缆、连接头、信号电平、编码、时钟、组帧问题 | `display interface`（物理状态、CRC/input errors）、`display interface brief down`（down 原因）、`reset counters interface` 清计数后 ping 复核 | 换线缆/模块、检查时钟与速率双工、排除供电不足；替换法验证 |
| 二层 STP/MSTP、M-LAG | 环路广播风暴、端口无法快速迁移、长期 Discarding、STP DOWN、流量不稳、MSTP 域不一致；M-LAG 系统无法建立/流量不通/VRRP 双主 | `display stp`（brief/instance）、`display stp interface/history`、`display stp abnormal-port`（ROOT/LOOP-Protected）、`display stp down-port`（BPDU-Protected）、`display stp tc/root/region-configuration`、`display logbuffer`、`display m-lag system/summary/keepalive/mad verbose` | 统一域名/实例/模式，正确设置根桥与备份根桥、边缘端口与各类保护；核 peer-link/Keepalive 参数与配置一致性，处理 MAD down |
| 二层 VXLAN/EVPN | VTEP 隧道不 UP、本地/远端 MAC/ARP 学习异常、转发丢包（大包不通） | `display vxlan tunnel`、`display interface tunnel`、`display l2vpn mac-address`、`display l2vpn vsi name XXX verbose`、`display interface vsi-interface XXX`、`display arp`、`display bgp l2vpn evpn`、`display evpn routing-table` | 核 tunnel mode/源目 IP、地址重复、目的 IP 路由、VSI-tunnel 绑定、AC 配置与软硬件限制；MTU/MSS 调整 |
| 三层 IP/IGP/BGP | 地址掩码错、路由环路；OSPF 邻居不成/停滞 ExStart/路由不入表/SPF 重算；IS-IS 邻居与路由震荡；BGP 邻居中断/路由不收发/非最优 | `display ip routing-table`、`display ospf peer/interface/lsdb/statistics error`、`display isis peer/route`、`display bgp peer [verbose]`、`display bgp routing-table/paths`、`ping -a`、`tracert`、`debugging ospf/bgp` | 改掩码/区域/计时器/认证/Router ID，ABR 与骨干连通、FA 有效；BGP 核 AS/ebgp-max-hop/TCP179/策略/IBGP 全连接/选路属性 |
| 应用 DHCP/VRRP/QoS | Client 拿不到地址、Snooping 后异常、域名不通；VRRP 多主/频繁切换；QoS 监管不生效 | `display dhcp server pool/free-ip`、`display dhcp relay server-address`、`display dhcp snooping trust/binding`、`display vrrp verbose`、`display cpu-usage`、`display track`、`display qos car interface`、`display qos policy interface` | 启用 dhcp、补地址池/路由、配 trust、校 DNS；统一 VRRP 版本/参数、修 Track 线路或改非抢占；核 QoS 方向/ACL/if-match/令牌桶参数 |
| Overlay GRE/IPSec/MPLS L3VPN/SRv6 | Tunnel 不 UP、大包不通、一端 UP 一端 DOWN；IPSec Phase2 协商失败；VPNv4 路由/标签异常 | `display interface Tunnel`、`display ike sa`（RD/ST）、`display ipsec sa`、`display bgp routing-table vpnv4`、`display ip routing-table vpn-instance`、`display ospf lsdb`、`debugging ike/ipsec` | 核源目 IP/外层可达/key/指向 Tunnel 的路由、MTU/TCP MSS；Security ACL 镜像与模式、安全提议与预共享密钥；核 RD/RT、MP-BGP 邻居与 LDP 公网标签、Locator/SID |
| 贯穿全程的方法论 | 复杂故障范围过大、原因难收敛 | 分层法（物理→链路→网络→应用→Overlay）、分块法（按配置块）、分段法（逐段 ping/tracert）、替换法；先 display 快照后 debugging 动态 | 自底向上：先链路层连通→网络层连通→可靠性/安全；一次只改一个变量，验证后文档化；ping 判读：丢包=连通性、时延大=拥塞、小通大不通=MTU/MSS |
