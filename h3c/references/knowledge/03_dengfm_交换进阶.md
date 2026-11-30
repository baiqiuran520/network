# dengfm 交换进阶实验蒸馏（057-078）

> 来源：邓方鸣-在线云识（dengfm.com），H3C Comware V7。术语统一：SVI = Vlan-interface（三层网关接口），网关在交换机上即 Vlan-interface，不与单臂路由（子接口）混称。

## 057 VLAN 排错实验

**1. 目的**：排查 Hybrid/Trunk 配置故障，使 Vlan10、Vlan20 均能访问 Vlan30、但两者之间不能互访。
**2. 拓扑设备**：SW1/SW2 两台交换机；PC4∈Vlan10、PC5∈Vlan20、PC6∈Vlan30；连接 PC 口应为 Hybrid，交换机互联口应为 Trunk。
**3. 关键配置**：原文仅给需求（故障已预埋），核心判据为 Hybrid 口 `port hybrid vlan X untagged/tagged` 与 Trunk 放行列表需精确：Vlan10/20 的 untag 口只带自身 tag，Vlan30 口可带 10、20、30。
**4. 验证与预期**：`display vlan` / `display interface brief` 看端口链路类型与 VLAN 归属；PC4、PC5 均能 ping 通 PC6，PC4 与 PC5 互 ping 不通。
**5. 易错/排错**：故障现象→定位→修复思路：先 `display vlan` 核对端口 PVID 与 tagged/untagged 列表；若 Vlan10/20 互通，多为 Vlan30 Hybrid 口误带双方 tag 或 Trunk 放行过宽；若都 ping 不通，多为 Trunk 未放行对应 VLAN。注意原文未附排错报告正文（拓扑下载型），需自行完成报告。

## 058 Private VLAN 实验

**1. 目的**：用 Private VLAN 实现 Secondary VLAN 对上行设备不可见（VLAN 复用），使 PC3/PC4 都以 Vlan100 访问 PC5。
**2. 拓扑设备**：SW1、SW2；SW1 上 Primary=Vlan30，Secondary=Vlan10/20；G1/0/3 接上行（promiscuous），G1/0/1 接 PC3(Vlan10)、G1/0/2 接 PC4(Vlan20)；SW2 G1/0/1、G1/0/2 Access 加入 Vlan100。
**3. 关键配置**：
```
[SW1-vlan30]private-vlan primary
[SW1-vlan30]private-vlan secondary 10 20
[SW1-GigabitEthernet1/0/3]port private-vlan 30 promiscuous
[SW1-GigabitEthernet1/0/1]port access vlan 10
[SW1-GigabitEthernet1/0/1]port private-vlan host
[SW1-GigabitEthernet1/0/2]port access vlan 20
[SW1-GigabitEthernet1/0/2]port private-vlan host
[SW2-vlan100]port g1/0/1
[SW2-vlan100]port g1/0/2
```
**4. 验证与预期**：PC3、PC4 均 `ping 192.168.1.1` 通（5 个 ICMP  reply 无丢包）。
**5. 易错/排错**：原理关键点——SW1 的 promiscuous 口发出帧一律剥离 tag，SW2 收到无 tag 帧后按 Access 口重新打上 Vlan100 tag；务必先 `port access vlan` 再 `port private-vlan host`，上行口用 `promiscuous` 而非 host。

## 059 基本 QinQ 实验

**1. 目的**：在 SW1/SW3 配置基本 QinQ，为 VLAN10 的帧打上 VLAN100 外层 Tag、发出时剥离，实现两端 VLAN10 互通。
**2. 拓扑设备**：SW1、SW2、SW3、SW4、SW5；SW4/SW5 Access 接 PC∈VLAN10、上行 Trunk；SW1 G1/0/1 接 SW4、G1/0/2 接 SW2；SW3 G1/0/2 接 SW5、G1/0/1 接 SW2；SW2 G1/0/1-2 中转。
**3. 关键配置**：
```
[SW1]vlan 100
[SW1-GigabitEthernet1/0/1]port link-type trunk
[SW1-GigabitEthernet1/0/1]port trunk permit vlan 100
[SW1-GigabitEthernet1/0/1]port trunk pvid vlan 100
[SW1-GigabitEthernet1/0/1]qinq enable
[SW1-GigabitEthernet1/0/2]port trunk permit vlan 100
（SW3 的 G1/0/2 同样配 pvid 100 + qinq enable；SW2 两口 trunk permit 100）
```
**4. 验证与预期**：在 SW1-SW2 链路抓包，PC6 ping PC8 的 ICMP 帧同时带 VLAN10（内层）与 VLAN100（外层）两层 Tag。
**5. 易错/排错**：QinQ 接口必须同时满足 `trunk pvid vlan 100` + `qinq enable`，缺一不可；中间 SW2 只需透传外层 VLAN100，无需识别 VLAN10。

