# dengfm 路由进阶实验蒸馏（034-056）

> 来源：dengfm.com（邓方鸣-在线云识），仅供个人学习。命令保留 H3C Comware 提示符风格。
> 重要说明：034-056 中标注"排错实验"的篇目（036、038、040、042、044、047、049）以及 054，网页正文**只给出实验需求 + "实验拓扑下载"**，具体故障点与修复步骤在配套拓扑/附件中，正文未提供。为不臆造，这些篇目按"需求→核查点"给出排错思路，不当作原文解法；有解法的篇目则忠实提炼原文命令与验证结果。

## 034 Segment Routing 演示实验
1. 目的：用 SR 静态标签 + MPLS TE 隧道，使 R1、R4 的业务口（不宣告进 OSPF）通过标签转发互通。
2. 拓扑：R1—R2—R3—R4 串联；各 Loopback0 作 lsr-id；业务口 R1 Lo1=192.168.1.1/32、R4 Lo1=192.168.2.1/32；互联段 100.1.1.0/24、100.2.2.0/24、100.3.3.0/24；OSPF 只宣告 Loopback0。
3. 关键配置：
```
[R1]mpls lsr-id 1.1.1.1
[R1]mpls te
[R1-GigabitEthernet0/0]mpls enable        // 各互联接口均使能 MPLS
[R1]static-sr-mpls adjacency a1 in-label 30 nexthop 100.1.1.2   // R2→R3:31 R3→R4:32
[R4]static-sr-mpls adjacency a2 in-label 50 nexthop 100.3.3.3   // R3→R2:51 R2→R1:52
[R1]static-sr-mpls lsp lsp1 out-label 30 31 32
[R4]static-sr-mpls lsp lsp2 out-label 50 51 52
[R1]interface Tunnel0 mode mpls-te
[R1-Tunnel0]destination 4.4.4.4
[R1-Tunnel0]mpls te signaling static
[R1-Tunnel0]mpls te static-sr-mpls lsp1
[R1]ip route-static 192.168.2.1 32 Tunnel 0
```
4. 验证：R1 ping 192.168.2.1 通；在 R1-R2 抓包可见 ICMP 外层封装多层 MPLS 标签。
5. 易错：业务口切勿宣告进 OSPF（否则走普通 IP 转发抓不到标签）；须先全局 `mpls te` 再接口 `mpls enable`；标签栈按去程逐跳下一跳顺序排列，回程另建 lsp。

## 035 路由备份&聚合实验
1. 目的：R1 到 R3 的 4 个业务网段优先走 R2(RIP)，R2 链路故障时自动切到 R3 的浮动静态路由，且 R1/R2 上无明细路由。
2. 拓扑：R1—R2—R3，另有 R1—R3 直连(200.3.3.0/24，不跑 RIP)；R3 挂 192.168.0~3.0/24；RIP v2 + `undo summary`。
3. 关键配置：
```
[R1]ip route-static 192.168.0.0 22 200.3.3.3 preference 110   // 浮动静态，Pre>RIP(100)
[R3-GigabitEthernet0/1]rip summary-address 192.168.0.0 22    // 接 R2 出接口聚合发布
```
4. 验证：`display ip routing-table` 正常时 R1/R2 均只有 192.168.0.0/22（RIP/Pre100）；`[R1-GigabitEthernet0/0]shutdown` 后 R1 变 Static/Pre110 下一跳 200.3.3.3。
5. 易错：4 条连续 C 类聚合为 /22（掩码缩短 2 位）；静态须 preference 110 才 backup；聚合在 R3 出接口做，R1 端才只收到聚合路由。

## 036 路由备份&聚合排错实验
1. 目的：分支 A/B 高速以太网跑 RIP、低速 PPP 配静态备份，业务网段不出现明细，优先高速、断链切低速，并排错。
2. 拓扑：分支 A/B 各多台路由器，双链路（高速以太网 + 低速 PPP），各自带业务网段；需求与 035 同类（浮动静态 + RIP 聚合）。
3. 关键配置：网页正文仅给需求，无配置片段（故障点在"实验拓扑下载"）。
4. 验证：`display ip routing-table` 看是否只有聚合路由、是否优选高速；`shutdown` 高速链路看是否切到静态。
5. 排错思路（据需求推导）：①低速链路不应跑 RIP（undo network / silent）②静态 preference 是否 >100 ③RIP 聚合是否在 R3 类出接口配置 ④逐段 display routing-table 定位明细泄漏点。