## 060 灵活 QinQ 实验

**1. 目的**：用 VLAN Mapping 实现灵活 QinQ：VLAN10→VLAN100、VLAN20→VLAN200 外层 Tag，实现两端 VLAN10/20 分别互通。
**2. 拓扑设备**：SW1、SW2、SW3、SW4、SW5；SW4/SW5 上 PC6/PC8∈VLAN10、PC7/PC9∈VLAN20；SW1 G1/0/1 接 SW4、G1/0/2 接 SW2；SW3 G1/0/2 接 SW5、G1/0/1 接 SW2。
**3. 关键配置**：
```
[SW1-GigabitEthernet1/0/1]port link-type hybrid
[SW1-GigabitEthernet1/0/1]port hybrid vlan 10 20 tagged
[SW1-GigabitEthernet1/0/1]port hybrid vlan 100 200 untagged
[SW1-GigabitEthernet1/0/1]vlan mapping nest single 10 nested-vlan 100
[SW1-GigabitEthernet1/0/1]vlan mapping nest single 20 nested-vlan 200
[SW1-GigabitEthernet1/0/2]port trunk permit vlan 100 200
（SW3 G1/0/2 同配；SW2 两口 trunk permit 100 200）
```
**4. 验证与预期**：抓包看 PC6 ping PC8 带 VLAN10+VLAN100，PC7 ping PC9 带 VLAN20+VLAN200。
**5. 易错/排错**：映射口必须是 Hybrid，内层 VLAN tagged、外层 VLAN untagged 放行；`vlan mapping nest single` 的 `nested-vlan` 是外层分配的 VLAN，方向写反会导致映射失效。

## 061 VLAN 路由实验

**1. 目的**：用 Vlan-interface（SVI）三层接口 + OSPF 实现跨交换机 VLAN 互通。
**2. 拓扑设备**：SW1-SW4 四台；每台只创建本端互联 VLAN，接口配 Access 加入对应互联 VLAN（SW1: Vlan10/20；SW2: Vlan10/30；SW3: Vlan20/40；SW4: Vlan30/40）。
**3. 关键配置**：
```
[SW1]interface Vlan-interface 10
[SW1-Vlan-interface10]ip address 100.1.1.1 24
[SW1]interface Vlan-interface 20
[SW1-Vlan-interface20]ip address 100.2.2.1 24
[SW1]ospf router-id 1.1.1.1
[SW1-ospf-1]area 0
[SW1-ospf-1-area-0.0.0.0]network 100.1.1.0 0.0.0.255
[SW1-ospf-1-area-0.0.0.0]network 100.2.2.0 0.0.0.255
[SW1-ospf-1-area-0.0.0.0]network 1.1.1.1 0.0.0.0
```
**4. 验证与预期**：`display ospf peer` 邻居 Full，`display ip routing-table` 有全网网段，PC 跨 VLAN 可互通。
**5. 易错/排错**：关键陷阱——互联口设为 Trunk 会因 Vlan1 与其他 VLAN 成环被 STP 阻塞导致路由不通，故每台交换机只建本端互联 VLAN、接口配 Access；三层网关是 Vlan-interface，不是单臂路由子接口。

## 062 VLAN 路由排错实验

**1. 目的**：排查 VLAN/Trunk/OSPF 配置故障，使全网互通且 SW1-SW2 只通过 Vlan30 建邻居、业务网段不出现 OSPF 报文。
**2. 拓扑设备**：SW1、SW2、上行路由器；Vlan10/20 业务、Vlan30 为 SW1-SW2 互联、Vlan100/200 为上联路由器互联；SW1-SW2 链路为 Trunk 放行业务+互联 VLAN。
**3. 关键配置**：原文仅给需求（排错型，拓扑下载）。修复方向：`interface Vlan-interface X` 配 IP，Trunk 放行业务 VLAN 与 Vlan30；OSPF 只在 Vlan30 激活，业务 VLAN 用 `silent-interface` 抑制协议报文。
**4. 验证与预期**：`display ospf peer` 确认邻居仅经 Vlan30 建立；`display ospf interface` / 抓包确认 Vlan10/20 无 OSPF 报文；全网互通。
**5. 易错/排错**：故障现象→定位→修复：若业务 VLAN 出现邻居，是未配置 silent-interface；若邻居建不起来，多为 Trunk 未放行 Vlan30 或 Vlan-interface IP 配错。原文未附排错报告正文，需自行完成。