## 037 OSPF 实验
1. 目的：R1/R2/R3 跑 OSPF(Area0) 内网互通，业务网段禁协议报文，R1 引入默认路由使内网经 R3→R2→R1 上网。
2. 拓扑：R1-R2-R3 三角全在 Area0；R5 模拟互联网接 R1；业务 192.168.1.0/24 挂 R3；各 Lo 口作 Router-id。
3. 关键配置：
```
[R1]ospf router-id 1.1.1.1
[R1-ospf-1-area-0.0.0.0]network 10.1.1.0 0.0.0.255
[R3-ospf-1]silent-interface g0/2              // 业务口静默，不发协议报文
[R1]ip route-static 0.0.0.0 0 202.1.1.5
[R1-ospf-1]default-route-advertise             // 已有默认路由，无需 always
[R1]acl basic 2000
[R1-acl-ipv4-basic-2000]rule permit source 192.168.1.0 0.0.0.255
[R1-GigabitEthernet0/2]nat outbound 2000       // EASY IP
[R1-GigabitEthernet0/0]ospf cost 1000          // 改 Cost 迫使流量走 R2 而非 R3
[R3-GigabitEthernet0/0]ospf cost 1000
```
4. 验证：R2/R3 `display ip routing-table` 见 0.0.0.0/0 O_ASE2；PC4 ping 100.1.1.1 通；改 Cost 后 R1 的 192.168.1.0/24 下一跳为 10.1.1.2(R2)。
5. 易错：silent-interface 只在本机生效；引入默认路由带 always 会无条件通告；要来回路径一致需同时把 R1-R3 两端接口 Cost 改大。

## 038 OSPF 排错实验
1. 目的：多区域 OSPF + 默认路由引入 + EASY IP + 避免等价路由 + Area0 Hello=5s，排错至符合需求。
2. 拓扑：R1-R5 分区域，ABR 环回口只宣告进 Area0，两个业务网段，R5 模拟互联网。
3. 关键配置：网页仅需求。相关命令：`silent-interface`、`default-route-advertise`、`ospf cost`、`ospf timer hello 5`（Area0 的 10.1.1.0/24 链路）。
4. 验证：`display ospf peer` 看邻接、`display ip routing-table` 看默认路由与是否等价、`display ospf interface` 看 Hello time。
5. 排错思路（据需求推导）：①ABR 环回口宣告错区域会导致 Router-id/邻居异常 ②Hello/Dead/区域号/认证/MTU 不一致邻居起不来 ③等价路由靠改 `ospf cost` 消除 ④Hello 5s 须两端一致。

## 039 OSPF 综合实验
1. 目的：R1-R5 多区域 OSPF，Area1 设 Stub，业务聚合发布到 Area0，R2 过滤特定路由，Area0 配区域认证。
2. 拓扑：Area0=R1/R2/R3；Area1=R2/R3/R4（双 ABR）；R4 Lo 模拟业务 192.168.0~3.0/24；环回口 X.X.X.X/32 作 Router-id（R5 除外）。
3. 关键配置：
```
[R1-ospf-1]default-route-advertise
[R2/R3/R4-ospf-1-area-0.0.0.1]stub
[R2-ospf-area-0.0.0.1]abr-summary 192.168.0.0 22     // R2、R3 两个 ABR 都要配
[R2]acl basic 2000
[R2-acl-ipv4-basic-2000]rule 0 deny source 192.168.2.0 0.0.1.255
[R2-acl-ipv4-basic-2000]rule 5 permit
[R2-ospf-1]filter-policy 2000 import
[R1/R2/R3-ospf-1-area-0.0.0.0]authentication-mode simple plain 123456
```
4. 验证：R4 默认路由由 O_ASE2 变为 O_INTER(3类)；R1 见 192.168.0.0/22 O_INTER；R2 无 192.168.2/3 明细；reset 进程后邻居仍 Up。
5. 易错：ABR 聚合在"路由传入区域"(Area1)视图配；Stub 内不能引入外部路由；过滤用 `filter-policy import`（过滤计算结果）而非过滤 3类 LSA（会导致 R1 收不到）；认证须区域内全部一致。

## 040 OSPF 综合排错实验
1. 目的：大型多区域 OSPF（Area0/10/100）综合排错：主备路径倒换、Stub、聚合、过滤、认证、默认路由、EASY IP。
2. 拓扑：R1-R7；Area10/Area100；R2/R4 双 ABR 提供备份；R7 为互联网出口；业务在 R1/R6 Loopback，业务网段禁协议报文。
3. 关键配置：网页仅需求。相关：`abr-summary`、`stub`、`filter-policy import`、`authentication-mode simple plain 123456`、`default-route-advertise`、`ospf cost`、`nat outbound + acl basic`。
4. 验证：`display ip routing-table` 看主/备路径；`shutdown` R3-R5 看是否切到 R2-R4；`display ospf peer` 看邻接。
5. 排错思路（据需求推导）：①备份链路应只对 192.168.2.0 生效，用路由过滤 ②Stub 与外部路由引入冲突 ③改 Cost 避免等价 ④认证/Hello 一致 ⑤EASY IP 的 ACL 只放行 192.168.0.0/24 与 192.168.2.0/24。

## 041 IS-IS 实验
1. 目的：R1-R4 分区域 IS-IS 互通，控制邻接级别、改 Cost、配路由渗透使 R1 选最优路径，骨干网接口认证。
2. 拓扑：R1 接 R2/R3（同区建 L1），R2/R3 接 R4（骨干 L2）；NET 49.0000.0000.0000.00XX；业务 100.1.1.0/24 在 R4 侧。
3. 关键配置：
```
[R1]isis 1
[R1-isis-1]network-entity 49.0000.0000.0000.0001.00
[R1-GigabitEthernet0/0]isis enable 1
[R1-isis-1]is-level level-1                       // R1 只建 L1 邻接
[R2-GigabitEthernet0/2]isis circuit-level level-1  // R2/R3 互连口只建 L1
[R1-GigabitEthernet0/0]isis cost 5
[R2-isis-1]address-family ipv4
[R2-isis-1-ipv4]import-route isis level-2 into level-1   // 路由渗透，R2/R3 均配
[R2-GigabitEthernet0/1]isis authentication-mode simple plain 123456
```
4. 验证：`display isis peer` 看邻接类型(L1/L2)；R1 `display ip routing-table` 学到 100.1.1.0/24 明细且下一跳 R3；重启接口/进程邻接仍 Up。
5. 易错：默认 Level-1-2 会重复建邻接——纯 L1 用 `is-level`，连多区的中间系统只能改接口 `circuit-level`；L2 明细默认只以默认路由下发 L1，须路由渗透才能选最优。

## 042 IS-IS 排错实验
1. 目的：IS-IS 全网互通，无多余邻接、无等价路由，R1/R2 学到业务明细，骨干网配认证，排错。
2. 拓扑：多台路由器分区域；R1/R2 需学到 192.168.0.0/24 与 192.168.1.0/24 明细。
3. 关键配置：网页仅需求。相关：`is-level`、`isis circuit-level`、`isis cost`、`import-route isis level-2 into level-1`、`isis authentication-mode simple plain`。
4. 验证：`display isis peer`、`display ip routing-table`。
5. 排错思路（据需求推导）：①多余邻接→改 is-level / circuit-level ②等价路由→改 isis cost ③L1 缺明细→配路由渗透 ④认证不一致邻居起不来。

## 043 路由过滤&路由引入实验
1. 目的：RIP 与 OSPF 双向引入但排除 R4 业务网段，用 prefix-list 使 R4 学不到 R1 业务路由，OSPF 区域不出现 RIP 报文。
2. 拓扑：R1-R2 跑 RIPv2，R2-R3-R4 跑 OSPF；R1/R3/R4 Lo 模拟业务 192.168.0/2/3/4/5.x。
3. 关键配置：
```
[R2]acl basic 2000
[R2-acl-ipv4-basic-2000]rule permit source 192.168.2.0 0.0.1.255
[R2]route-policy o2r permit node 10
[R2-route-policy-o2r-10]if-match ip address acl 2000
[R2-rip-1]import-route ospf route-policy o2r
[R2-ospf-1]import-route rip
[R4]ip prefix-list guolv index 10 deny 192.168.0.0 23 less-equal 32
[R4]ip prefix-list guolv index 20 permit 0.0.0.0 0 less-equal 32
[R4-ospf-1]filter-policy prefix-list guolv import
[R2-rip-1]silent-interface g0/1              // OSPF 区不收 RIP 报文
```
4. 验证：R1 只学到 R3 业务(192.168.2/3.1)；R3 学到 R1 业务(O_ASE2)；R4 无 R1 业务路由。
5. 易错：引入方向别反（RIP→OSPF 不过滤，OSPF→RIP 用 route-policy）；5类 LSA 无法靠过滤 3类，须 `filter-policy import` 过滤计算结果；环回口 /32 匹配用 `less-equal 32`；RIP 主类宣告会带入同主类口，用 silent-interface 隔离。