## 063 MSTP 实验

**1. 目的**：多区域 MSTP 配置 + 主备根网桥，实现防环与负载分担。
**2. 拓扑设备**：7 台，3 个 MST 域——h3c1(SW1/2/3)、h3c2(SW4/5/6)、h3c3(SW7 单台)；全互联口 Trunk。
**3. 关键配置**：
```
[SW1]stp region-configuration
[SW1-mst-region]region-name h3c1
[SW1-mst-region]revision-level 1
[SW1-mst-region]instance 1 vlan 10 20
[SW1-mst-region]instance 2 vlan 30 40
[SW1-mst-region]active region-configuration
[SW1]stp instance 1 root primary
[SW1]stp instance 2 root secondary
[SW2]stp instance 1 root secondary
[SW2]stp instance 2 root primary
```
h3c2：SW4/5/6 配置一致（域名 h3c2，instance1 vlan10、instance2 vlan30）；SW4 inst1 primary/inst2 secondary，SW6 inst1 secondary/inst2 primary。h3c3：SW7 域名 h3c3，inst1 vlan20、inst2 vlan40，单台无需主备根。
**4. 验证与预期**：`display stp region-configuration` 看域名/修订级/实例映射；`display stp instance 1/2` 看根桥 ID，确认各实例主备根符合规划、端口状态 FORWARDING/DISCARDING 正确。
**5. 易错/排错**：同一 MST 域三要素必须完全一致——域名、修订级别、实例与 VLAN 映射，否则被判为不同域；配置后必须 `active region-configuration` 才生效；主备根用 `root primary/secondary`（系统自动调优先级），不是手填 priority。

## 064 MSTP 排错实验

**1. 目的**：排查 MSTP 故障，用单域双实例对 Vlan10/20 与 Vlan30/40 做负载分担并防环。
**2. 拓扑设备**：多台交换机同处 MST 域 h3c、revision 1；Instance1 映射 Vlan10/20，Instance2 映射 Vlan30/40；SW1 为 inst1 主/inst2 备，SW2 为 inst2 主/inst1 备。
**3. 关键配置**：原文仅给需求（排错型）。修复方向：`stp region-configuration` 配置 `region-name h3c`、`revision-level 1`、`instance 1 vlan 10 20`、`instance 2 vlan 30 40` 并 `active region-configuration`；再配 `stp instance 1 root primary/secondary` 等。
**4. 验证与预期**：`display stp` / `display stp instance 1` / `display stp instance 2` 核对根桥、指定/根端口；`display stp region-configuration` 核对域名与映射一致。
**5. 易错/排错**：故障现象→定位→修复：若某 VLAN 仍被阻塞或环路，先查是否漏 `active region-configuration`、各交换机域名/修订级/映射是否一致；若负载分担失效，查主备根是否按 SW1=inst1 主、SW2=inst2 主规划。原文未附排错报告正文，需自行完成。

## 065 链路聚合实验

**1. 目的**：配置动态链路聚合，并用最大选中端口数限制 SW1-SW2 带宽为 2G，验证成员口备份切换。
**2. 拓扑设备**：SW1、SW2；BAGG1 由 G1/0/1、G1/0/2、G1/0/3 三个千兆口组成，动态模式，聚合口 Trunk 放行所有 VLAN。
**3. 关键配置**：
```
[SW1]interface Bridge-Aggregation 1
[SW1-Bridge-Aggregation1]link-aggregation mode dynamic
[SW1-GigabitEthernet1/0/1]port link-aggregation group 1
[SW1-GigabitEthernet1/0/2]port link-aggregation group 1
[SW1-GigabitEthernet1/0/3]port link-aggregation group 1
[SW1-Bridge-Aggregation1]port link-type trunk
[SW1-Bridge-Aggregation1]port trunk permit vlan all
[SW1-Bridge-Aggregation1]link-aggregation selected-port maximum 2
```
**4. 验证与预期**：`display link-aggregation verbose`：`{ACDEF}` 的 S 口选中、G1/0/3 为 U 未选中；`shutdown G1/0/1` 后 G1/0/3 自动变 S（备用路径切换）。
**5. 易错/排错**：动态模式两端都要配 `link-aggregation mode dynamic`；限制带宽用 `selected-port maximum 2` 而非删成员口，Observe 字段 S=Selected、U=Unselected。