## 044 路由过滤&路由引入排错实验
1. 目的：总部(OSPF)与分支 A/B(RIP)在 R1 双向引入，只 A 流互通、分支间只 B 流互通，OSPF 区无 RIP 报文，排错。
2. 拓扑：总部 + 分支 A/B，各用 Loopback 口模拟业务（A 流/B 流）；R1 为引入点。
3. 关键配置：网页仅需求。相关：`route-policy + if-match acl`、`import-route ... route-policy`、`filter-policy import`、`silent-interface`。
4. 验证：`display ip routing-table` 看各设备学到的业务网段是否符合 A/B 流互通规则。
5. 排错思路（据需求推导）：①引入方向/策略调用错误 ②route-policy 缺空节点导致其他路由被禁 ③ACL 掩码写错 ④filter-policy 方向(import/export) ⑤RIP 主类宣告用 silent-interface 隔离。

## 045 PBR 实验
1. 目的：双出口（电信/联通），用 PBR 使 192.168.1.0/24 走电信、192.168.2.0/24 走联通，EASY IP 允许上网。
2. 拓扑：R1 双出口(202.1.1.5 / 67.1.1.6)，内网 RIP、公网 OSPF，R2 默认路由指向 R1，PC 由路由器模拟。
3. 关键配置：
```
[R1]acl basic 2001   // permit source 192.168.1.0 0.0.0.255
[R1]acl basic 2002   // permit source 192.168.2.0 0.0.0.255
[R1]policy-based-route xx permit node 10
[R1-pbr-xx-10]if-match acl 2001
[R1-pbr-xx-10]apply next-hop 202.1.1.5
[R1]policy-based-route xx permit node 20
[R1-pbr-xx-20]if-match acl 2002
[R1-pbr-xx-20]apply next-hop 67.1.1.6
[R1-GigabitEthernet0/0]ip policy-based-route xx
```
4. 验证：PC1/PC2 `tracert 100.1.1.5` 路径分别经 202.1.1.5 / 67.1.1.6。
5. 易错：出口为以太网时 apply 只能写 `next-hop` 不能写出接口；PBR 必须在内网入接口调用；PBR 优先于路由表。

## 046 BGP 基本配置实验
1. 目的：R1/R2/R4/R5 跑 BGP，EBGP 用直连、IBGP 用环回口，宣告业务网段，BGP 引入 IGP 解决路由黑洞，业务互通。
2. 拓扑：R1(AS100)—R2/R4(AS200，内跑 OSPF)—R5(AS300)；R2-R4 为 IBGP；R3 仅跑 OSPF（黑洞点）。
3. 关键配置：
```
[R2]peer 4.4.4.4 as-number 200
[R2-bgp-default]peer 4.4.4.4 connect-interface LoopBack 0
[R2-bgp-default-ipv4]peer 4.4.4.4 enable
[R2-bgp-default-ipv4]peer 4.4.4.4 next-hop-local   // EBGP 路由传 IBGP 下一跳可达
[R1-bgp-default-ipv4]network 192.168.1.0 24
[R2-ospf-1]import-route bgp                          // R2/R4 均配，解决 R3 黑洞
```
4. 验证：`display bgp peer ipv4` 邻居 Established；R3 `display ip routing-table` 见 O_ASE2 业务路由；`ping -a 192.168.1.1 192.168.2.1` 通。
5. 易错：IBGP 用环回口须 `connect-interface` + 底层 OSPF 可达；EBGP 路由传 IBGP 要 `next-hop-local`；黑洞靠 BGP→OSPF 引入；测试须带源 ping。