## 066 链路聚合排错实验

**1. 目的**：排查静态链路聚合故障，使 SW1-SW2 聚合链路为 Trunk 并放行所有 VLAN。
**2. 拓扑设备**：SW1、SW2；静态聚合（非动态），聚合口配 Trunk。
**3. 关键配置**：原文仅给需求（排错型）。修复方向：`interface Bridge-Aggregation 1` 创建聚合口，成员口 `port link-aggregation group 1`（静态模式不配 `mode dynamic`），聚合口下 `port link-type trunk` + `port trunk permit vlan all`。
**4. 验证与预期**：`display link-aggregation verbose` 各成员口 Oper-Key/Flag 一致且为选中；`display vlan` 确认聚合口 Trunk 放行所有 VLAN。
**5. 易错/排错**：故障现象→定位→修复：成员口 up 但未选中，多因两端模式不一致（静态 vs 动态）、速率/双工不一致、或某口漏加 group；聚合口 Trunk 配置会自动下发到成员口（提示 `Configuring ... done`）。原文未附排错报告正文，需自行完成。

## 067 Smart-link 实验

**1. 目的**：用 Smart-link 对上行链路做主备备份，配合 MST 实例做负载分担、Flush 报文刷新、抢占恢复与 Monitor-link 联动。
**2. 拓扑设备**：SW1（Smart-link 接入）、SW2/SW3（上行）、SW4；业务 Vlan10-40，控制 Vlan100/200；组1 引用实例1(Vlan10/20+100)走 SW2，组2 引用实例2(Vlan30/40+200)走 SW3；SW1 G1/0/1、G1/0/2 分别作主从口（两组相反）。
**3. 关键配置**：
```
[SW1]smart-link group 1
[SW1-smlk-group1]protected-vlan reference-instance 1
[SW1-smlk-group1]flush enable control-vlan 100
[SW1-smlk-group1]port g1/0/1 primary
[SW1-smlk-group1]port g1/0/2 secondary
[SW1-smlk-group1]protected-vlan reference-instance 0
[SW1-smlk-group1]preemption mode role
[SW2-GigabitEthernet1/0/1]smart-link flush enable control-vlan 100 200
[SW2]monitor-link group 1
[SW2-mtlk-group1]port g1/0/2 uplink
[SW2-mtlk-group1]port g1/0/1 downlink
```
**4. 验证与预期**：`display smart-link group` 看主/从口状态；shutdown SW1 G1/0/1 → 组1 切至 G1/0/2，undo shutdown 后靠抢占切回；shutdown SW2/SW3 G1/0/2 → Monitor-link 关闭下行口触发 SW1 角色切换。
**5. 易错/排错**：Smart-link 与 STP 冲突，相关口须 `undo stp enable`；须把 Vlan1 所在实例0 也引用到组1 否则 Vlan1 逻辑环路；默认不抢占，需 `preemption mode role`；Smart-link 只监听本机端口，远端上行故障要靠 Monitor-link 间接触发。

## 068 Smart-link 排错实验

**1. 目的**：排查 Smart-link 故障，实现主备备份与故障恢复后端口角色自动抢占。
**2. 拓扑设备**：与 067 类似——SW1 上组1 引用实例1(Vlan10/20)走 SW2、组2 引用实例2(Vlan30/40)走 SW3，控制 VLAN 分别 Vlan100/200；本实验不含 Monitor-link 要求。
**3. 关键配置**：原文仅给需求（排错型）。修复方向：`protected-vlan reference-instance 1/2`、`flush enable control-vlan 100/200`、`port X primary/secondary`、`preemption mode role`，各互联口 `smart-link flush enable control-vlan 100 200`，相关口关闭 STP，并把实例0 引用到组1。
**4. 验证与预期**：`display smart-link group 1/2` 看主从口与状态；shutdown 主链路切备、恢复后自动切回（抢占生效）。
**5. 易错/排错**：故障现象→定位→修复：切换后不回切→漏 `preemption mode role`；Vlan1 环路→实例0 未引用； flush 不生效→中间设备未配 `smart-link flush enable`。原文未附排错报告正文，需自行完成。

## 069 RRPP 实验