## 047 BGP 基本排错实验
1. 目的：R1 与 R2/R3 建 EBGP，R4 与 R2/R3 建 IBGP，宣告业务互通，排错。
2. 拓扑：R1(Lo0 业务)、R2/R3(AS200 内跑 OSPF)、R4(Lo1 业务)；EBGP 用直连、IBGP 用环回口。
3. 关键配置：网页仅需求。相关：`peer ... as-number` / `connect-interface LoopBack0` / `peer enable`、`next-hop-local`、`network`、`import-route bgp`。
4. 验证：`display bgp peer ipv4`、`display bgp routing-table ipv4`、`ping -a`。
5. 排错思路（据需求推导）：①邻居起不来查 AS/直连/更新源/EBGP 跳数 ②路由不通查 next-hop-local ③IGP 内无路由查 BGP→OSPF 引入 ④不通查 network 掩码并用带源 ping。

## 048 BGP 路由控制实验
1. 目的：用 MED、Preferred-value、AS_path、Local-pref 四种属性分别控制 R1/R4 的选路改走 R3。
2. 拓扑：R1、R4 各带业务，R2/R3 为 AS200 边界并全互联；AS200 内 OSPF 仅供 BGP TCP 可达，不宣告业务网段。
3. 关键配置：
```
[R2]route-policy x2 permit node 10
[R2-route-policy-x2-10]if-match ip address acl 2000
[R2-route-policy-x2-10]apply cost 100              // MED 改大
[R2]route-policy x2 permit node 20                  // 空节点放行其他
[R2-bgp-default-ipv4]peer 100.1.1.1 route-policy x2 export
[R4-bgp-default-ipv4]peer 3.3.3.3 route-policy x0 import    // apply preferred-value 200
[R1-bgp-default-ipv4]peer 100.1.1.2 route-policy x3 import  // apply as-path 200 (加长)
[R3-bgp-default-ipv4]peer 4.4.4.4 route-policy x1 export    // apply local-preference 150
```
4. 验证：`display bgp routing-table ipv4` 看 NextHop/PrefVal/LocPrf/Path，目标网段优选 R3（前缀带 `>`）。
5. 易错：MED 越小越优、PV/LocPref 越大越优、AS_path 越短越优；import/export 方向不能反；route-policy 末尾须加空 permit 节点；MED 在出方向、PV 在入方向、LocalPref 在出方向应用。

## 049 BGP 路由控制排错实验
1. 目的：AS200 只对 AS300 发布本 AS 始发路由；AS_path 使 R1 经 R3；宣告路由时改 MED=99，排错。
2. 拓扑：R1/R5 带业务，R2/R3/R4 在 AS200，R4-R5 为 EBGP(AS300)。
3. 关键配置：网页仅需求。相关：`apply as-path`、`apply cost` + 宣告时调用 route-policy、`route-policy export` 限制发布范围。
4. 验证：`display bgp routing-table ipv4` 看选路、MED、Path 及 R5 收到的路由范围。
5. 排错思路（据需求推导）：①选路不符查属性值与 import/export 方向 ②只发本 AS 路由用 route-policy + as-path/团体过滤 ③MED 99 须在宣告或出方向修改 ④route-policy 加空节点放行。

## 050 BGP 路由反射实验
1. 目的：R2 作路由反射器（Cluster 2001）用对等体组反射 IBGP，业务网段聚合且不发布明细。
2. 拓扑：R1(EBGP)-R2(RR)-R3/R4/R5(IBGP clients)；R1/R3/R5 各配 2 个 Loopback 模拟业务。
3. 关键配置：
```
[R2-bgp-default]group in internal
[R2-bgp-default]peer 3.3.3.3 group in        // 4.4.4.4/5.5.5.5 同理加入
[R2-bgp-default]peer in connect-interface LoopBack0
[R2-bgp-default-ipv4]peer in enable
[R2-bgp-default-ipv4]peer in next-hop-local
[R2-bgp-default-ipv4]peer in reflect-client
[R2-bgp-default-ipv4]reflector cluster-id 2001
[R1/R3/R5-bgp-default-ipv4]aggregate 192.168.0.0 23 detail-suppressed  // 各自聚合、抑制明细
```
4. 验证：R3/R4/R5 `display bgp routing-table ipv4` 学到全部业务（聚合后）；无明细（直连除外）。
5. 易错：IBGP 防环默认不转发，必须配 RR；对等体组建好后对组统一操作；仅手动聚合能聚合 network 产生的路由，`detail-suppressed` 抑制明细。