**1. 目的**：配置 RRPP 主环 Ring1 + 子环 Ring2 保护所有 VLAN，实现快速收敛防环。
**2. 拓扑设备**：SW4(Ring1 主节点)、SW3(Ring1 transit + Ring2 assistant-edge)、SW2(Ring1 transit + Ring2 edge)、SW1(Ring2 主节点)；保护 Instance0-32，控制 Vlan100；所有互联口 Trunk 并禁 STP。
**3. 关键配置**：
```
[SW4]rrpp domain 1
[SW4-rrpp-domain1]protected-vlan reference-instance 0 to 32
[SW4-rrpp-domain1]control-vlan 100
[SW4-rrpp-domain1]ring 1 node-mode master primary-port g1/0/2 secondary-port g1/0/1 level 0
[SW4-rrpp-domain1]ring 1 enable
[SW4]rrpp enable
[SW3-rrpp-domain1]ring 1 node-mode transit primary-port g1/0/2 secondary-port g1/0/3 level 0
[SW3-rrpp-domain1]ring 2 node-mode assistant-edge edge-port g1/0/1
[SW1-rrpp-domain1]ring 2 node-mode master primary-port g1/0/2 secondary-port g1/0/1 level 1
```
**4. 验证与预期**：`display rrpp brief` / `display rrpp statistics` 看环状态正常；断主链路后副端口快速由阻塞转转发，业务收敛。
**5. 易错/排错**：主环 level 0、子环 level 1（嵌套环层级）；边缘节点用 `edge`、辅助边缘节点用 `assistant-edge`；须先 `rrpp enable` 全局使能；原文 SW1(Ring2 主节点)配 `control-vlan 4092` 与主环 100 不同（原文如此），注意子环控制 VLAN 的规划。

## 070 VRRP 实验

**1. 目的**：在 Vlan-interface 上配置 VRRP，SW1/SW2 互为 Vlan10/Vlan20 主备网关，并用接口监视触发主备切换。
**2. 拓扑设备**：SW1、SW2、SW3；Vlan10 虚拟网关 192.168.1.254、Vlan20 虚拟网关 192.168.2.254；SW1 为 Vlan10 Master(优先级120)、Vlan20 Backup(100)，SW2 相反。
**3. 关键配置**：
```
[SW1-Vlan-interface10]vrrp vrid 10 virtual-ip 192.168.1.254
[SW1-Vlan-interface10]vrrp vrid 10 priority 120
[SW1-Vlan-interface20]vrrp vrid 20 virtual-ip 192.168.2.254
[SW1]track 1 interface g1/0/2
[SW1-Vlan-interface10]vrrp vrid 10 track 1 priority reduced 30
```
**4. 验证与预期**：`display vrrp`：SW1 上 Vlan10=Master(120)、Vlan20=Backup(100)，SW2 相反；shutdown SW1 G1/0/2 后 Vlan10 优先级降为 90、变 Backup，网关切换。
**5. 易错/排错**：备份网关默认优先级 100，主网关改 120；接口监视降低值须 > (主-备)差值（120-100=20，故降 30 有效）；VRRP 在 Vlan-interface（SVI）上配，属网关冗余而非单臂路由；`track ... priority reduced` 才是降优先级触发切换。

## 071 VRRP 排错实验

**1. 目的**：排查 VRRP 故障，使主网关优先级 150、备网关 120，并实现上行接口故障自动切换。
**2. 拓扑设备**：SW1、SW2、SW3 互联 Trunk；R4 与 SW1/SW2 互联链路仅用于测试接口监视、不配 IP；SW1 为 Vlan10 主、SW2 为 Vlan20 主，互为备份。
**3. 关键配置**：原文仅给需求（排错型）。修复方向：Vlan-interface 下 `vrrp vrid X virtual-ip`、`vrrp vrid X priority 150/120`，配 `track N interface <上行口>` 并在 Master 接口调用 `vrrp vrid X track N priority reduced 30`（降幅须>30 才能从 150 降到低于 120）。
**4. 验证与预期**：`display vrrp` 看 State(Master/Backup) 与 Running pri 符合 150/120 规划；关闭上行测试口后 Master 降优先级、角色切换，PC 网关不中断。
**5. 易错/排错**：故障现象→定位→修复：主备不按规划→检查优先级是否设反；上行故障不切换→降幅不够或 track 未调用；两端 VRID/虚拟 IP 不一致也会导致双 Master。原文未附排错报告正文，需自行完成。

## 072 IRF 和 MAD 实验

**1. 目的**：将 SW1/SW2 堆叠为 IRF，做跨设备链路聚合，并配置 BFD MAD 防止堆叠分裂。
**2. 拓扑设备**：SW-IRF(成员1/2)、接入 SW3；堆叠物理口 F1/0/53-54、F2/0/53-54；SW-IRF 与 SW3 跨设备聚合；MAD 用 Vlan2(G1/0/1、G2/0/1)。
**3. 关键配置**：
```
[SW1]irf-port 1/1
[SW1-irf-port1/1]port group interface FortyGigE1/0/53
[SW1-irf-port1/1]port group interface FortyGigE1/0/54
[SW1]irf-port-configuration active
[SW2]irf member 1 renumber 2        （重启生效）
[SW2]irf-port 2/2
[SW2-irf-port2/2]port group interface FortyGigE2/0/53
[SW2-irf-port2/2]port group interface FortyGigE2/0/54
[SW-IRF]interface vlan 2
[SW-IRF-Vlan-interface2]mad bfd enable
[SW-IRF-Vlan-interface2]mad ip address 10.1.1.1 24 member 1
[SW-IRF-Vlan-interface2]mad ip address 10.1.1.2 24 member 2
```
**4. 验证与预期**：`display irf` 显示 1 号 Master、2 号 Standby；`display link-aggregation verbose` 看跨设备聚合成员跨两台成员；MAD 口 `undo stp enable`。
**5. 易错/排错**：配置堆叠口前先 `shutdown` 物理口、加 group 后再 `undo shutdown`；SW2 须 `renumber 2` 并重启；`save` 后 `irf-port-configuration active` 激活，SW2 竞选失败自动重启；MAD 物理口必须关 STP 否则被阻塞。

## 073 M-LAG 实验

**1. 目的**：两台核心 SW1/SW2 配置 M-LAG（跨设备链路聚合 + 分布式网关），下行对接接入 SW3，上行各自接 R1 跑 OSPF。
**2. 拓扑设备**：SW1、SW2（核心，系统 MAC 1-1-1、优先级 4096，编号 1/2）、SW3（接入）、R1；Peer-link=BAGG1(F1/0/53-54)，Keepalive=G1/0/1，下行 M-LAG 口 BAGG2，网关 Vlan10/20。
**3. 关键配置**：
```
[SW1]m-lag system-mac 1-1-1
[SW1]m-lag system-number 1
[SW1]m-lag system-priority 4096
[SW1]m-lag keepalive ip destination 1.1.1.2 source 1.1.1.1
[SW1]m-lag mad exclude interface g1/0/1
[SW1-Bridge-Aggregation1]port m-lag peer-link 1
[SW1-Bridge-Aggregation2]port m-lag group 1
[SW1-Vlan-interface10]mac-address 1-2-1
[SW1-Vlan-interface10]ip address 192.168.1.254 24
```
**4. 验证与预期**：`display m-lag summary` 看 Peer-link UP、Keepalive UP；`display link-aggregation summary` 看 BAGG2 跨设备 Selected；PC ping 通网关 192.168.1.254 和 R1(10.1.1.1)。
**5. 易错/排错**：M-LAG 系统 MAC/优先级两端必须一致、system-number 必须不同；Keepalive 口配 route 模式且在 MAD 中排除；两端 Vlan-interface 网关须配相同 MAC 与 IP（分布式网关，非 VRRP）；Peer-link 用动态聚合。

## 074 BFD 实验

**1. 目的**：用 BFD 联动 VRRP/OSPF：单向 BFD 检测 Master 故障与上行链路故障、双向 BFD 快速检测 OSPF 邻居故障。
**2. 拓扑设备**：SW3 接入双上行 SW1/SW2；Vlan10/20 业务网关配 VRRP(各 120 互为主备)、Vlan30 建 OSPF、Vlan40 上联 R4/R5。
**3. 关键配置**：
```
[SW1]bfd echo-source-ip 10.10.10.10
[SW1]track 1 bfd echo interface Vlan-interface20 remote ip 192.168.2.253 local ip 192.168.2.252
[SW1-Vlan-interface20]vrrp vrid 20 track 1 switchover
[SW1]track 2 bfd echo interface Vlan-interface40 remote ip 10.2.2.4 local ip 10.2.2.1
[SW1-Vlan-interface10]vrrp vrid 10 track 2 priority reduced 30
[SW1-Vlan-interface30]ospf bfd enable
[SW1-Vlan-interface30]bfd min-transmit-interval 500
[SW1-Vlan-interface30]bfd min-receive-interval 500
[SW1-Vlan-interface30]bfd detect-multiplier 3
```
**4. 验证与预期**：`display bfd session` 看会话 UP；`display track` 看 Track 状态；Master 故障触发对端 `switchover` 抢占 Master，上行故障触发 `priority reduced 30` 降优先级；OSPF 500ms×3 失联快速 Down。
**5. 易错/排错**：单向 BFD(Echo)须先配 `bfd echo-source-ip`（用网络中不存在地址）；检测对端 Master 用 `switchover`、检测上行链路用 `priority reduced`；双向 BFD 绑 OSPF 用 `ospf bfd enable` + 收发周期/检测倍数。