## 051 BGP 联盟实验
1. 目的：AS200 内建 BGP 联盟（子 AS65001/65002），用团体属性 no-export 使指定路由只在 AS200 内传播。
2. 拓扑：R1(AS100)-R2/R3(65001)-R4/R5(65002)-R6(AS300)；子 AS 间 R2-R4 建 EBGP，子 AS 内部 IBGP 全连接。
3. 关键配置：
```
[R2]bgp 65001
[R2-bgp-default]confederation id 200
[R2-bgp-default]confederation peer-as 65002
[R2-bgp-default]peer 100.2.2.4 as-number 65002
[R2-bgp-default-ipv4]peer 100.2.2.4 next-hop-local   // 联盟内 EBGP 也要改下一跳
[R1]route-policy tt permit node 10
[R1-route-policy-tt-10]if-match ip address acl 2000
[R1-route-policy-tt-10]apply community no-export
[R1-bgp-default-ipv4]peer 100.1.1.2 route-policy tt export
[R1-bgp-default-ipv4]peer 100.1.1.2 advertise-community   // R2→R4 也要 advertise-community
```
4. 验证：AS200 内所有路由器学到 R1 业务；R6 `display bgp routing-table ipv4` 无 192.168.0.0/24。
5. 易错：真实 AS 间用真实 AS 号、子 AS 间用子 AS 号；联盟内 EBGP 仍需 next-hop-local；团体属性须沿途 `advertise-community` 才传递。

## 052 IPv6 路由实验
1. 目的：AS100 内 OSPFv3、AS200 内 IPv6 IS-IS，用 BGP4+ 使 R1/R6 的业务地址互通。
2. 拓扑：R1/R2/R3(OSPFv3, Area0)；R4/R5/R6(IPv6 IS-IS, Level-1)；R2-R4、R3-R5 为 EBGP；业务在 R1/R6 的 Loopback0。
3. 关键配置：
```
[R1]ospfv3 1
[R1-ospfv3-1]router-id 1.1.1.1
[R1-GigabitEthernet0/0]ospfv3 1 area 0
[R4-isis-1]is-level level-1
[R4-isis-1]network-entity 10.0000.0000.0004.00
[R4-isis-1]address-family ipv6 unicast
[R4-GigabitEthernet0/0]isis ipv6 enable
[R1]bgp 100
[R1-bgp-default]router-id 1.1.1.1        // 一定需要配置
[R1-bgp-default]peer 2000:2::2 as-number 100
[R1-bgp-default-ipv6]peer 2000:2::2 enable
[R2-bgp-default-ipv6]peer 2000:2::1 next-hop-local
[R1-bgp-default-ipv6]network 2000:1:: 64
```
4. 验证：`display ipv6 routing-table`——R1 见 O_INTRA 与 BGP4+ 路由，R6 见 IS_L1 与 BGP4+ 路由。
5. 易错：BGP4+ 必须配 `router-id`；在 IPv6 地址族下 `peer enable` + `next-hop-local`；IS-IS 须 `address-family ipv6 unicast` 且接口 `isis ipv6 enable`。

## 053 6 to 4 隧道实验
1. 目的：R1/R3 配置 6to4 隧道，使两端 IPv6 主机跨越 IPv4 网络连通。
2. 拓扑：R1—IPv4 网络—R3，两端 IPv6 主机，IPv6 地址为 2002::/16 的 6to4 格式。
3. 关键配置：
```
[R1]interface tunnel 0 mode ipv6-ipv4 6to4
[R1-Tunnel0]ipv6 address 2002:6401:101:2::1 64
[R1-Tunnel0]source g0/1
[R1]ipv6 route-static :: 0 tunnel 0
[R3]ipv6 route-static :: 0 tunnel 0
```
4. 验证：PC4 `ping ipv6 2002:6402:203:1::5` 通。
5. 易错：IPv6 地址须内嵌 IPv4 地址（2002:6401:0101::）；隧道 source 指向 IPv4 出口；两端都需 IPv4 默认路由 + IPv6 默认路由指向 Tunnel。