## 075 组播实验

**1. 目的**：配置 PIM-SM 实现组播路由互通，R2 的 Loopback0 作 C-BSR 与 C-RP。
**2. 拓扑设备**：R1、R2、R3；全网先跑 OSPF；各路由器接口 G0/0、G0/1 等开启 PIM-SM；R2 接接收者的 G0/2 使能 IGMP。
**3. 关键配置**：
```
[R1]multicast routing
[R1]pim
[R1-GigabitEthernet0/0]pim sm
[R1-GigabitEthernet0/1]pim sm
[R2]multicast routing
[R2-pim]c-bsr 2.2.2.2
[R2-pim]c-rp 2.2.2.2
[R2-Loopback0]pim sm
[R2-GigabitEthernet0/2]igmp enable
```
**4. 验证与预期**：`display pim interface` 看各口 PIM-SM 状态；`display pim bsr-info` / `display pim rp-info` 看 BSR/RP 为 2.2.2.2；`display igmp group` / `display pim routing-table` 看组播转发表建立，接收者能收到组播。
**5. 易错/排错**：须先全局 `multicast routing`（原文拼写为 muticast）再进 `pim` 视图；Loopback0 也要 `pim sm` 才能作为 C-BSR/C-RP；接接收者方向必须 `igmp enable`，否则无法加入组。

## 076 NQA 实验

**1. 目的**：静态路由联动 NQA 监测远端链路，主路径故障时自动切换到备路径。
**2. 拓扑设备**：R1、R2、R3、R4；OSPF 只宣告互联口；R1 到 192.168.1.0/24 主路由经 R2(10.1.1.2)、备路由经 R3(10.2.2.3，优先级 80)；NQA 探测 R3-R4 链路(10.3.3.4)。
**3. 关键配置**：
```
[R1]ip route-static 192.168.1.0 24 10.1.1.2 track 1
[R1]ip route-static 192.168.1.0 24 10.2.2.3 preference 80
[R1]nqa entry admin s1
[R1-nqa-admin-s1]type icmp-echo
[R1-nqa-admin-s1-icmp-echo]destination ip 10.3.3.4
[R1-nqa-admin-s1-icmp-echo]next-hop ip 10.1.1.2
[R1-nqa-admin-s1-icmp-echo]frequency 100
[R1-nqa-admin-s1-icmp-echo]reaction 1 checked-element probe-fail threshold-type consecutive 5 action-type trigger-only
[R1]nqa schedule admin s1 start-time now lifetime forever
[R1]track 1 nqa entry admin s1 reaction 1
```
**4. 验证与预期**：正常 `display ip routing-table` 走 10.1.1.2(Pre 60)、`display track 1` 为 Positive；shutdown R4 G0/1 后路由切至 10.2.2.3(Pre 80)、Track 变 Negative。
**5. 易错/排错**：备路由 `preference 80` 要大于主路由 60 才能平时不优选；track 项须在 NQA `reaction` 之后创建并绑定；`nqa schedule ... lifetime forever` 启动探测，漏配则 track 永不触发。

## 077 SSH 实验

**1. 目的**：在 R1 配置 SSH 服务，使真机可 SSH 远程登录。
**2. 拓扑设备**：R1（模拟器）与真机；R1 配 IP，真机用 SSH 客户端登录。
**3. 关键配置**：
```
[R1]public-key local create rsa
[R1]ssh server enable
[R1]user-interface vty 0 4
[R1-line-vty0-4]authentication-mode scheme
[R1-line-vty0-4]user-role level-15
[R1-line-vty0-4]protocol inbound ssh
[R1]local-user wangdaye class manage
[R1-luser-manage-wangdaye]password simple 123456
[R1-luser-manage-wangdaye]service-type ssh
[R1-luser-manage-wangdaye]authorization-attribute user-role level-15
```
**4. 验证与预期**：真机用 SecureCRT 以 SSH 协议登录 R1，输入用户 wangdaye/密码 123456 成功进入。
**5. 易错/排错**：须先 `public-key local create rsa` 生成密钥对再 `ssh server enable`；VTY 下 `authentication-mode scheme` + `protocol inbound ssh` 缺一不可；本地用户 `class manage` 并授权 `level-15` 才能登录。

## 078 园区网综合实验

**1. 目的**：综合運用链路聚合、MSTP、Smart-link、VRRP、端口安全、SSH/SNMP 构建高可靠园区网。
**2. 拓扑设备**：SW1/SW2（汇聚网关）、SW3（MSTP 接入）、SW4（Smart-link 接入）、PC；Vlan10(192.168.1.0/24)、Vlan20(192.168.2.0/24)；SW1-SW2 静态聚合。
**3. 关键配置**：原文仅给需求（综合型）。涉及：SW1-SW2 `interface Bridge-Aggregation` 静态聚合；SW3 跑 MSTP（Vlan10 主根 SW1、Vlan20 主根 SW2）；SW4 Smart-link 组1 引用实例1(Vlan10)走 SW1、组2 引用实例2(Vlan20)走 SW2，控制 Vlan100/200 + 抢占；SW1/SW2 Vlan-interface 上 VRRP 主备网关；接 PC 口配边缘端口 + BPDU 保护（收到 BPDU 即 shutdown）；SW1 SSH 仅 Vlan10 可登录(用户/密码 runtime)；SW2 SNMP 仅 PC6 可管理。
**4. 验证与预期**：`display link-aggregation verbose`、`display stp instance`、`display smart-link group`、`display vrrp` 核对主备与负载分担；PC 快速接入即通、收到 BPDU 端口被关闭；SSH/SNMP 访问控制符合限定。
**5. 易错/排错**：各技术叠加时 STP 与 Smart-link 端口需协调（关闭 STP 或配 BPDU 保护）；VRRP 网关在 Vlan-interface；SSH 用 ACL/ACL 限制源 Vlan10，SNMP 用 ACL 限定 PC6。原文仅给需求，无逐步配置正文。

## 本组共性要点

**二层防环与负载分担**：MSTP 用"域名+修订级+实例映射"三要素界定 MST 域，配完须 `active region-configuration`；主备根用 `stp instance X root primary/secondary`（自动调优先级），双实例互为主备实现 VLAN 负载分担。RRPP、Smart-link 是与 STP 互斥的快速环保护技术，启用前需 `undo stp enable`；Smart-link 须引用实例0 防 Vlan1 环路、开 `preemption mode role` 抢占、远端上行故障用 Monitor-link 联动。

**链路聚合**：动态聚合两端 `link-aggregation mode dynamic`；`link-aggregation selected-port maximum N` 限制带宽/做备份；`display link-aggregation verbose` 中 S=Selected、U=Unselected，shutdown 成员口触发备用口选中。IRF（堆叠，`irf-port-configuration active`）与 M-LAG（双控制面，`m-lag system-mac/number/priority` + Peer-link + Keepalive）是两种跨设备聚合方案，需配 MAD（BFD MAD / Keepalive MAD）防分裂；M-LAG 分布式网关在两端 Vlan-interface 配相同 MAC+IP。

**三层网关冗余**：网关一律用 Vlan-interface（SVI），不与单臂路由子接口混称。VRRP 靠 `priority` 选举 Master（默认 100），`vrrp vrid X track N priority reduced` 监视上行口降优先级触发切换，降幅须大于主备差；`switchover` 用于直接抢占。所有切换的判据统一为 `display vrrp` 的 State(Master/Backup) 与 Running pri 变化。

**故障检测联动**：Track 是通用联动枢纽——可关联接口(track interface)、BFD(track bfd echo)、NQA(track nqa reaction)。BFD 单向 Echo 须配 `bfd echo-source-ip`，双向绑 OSPF 用 `ospf bfd enable` + 周期/倍数；NQA 用 `nqa entry ... reaction ... threshold-type consecutive N` + `nqa schedule` + `track ... nqa`，实现静态路由远端故障切换，判据为 `display track` 的 Positive/Negative 与路由表变化。

**拓扑与 VLAN 技术**：Private VLAN 用 `private-vlan primary/secondary` + 端口 `promiscuous/host` 实现 VLAN 复用；QinQ 基本型靠 `qinq enable` + `port trunk pvid`，灵活型靠 Hybrid 口 `vlan mapping nest single X nested-vlan Y`；VLAN 路由互联口配 Access（避免 Trunk 引入 STP 环路），业务 VLAN 用 `silent-interface` 抑制 OSPF 报文。