## 054 大规模路由综合实验
1. 目的：总公司(AS65001)/分公司(AS65002) BGP + 办事处 RIPv2 综合：BGP 流量负载均衡、双向引入、路由过滤与只发本 AS 路由。
2. 拓扑：R1-R7；总/分公司双线相连；办事处 RIPv2 接 R2；企业内 A/B 流；除 R7 外 Loopback0 X.X.X.X/32 作 Router-id 与 IBGP 地址。
3. 关键配置：网页仅需求（无解法）。相关：`group in internal`、`peer ... next-hop-local`、`apply as-path` 分流、`import-route rip/bgp` + route-policy、`advertise-community`、`silent-interface`、区域认证、`ospf cost`。
4. 验证：`display bgp routing-table ipv4` / `display ip routing-table` 看 A/B 流路径与互通范围。
5. 排错思路（据需求推导）：①分流查 AS_path 策略方向 ②办事处分流查 RIP/BGP 双向引入策略 ③分公司间隔离查出站发布过滤 ④避免等价查 ospf cost。

## 055 Hybrid 实验
1. 目的：用 Hybrid 接口实现 Vlan20、Vlan30 都能访问 Vlan10，但 Vlan20 与 Vlan30 之间不能互访。
2. 拓扑：SW1 的 G1/0/1、G1/0/2、G1/0/3 分别接 PC2(Vlan10)、PC3(Vlan20)、PC4(Vlan30)。
3. 关键配置：
```
[SW1]vlan 10
[SW1]vlan 20
[SW1]vlan 30
[SW1-GigabitEthernet1/0/1]port link-type hybrid
[SW1-GigabitEthernet1/0/1]port hybrid pvid vlan 10
[SW1-GigabitEthernet1/0/1]port hybrid vlan 10 20 30 untagged
[SW1-GigabitEthernet1/0/2]port hybrid pvid vlan 20
[SW1-GigabitEthernet1/0/2]port hybrid vlan 10 20 untagged
[SW1-GigabitEthernet1/0/3]port hybrid pvid vlan 30
[SW1-GigabitEthernet1/0/3]port hybrid vlan 10 30 untagged
```
4. 验证：PC3、PC4 ping 192.168.1.10 通；PC3 ping PC4(192.168.1.2) 超时。
5. 易错：核心是放行列表差异——接 PC2 口放行 10/20/30，接 PC3/PC4 口只放行 10 与本端 Pvid，故二者不通；`untagged` 表示剥离标签转发。

## 056 MVRP 实验
1. 目的：全互联口配 Trunk + MVRP，使 SW1 只传递本机 VLAN 而不学习，SW2/SW3 动态学习并传递 VLAN 信息。
2. 拓扑：SW1—SW2—SW3，交换机互连口 Trunk 放行所有 VLAN。
3. 关键配置：
```
[SW1]mvrp global enable
[SW1-GigabitEthernet1/0/1]mvrp enable
[SW1-GigabitEthernet1/0/1]mvrp registration fixed    // 只传递、不学习
[SW2]mvrp global enable
[SW2-GigabitEthernet1/0/1]mvrp enable
[SW2-GigabitEthernet1/0/2]mvrp enable
[SW3]mvrp global enable
[SW3-GigabitEthernet1/0/1]mvrp enable                // Normal 默认，双向学习传递
```
4. 验证：SW1 建 Vlan10 → SW2/SW3 都学到；SW3 建 Vlan20 → SW2 学到、SW1 未学到。
5. 易错：MVRP 须先全局 `mvrp global enable` 再接口 `mvrp enable`；`fixed` 模式只注册静态 VLAN 且不学习，Normal 才双向学习传递。

## 本组共性要点

**OSPF**
- 建进程：`ospf [router-id x.x.x.x]` → `area N` → `network 网段 反掩码`；推荐环回口作 Router-id。
- 默认路由：`ip route-static 0.0.0.0 0 下一跳` + `default-route-advertise`（已有默认路由则不加 always）。
- 细节：`silent-interface`（业务口不发协议报文）、`ospf cost`（选路/避免等价）、`stub`（末节区域过滤 5类 LSA）、`authentication-mode simple plain`（区域全体一致）。
- 聚合：`abr-summary x mask`（ABR 在路由传入区域视图）；过滤：`filter-policy acl/prefix-list import`（过滤计算结果）；RIP 侧聚合为 `rip summary-address`（出接口）。
- 验证：`display ospf peer/routing/interface`、`display ip routing-table`（O_INTRA/O_INTER/O_ASE2）。

**BGP**
- 邻居：`bgp AS` → `peer x as-number`（EBGP 直连、IBGP 环回口）→ `connect-interface LoopBack0` → `address-family ipv4/ipv6 unicast` → `peer x enable`；向 IBGP/联盟内 EBGP 传 EBGP 路由配 `peer x next-hop-local`。
- 宣告/聚合：`network x mask`；`aggregate x mask detail-suppressed`（仅手动聚合能聚合 network 路由并抑制明细）。
- 解决黑洞：`import-route bgp` 到 IGP（中间设备未跑 BGP 时）。
- 选路四属性：MED=`apply cost`（越小优，export）、Preferred-value=`apply preferred-value`（越大优，import，私有）、AS_path=`apply as-path`（越短优）、Local-pref=`apply local-preference`（越大优，export）；route-policy 末尾加空 permit 节点。
- 高级：`group in internal` 对等体组；RR=`peer in reflect-client` + `reflector cluster-id`；联盟=`confederation id` / `confederation peer-as`；团体=`apply community no-export` + 沿途 `advertise-community`。
- 验证：`display bgp peer ipv4/peer ipv6`、`display bgp routing-table ipv4/ipv6`（`>` 最优、i/e 前缀、MED/LocPrf/PrefVal/Path）；业务互通用 `ping -a 源地址`。

**IS-IS**
- `isis 1` → `network-entity NET` → 接口 `isis enable 1`；`is-level level-1` 控制纯 L1，连多区的中间系统用接口 `isis circuit-level level-1` 避免多余邻接。
- `isis cost` 改开销；路由渗透 `address-family ipv4` → `import-route isis level-2 into level-1`（让 L1 学到 L2 明细，避免只走默认路由）；认证 `isis authentication-mode simple plain`（骨干 L2 接口）。
- 验证：`display isis peer`（L1/L2 类型）、`display ip routing-table`（IS_L1/IS_L2）。

**路由策略与过滤**
- ACL：`acl basic 2000` + `rule permit/deny source x 反掩码`；前缀列表：`ip prefix-list name index deny/permit 网段 掩码 [less-equal|greater-equal]`（环回口 /32 用 `less-equal 32`）。
- 策略：`route-policy name permit node N` + `if-match ip address acl/prefix-list` + `apply ...`；末尾空 permit 节点放行其他路由。
- 调用：协议下 `import-route X route-policy ...`、`filter-policy ... import/export`、`peer x route-policy ... import/export`；PBR 用 `policy-based-route` + 接口 `ip policy-based-route`（以太网出口只能 `apply next-hop`）。

**排错套路（本组排错实验通用）**
1. 邻居/邻接起不来：`display ospf peer` / `display isis peer` / `display bgp peer ipv4` → 查 AS/区域号/Router-id/NET、更新源 `connect-interface`、Hello/Dead 一致、认证一致、MTU、物理直连。
2. 路由缺失：`display ip routing-table` 看有无该前缀 → 逆序追查宣告(`network`)/引入(`import-route`)/聚合(`abr-summary`/`aggregate`)/过滤(`filter-policy`、`route-policy`、`prefix-list`)。
3. 选路不符：`display bgp routing-table ipv4` 看属性与 `>` 标志；IGP 用 `display ospf routing` / `isis cost`，必要时改 Cost/MED/PV/LocPref/AS_path。
4. 主备倒换验证：在备用链路上 `shutdown` 主接口 → `display ip routing-table` 看是否切到浮动静态（preference>RIP 100）或备用路径 → `undo shutdown` 恢复。
5. 黑洞/不通：中间设备未跑 BGP 时 `import-route bgp` 进 IGP；BGP 只传业务网段须 `ping -a` 带源测试；业务网段禁协议报文用 `silent-interface`。
6. 认证排错：`reset ospf process` / 重启接口或 IS-IS 进程后邻居应仍 Up，否则认证参数不一致。
7. 排错实验标准流程：按需求逐条核对配置 → display 验证 → 定位到具体协议/接口 → 修复 → 再 display + 倒换测试 → 撰写排错报告。
