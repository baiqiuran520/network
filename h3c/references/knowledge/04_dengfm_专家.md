# dengfm 专家实验蒸馏（079-091）

> 来源：邓方鸣-在线云识（dengfm.com），仅供个人学习。以下为 079-091 共 13 篇实验手册的精读笔记，命令保留 H3C Comware 提示符风格。

## 079 GRE VPN 实验

1. **实验目的**：在 R1、R3 间建立 GRE 隧道，使两端私网通过公网互相访问，并用 RIPv2 传递私网路由。
2. **拓扑与设备**：2 台路由器 R1（公网 100.1.1.1，私网 192.168.1.0/24）、R3（公网 100.2.2.3，私网 192.168.2.0/24），中间为公网；GRE Tunnel0 网段 192.168.3.0/24。无 AS 规划。
3. **关键配置命令**：
   ```
   [R1]interface tunnel 0 mode gre
   [R1-Tunnel0]ip address 192.168.3.1 24
   [R1-Tunnel0]source g0/0
   [R1-Tunnel0]destination 100.2.2.3
   [R1]rip
   [R1-rip-1]version 2
   [R1-rip-1]undo summary
   [R1-rip-1]network 192.168.3.0
   [R1-rip-1]network 192.168.1.0
   ```
   R3 配置对称：Tunnel0 地址 192.168.3.3/24，destination 100.1.1.1，RIP 宣告 192.168.3.0 与 192.168.2.0。
4. **验证命令与预期结果**：`<PC4>ping 192.168.2.5` — 5 个 ICMP 回复均通（ttl=255）。原文未给出 `display interface Tunnel` 输出。
5. **易错点**：Tunnel 的 source/destination 必须是本端/对端**公网地址**；必须把 Tunnel 口网段宣告进 RIP，否则私网路由无法指向隧道；RIPv2 需 `undo summary` 关闭自动聚合。

## 080 IPsec VPN 实验

1. **实验目的**：在 R1、R3 公网出口配置 IPsec VPN，使两端私网加密互访。
2. **拓扑与设备**：R1（公网 100.1.1.1，私网 192.168.1.0/24）、R3（公网 100.2.2.3，私网 192.168.2.0/24）；隧道模式 + ESP（均为默认，无需显式配置）。无 AS 规划。
3. **关键配置命令**：
   ```
   [R1]acl advanced 3000
   [R1-acl-ipv4-adv-3000]rule permit ip source 192.168.1.0 0.0.0.255 destination 192.168.2.0 0.0.0.255
   [R1]ike proposal 1
   [R1-ike-proposal-1]authentication-method pre-share
   [R1-ike-proposal-1]encryption-algorithm aes-cbc-128
   [R1]ike keychain r3
   [R1-ike-keychain-r3]pre-shared-key address 100.2.2.3 key simple 123456
   [R1]ike profile r3
   [R1-ike-profile-r3]keychain r3
   [R1-ike-profile-r3]local-identity address 100.1.1.1
   [R1-ike-profile-r3]match remote identity address 100.2.2.3
   [R1-ike-profile-r3]proposal 1
   [R1]ipsec transform-set r3
   [R1-ipsec-transform-set-r3]esp authentication-algorithm sha1
   [R1-ipsec-transform-set-r3]esp encryption-algorithm aes-cbc-128
   [R1]ipsec policy r3 1 isakmp
   [R1-ipsec-policy-isakmp-r3-1]security acl 3000
   [R1-ipsec-policy-isakmp-r3-1]ike-profile r3
   [R1-ipsec-policy-isakmp-r3-1]transform-set r3
   [R1-ipsec-policy-isakmp-r3-1]remote-address 100.2.2.3
   [R1-GigabitEthernet0/0]ipsec apply policy r3
   ```
   R3 配置方法与 R1 一致，本端/对端地址对调。
4. **验证命令与预期结果**：`<PC4>ping 192.168.2.5` — 通（ttl=253，表明经过隧道封装）。原文未给 `display ipsec session/sa` 输出。
5. **易错点**：默认即为隧道模式 + ESP，转换集无需配 `mode`/`protocol`；IPsec 策略必须下发在**公网接口**；IKE keychain/profile 的身份地址与 remote-address 必须与对端公网地址严格对应。

## 081 GRE over IPsec VPN 实验

1. **实验目的**：总部（固定公网）以**策略模板**简化配置，与两个动态地址的分支建立 GRE over IPsec，实现三站点内网互访并以 RIPv2 传递私网路由。
2. **拓扑与设备**：R1 北京总部（Loopback0 10.10.10.1 匹配感兴趣流，Loopback1 模拟业务网段，FQDN `bj`）、R3 上海分支（Loopback0 10.10.10.3，FQDN `sh`）、R4 武汉分支（FQDN `wh`）、R2（DHCP 服务器给分支动态分配地址）；R1 Tunnel0→10.10.10.3、Tunnel1→10.10.10.4；分支无固定公网 IP，采用**野蛮模式 + FQDN** 识别。无 AS 规划。
3. **关键配置命令**：
   ```
   [R1]interface Tunnel0 mode gre
   [R1-Tunnel0]ip address 10.1.1.1 24
   [R1-Tunnel0]source LoopBack 0
   [R1-Tunnel0]destination 10.10.10.3
   [R1]ike identity fqdn bj
   [R1]ike proposal 1
   [R1]ike keychain fz
   [R1-ike-keychain-fz]pre-shared-key hostname sh key simple 123456
   [R1-ike-keychain-fz]pre-shared-key hostname wh key simple 123456
   [R1]ike profile sh
   [R1-ike-profile-sh]exchange-mode aggressive
   [R1-ike-profile-sh]match remote identity fqdn sh
   [R1-ike-profile-sh]proposal 1
   [R1-ike-profile-sh]keychain fz
   [R1]ipsec transform-set fz
   [R1-ipsec-transform-set-fz]esp authentication-algorithm sha1
   [R1-ipsec-transform-set-fz]esp encryption-algorithm aes-cbc-128
   [R1]ipsec policy-template sh 1
   [R1-ipsec-policy-template-sh-1]transform-set fz
   [R1-ipsec-policy-template-sh-1]ike-profile sh
   [R1]ipsec policy fz 1 isakmp template sh
   [R1]ipsec policy fz 2 isakmp template wh
   [R1-GigabitEthernet0/0]ipsec apply policy fz
   ```
   分支 R3（主动发起方，需配感兴趣流；总部固定 IP 无需配）：
   ```
   [R3]acl advanced 3000
   [R3-acl-ipv4-adv-3000]rule permit ip source 10.10.10.3 0 destination 10.10.10.1 0
   [R3]ike profile bj
   [R3-ike-profile-bj]exchange-mode aggressive
   [R3-ike-profile-bj]match remote identity fqdn bj
   [R3-ike-profile-bj]proposal 1
   [R3-ike-profile-bj]keychain bj
   [R3]ipsec policy bj 1 isakmp
   [R3-ipsec-policy-isakmp-bj-1]security acl 3000
   [R3-ipsec-policy-isakmp-bj-1]remote-address 100.1.1.1
   [R3-ipsec-policy-isakmp-bj-1]ike-profile bj
   [R3-ipsec-policy-isakmp-bj-1]transform-set bj
   ```
   关键静态路由（防止重复 GRE 封装）：
   ```
   [R1]ip route-static 10.10.10.3 32 100.1.1.2
   [R1]ip route-static 10.10.10.4 32 100.1.1.2
   [R3]ip route-static 10.10.10.1 32 100.2.2.2
   [R4]ip route-static 10.10.10.1 32 100.3.3.2
   ```
   另在 R1/R3/R4 配置 RIPv2，宣告 Tunnel 口网段和各自业务网段。
4. **验证命令与预期结果**：R1/R3/R4 以 Loopback0 为源 Ping 其他分支业务网段，可以 Ping 通。（原文未给出 display 命令输出。）
5. **易错点/排错要点**：RIP 只能宣告主类网络 → Tunnel 源/目的 Loopback0 地址被迫宣告进 RIP，下一跳指向 Tunnel 口；按最长掩码匹配，GRE 封装后的报文会再次发往 Tunnel 口**重复封装**，导致 Tunnel 频繁 UP/DOWN。必须配置到对端 Loopback0 的 /32 静态路由、下一跳指向公网，使 GRE 封装后正确送公网口做 IPsec 封装。另一易错点：总部固定 IP 可用模板且无需感兴趣流；动态地址分支必须配感兴趣流、野蛮模式与 FQDN 身份。

## 082 IPsec over GRE VPN 实验

1. **实验目的**：R1、R3 先建 GRE 隧道，再在 Tunnel 口上承载 IPsec 加密两端私网，并用 OSPF 传递私网路由。
2. **拓扑与设备**：R1/R3 公网互联，各自 Loopback0 模拟业务网段（192.168.1.0/24 ↔ 192.168.2.0/24）；Tunnel0 网段 10.1.1.0/24；**IPsec 身份与对端地址均使用 Tunnel 口地址**（10.1.1.1 / 10.1.1.3）。无 AS 规划。
3. **关键配置命令**：
   ```
   [R1]interface tunnel 0 mode gre        // source/destination 为双方公网地址
   [R1]acl advanced 3000                  // 感兴趣流为双方私网网段
   [R1]ike keychain r3
   [R1-ike-keychain-r3]pre-shared-key address 10.1.1.3 key simple 123456
   [R1]ike profile r3
   [R1-ike-profile-r3]proposal 1
   [R1-ike-profile-r3]keychain r3
   [R1-ike-profile-r3]local-identity address 10.1.1.1
   [R1-ike-profile-r3]match remote identity address 10.1.1.3
   [R1]ipsec policy r3 1 isakmp
   [R1-ipsec-policy-isakmp-r3-1]security acl 3000
   [R1-ipsec-policy-isakmp-r3-1]transform-set r3
   [R1-ipsec-policy-isakmp-r3-1]ike-profile r3
   [R1-ipsec-policy-isakmp-r3-1]remote-address 10.1.1.3
   [R1-Tunnel0]ipsec apply policy r3      // 关键：策略下发在 Tunnel 口
   ```
   R3 对称配置，地址对调；OSPF 宣告业务网段和 Tunnel 口所在网段。
4. **验证命令与预期结果**：R1 以业务网段为源 Ping R3 业务网段通，且：
   - `display ike sa` — `1  10.1.1.3  RD  IPsec`（IKE SA READY）
   - `display ipsec sa` — `Interface: Tunnel0`，`Encapsulation mode: tunnel`，`local 10.1.1.1 / remote 10.1.1.3`，Flow `192.168.1.0/24 → 192.168.2.0/24`，`Transform set: ESP-ENCRYPT-AES-CBC-128 ESP-AUTH-SHA1`，入/出方向 SA `Status: Active`。
5. **易错点**：IPsec 策略必须下发在 **Tunnel 口**（与 080/081 下发在公网口相反）；IKE keychain、local-identity、match remote identity、remote-address 全部使用 Tunnel 口地址；与 081 对比，本实验是"先 GRE 后 IPsec"，封装顺序不同。

## 083 VPN 排错实验

1. **实验目的**：排除 GRE over IPsec 总部分支组网中的所有故障，使网络符合需求并完成排错报告。
2. **拓扑与设备**：与 081 完全相同 —— R1 总部（固定公网 + Loopback0 感兴趣流 + Loopback1 业务）、R3 上海、R4 武汉、R2（DHCP 给分支动态分配地址）；总部用 IPsec 策略模板、野蛮模式 + FQDN，总部与分支间 RIPv2 传递内网路由。
3. **关键配置命令**：原文仅给出实验需求与拓扑下载链接，**未给出具体故障清单与修复命令**，不可臆造；可将 081 的完整配置作为逐项核对基线。
4. **验证命令与预期结果**：以 Loopback0 为源 Ping 各分支业务网段；辅以 `display ip interface brief`、`display ip routing-table`、`display ike sa`、`display ipsec sa` 逐段确认。预期：三站点内网互通、SA 正常建立。
5. **易错点/排错要点**：按"公网连通与默认路由 → DHCP 地址分配 → Tunnel 源目/GRE → IKE 第一阶段（野蛮模式、FQDN、预共享密钥）→ IPsec 转换集/策略模板下发接口 → RIPv2 宣告 → 到对端 Loopback0 的 /32 静态路由（防重复 GRE 封装）"顺序定位。原文未列明具体故障，也未提及 HCL 镜像支持度。

## 084 BGP MPLS VPN 实验

1. **实验目的**：h3c、huawei 两企业租用同一运营商 MPLS 网络组建 BGP/MPLS VPN，跨站点互访且私网地址复用时通过多 VRF 隔离。
2. **拓扑与设备**：运营商 AS 100：PE1（1.1.1.1）—P（2.2.2.2）—PE2（3.3.3.3），Loopback0 作 LSR-id，公网跑 OSPF、LDP 建 LSP；PE1 下挂 CE1(h3c)/CE2(huawei)，PE2 下挂 CE3/CE4；PE 间用 Loopback0 建 MP-IBGP（vpnv4）。RD/RT：h3c 100:1、huawei 100:2（分别 import/export）。
3. **关键配置命令**：
   ```
   [PE1]mpls lsr-id 1.1.1.1
   [PE1]mpls ldp
   [PE1-GigabitEthernet0/0]mpls enable
   [PE1-GigabitEthernet0/0]mpls ldp enable
   [PE1]ip vpn-instance h3c
   [PE1-vpn-instance-h3c]route-distinguisher 100:1
   [PE1-vpn-instance-h3c]vpn-target 100:1 import-extcommunity
   [PE1-vpn-instance-h3c]vpn-target 100:1 export-extcommunity
   [PE1-GigabitEthernet0/1]ip binding vpn-instance h3c
   [PE1-GigabitEthernet0/1]ip address 10.1.1.1 24
   [PE1]ospf 11 vpn-instance h3c
   [PE1-ospf-11-area-0.0.0.0]network 10.1.1.0 0.0.0.255
   [PE1]bgp 100
   [PE1-bgp-default]peer 3.3.3.3 as-number 100
   [PE1-bgp-default]peer 3.3.3.3 connect-interface LoopBack 0
   [PE1-bgp-default]address-family vpnv4
   [PE1-bgp-default-vpnv4]peer 3.3.3.3 enable
   [PE1-bgp-default]ip vpn-instance h3c
   [PE1-bgp-default-ipv4-h3c]import-route ospf 11
   [PE1]ospf 11
   [PE1-ospf-11]import-route bgp
   ```
4. **验证命令与预期结果**：CE 上以 Loopback0 为源 Ping 同公司远端私网业务网段，可以 Ping 通；各私网路由只在本企业内部传递。
5. **易错点**：接口 `ip binding vpn-instance` 会清除已有 IP（提示 `Some configurations on the interface are removed`），须先绑定 VRF 再配 IP；MP-BGP 必须在 `address-family vpnv4` 下 `peer enable`；BGP 与各 OSPF 实例**双向**互相引入缺一不可；RD 用于区分重叠路由，RT 控制路由的导入/导出。

## 085 MPLS VPN 跨域实验（Option A）

1. **实验目的**：AS 100、AS 200 两个运营商通过 MPLS VPN 互联同名 VPN1/VPN2，ASBR 间用**子接口 + 普通 IPv4 BGP** 传递私网路由，实现跨 AS 的同 VPN 站点互访。
2. **拓扑与设备**：PE1—ASBR1（AS 100）↔ ASBR2—PE2（AS 200）；各 AS 内 OSPF + LDP，LSR-id 依次 1.1.1.1/2.2.2.2/3.3.3.3/4.4.4.4；ASBR 互联口划分 g0/1.1（dot1q vid 10，VPN1，100.4.4.0/24）与 g0/1.2（vid 20，VPN2，100.5.5.0/24）；PE 与 ASBR 上均创建 vpn1/vpn2，RD/RT 为 100:1 / 100:2（`both`）。
3. **关键配置命令**：
   ```
   [PE1]ip vpn-instance vpn1
   [PE1-vpn-instance-vpn1]route-distinguisher 100:1
   [PE1-vpn-instance-vpn1]vpn-target 100:1 both
   [PE1-GigabitEthernet0/1]ip binding vpn-instance vpn1
   [ASBR1]interface g0/1.1
   [ASBR1-GigabitEthernet0/1.1]ip binding vpn-instance vpn1
   [ASBR1-GigabitEthernet0/1.1]vlan-type dot1q vid 10
   [ASBR1-GigabitEthernet0/1.1]ip address 100.4.4.1 24
   [ASBR1]bgp 100
   [ASBR1-bgp-default]ip vpn-instance vpn1
   [ASBR1-bgp-default-vpn1]peer 100.4.4.2 as 200
   [ASBR1-bgp-default-vpn1]address-family ipv4
   [ASBR1-bgp-default-ipv4-vpn1]peer 100.4.4.2 enable
   ```
   另：各 AS 内 PE↔ASBR 建 MP-IBGP（vpnv4，Loopback0）；PE 上 BGP↔OSPF 实例互相引入。
4. **验证命令与预期结果**：各设备查询路由表可正确学习路由；CE 以 Loopback0 为源 Ping 同 VPN 对端私网业务地址，可以 Ping 通。
5. **易错点**：Option A 是"背靠背 VRF"——ASBR 间跑**普通 IPv4 EBGP**（不是 vpnv4），不同 VPN 靠子接口（dot1q）+ VRF 隔离；ASBR 上也必须创建同名 VPN 实例并配相同 RD/RT；子接口须先 `ip binding vpn-instance`；ASBR 互联链路不跑 LDP（原文仅在域内接口使能 LDP）。

## 086 MPLS VPN 跨域实验（Option B）

1. **实验目的**：ASBR 之间直接建立 **MP-EBGP** 传递 vpnv4 路由，无需在 ASBR 划子接口，实现跨 AS 的同 VPN 站点互访。
2. **拓扑与设备**：PE1—ASBR1（AS 100）↔ ASBR2—PE2（AS 200）；域内 OSPF + LDP；**ASBR 互联口只使能 MPLS、不使能 LDP**；PE↔ASBR 为 MP-IBGP（vpnv4），ASBR1↔ASBR2 为 MP-EBGP；VPN 实例只在 PE 上创建（RD/RT 100:1、100:2 `both`）。
3. **关键配置命令**：
   ```
   [ASBR1]mpls lsr-id 2.2.2.2
   [ASBR1]interface g0/1
   [ASBR1-GigabitEthernet0/1]mpls enable      // 不配 mpls ldp enable
   [ASBR1]bgp 100
   [ASBR1-bgp-default]peer 100.2.2.3 as-number 200
   [ASBR1-bgp-default]address-family vpnv4
   [ASBR1-bgp-default-vpnv4]peer 100.2.2.3 enable
   [ASBR1-bgp-default-vpnv4]undo policy vpn-target
   ```
   ASBR2 对称配置；PE 上 VPN 实例、OSPF 多实例、BGP↔OSPF 互相引入同 084/085。
4. **验证命令与预期结果**：各设备路由表正确学习；CE 以 Loopback0 为源 Ping 同 VPN 对端私网业务地址，可以 Ping 通。
5. **易错点**：ASBR 互联口**只开 MPLS 不开 LDP**；ASBR 必须配置 `undo policy vpn-target`，否则默认按 RT 过滤会丢弃跨域 vpnv4 路由；ASBR 上无需创建 VPN 实例与子接口（这是与 Option A 的关键区别）。

## 087 MPLS VPN 跨域实验（Option C）

1. **实验目的**：PE1 与 PE2 直接建立**多跳 MP-EBGP** 传 vpnv4 路由，ASBR 仅作 P 设备，通过发布**带标签的 IPv4 路由**拼接出端到端 MPLS 路径，实现跨域无缝 LSP。
2. **拓扑与设备**：PE1—ASBR1（AS 100）↔ ASBR2—PE2（AS 200）；域内 OSPF + LDP，ASBR 互联口只使能 MPLS；域内 PE↔ASBR 为 IPv4 IBGP，ASBR↔ASBR 为 IPv4 EBGP，PE1↔PE2（1.1.1.1 ↔ 4.4.4.4）为多跳 MP-EBGP；ASBR 用 route-policy 为 IPv4 路由打 MPLS 标签，所有 IPv4 BGP 邻居开启 `label-route-capability`。
3. **关键配置命令**：
   ```
   [ASBR1]bgp 100
   [ASBR1-bgp-default]peer 1.1.1.1 as-number 100
   [ASBR1-bgp-default]peer 1.1.1.1 connect-interface LoopBack0
   [ASBR1-bgp-default]peer 100.2.2.3 as-number 200
   [ASBR1-bgp-default-ipv4]peer 1.1.1.1 enable
   [ASBR1-bgp-default-ipv4]peer 100.2.2.3 enable
   [ASBR1-bgp-default-ipv4]network 1.1.1.1 32
   [ASBR1-bgp-default-ipv4]peer 1.1.1.1 next-hop-local
   [PE1]bgp 100
   [PE1-bgp-default]peer 4.4.4.4 as-number 200
   [PE1-bgp-default]peer 4.4.4.4 connect-interface LoopBack0
   [PE1-bgp-default]peer 4.4.4.4 ebgp-max-hop 10
   [PE1-bgp-default]address-family vpnv4
   [PE1-bgp-default-vpnv4]peer 4.4.4.4 enable
   [PE1-bgp-default-ipv4]peer 2.2.2.2 label-route-capability
   [ASBR1-bgp-default-ipv4]peer 100.2.2.3 label-route-capability
   [ASBR1]route-policy in permit node 10
   [ASBR1-route-policy-in-10]if-match mpls-label
   [ASBR1-route-policy-in-10]apply mpls-label
   [ASBR1]route-policy out permit node 10
   [ASBR1-route-policy-out-10]apply mpls-label
   [ASBR1-bgp-default-ipv4]peer 1.1.1.1 route-policy in export
   [ASBR1-bgp-default-ipv4]peer 100.2.2.3 route-policy out export
   ```
   PE 上 BGP↔OSPF 实例互相引入同前；原文 ASBR2 处 `peer 4.4.4.4 as-number 100` 与其同 AS 的 PE2 规划不符，疑为原文笔误（照录供核对）。
4. **验证命令与预期结果**：各设备路由表正确学习；CE 以 Loopback0 为源 Ping 同 VPN 对端私网业务地址，可以 Ping 通。
5. **易错点**：`ebgp-max-hop 10` 必须大于两台 PE 间实际跳数；对端 PE Loopback 必须先经 BGP 可达才能建 MP-EBGP；ASBR 互联口无 LDP，靠 `label-route-capability` + route-policy 打/换标签形成完整 LSP；与 Option B 不同，Option C 的 ASBR 不传 vpnv4，无需 `undo policy vpn-target`。

## 088 QOS 实验

1. **实验目的**：对 R1→R3 方向业务流做分类、标记、监管与队列调度：A 流标记优先级 2（EF，≤10M）、B 流标记优先级 7（AF，≥20M）。
2. **拓扑与设备**：R1—R2—R3；R1/R3 环回口模拟业务网段；A 流 192.168.1.0/24→192.168.2.0/24，B 流 172.16.1.0/24→172.16.2.0/24。无 AS 规划。
3. **关键配置命令**：
   ```
   [R1]acl advanced 3001    // A 流；acl advanced 3002 匹配 B 流
   [R1]traffic classifier aliu
   [R1-classifier-aliu]if-match acl 3001
   [R1]traffic behavior aliu
   [R1-behavior-aliu]remark ip-precedence 2
   [R1]traffic behavior bliu
   [R1-behavior-bliu]remark ip-precedence 7
   [R1]qos policy yewu
   [R1-qospolicy-yewu]classifier aliu behavior aliu
   [R1-qospolicy-yewu]classifier bliu behavior bliu
   [R1-GigabitEthernet0/0]qos apply policy yewu outbound
   [R2-GigabitEthernet0/0]qos car inbound any cir 20000 green pass red remark-prec-pass 2
   [R2]traffic classifier y2
   [R2-classifier-y2]if-match ip-precedence 2
   [R2]traffic classifier y7
   [R2-classifier-y7]if-match ip-precedence 7
   [R2]traffic behavior y2
   [R2-behavior-y2]queue ef bandwidth 10000
   [R2]traffic behavior y7
   [R2-behavior-y7]queue af bandwidth 20000
   [R2]qos policy yewu
   [R2-qospolicy-yewu]classifier y2 behavior y2
   [R2-qospolicy-yewu]classifier y7 behavior y7
   [R2-GigabitEthernet0/1]qos apply policy yewu outbound
   ```
4. **验证命令与预期结果**：原文未给 display 输出；按设计，A 流 IP 优先级 2 享受 EF、最大带宽 10M，B 流优先级 7 享受 AF、保证带宽 20M，监管超限流量被重标记为优先级 2。
5. **易错点**：标记在 R1 **出方向**、CAR 监管在 R2 **入方向**、队列调度在 R2 **出方向**，方向不可颠倒；`cir 20000` 单位为 kbps（20M）；超限红色流量被重标记为优先级 2 后按 EF 限速，需理解设计意图；类/行为/策略名称须在绑定时一致。

## 089 VXLAN 实验

1. **实验目的**：SW1、SW3 下挂同属 VLAN 100 的 PC，穿越三层物理网络通过静态 VXLAN 隧道实现逻辑同网段二层互通。
2. **拓扑与设备**：SW1（Loopback 1.1.1.1）—SW2—SW3（Loopback 3.3.3.3），三台 SW 跑 OSPF 使 Loopback 互通；PC4/PC5 位于 VLAN 100；VXLAN VNI 100、VSI `vpna`，Tunnel0 源目为双方 Loopback。无 AS 规划。
3. **关键配置命令**：
   ```
   [SW1]l2vpn enable
   [SW1]vsi vpna
   [SW1-vsi-vpna]vxlan 100
   [SW1]interface Tunnel0 mode vxlan
   [SW1-Tunnel0]source 1.1.1.1
   [SW1-Tunnel0]destination 3.3.3.3
   [SW1-vsi-vpna-vxlan-100]tunnel 0
   [SW1]interface g1/0/2
   [SW1-GigabitEthernet1/0/2]service-instance 100
   [SW1-GigabitEthernet1/0/2-srv100]encapsulation s-vid 100
   [SW1-GigabitEthernet1/0/2-srv100]xconnect vsi vpna
   ```
   SW3 对称配置（source 3.3.3.3 / destination 1.1.1.1）。
4. **验证命令与预期结果**：`<H3C>ping 192.168.1.2` — PC4 与 PC5 同网段互通（5 个 ICMP 回复）。原文未给 `display l2vpn` 输出。
5. **易错点**：必须先 `l2vpn enable`；VXLAN 隧道源目使用 Loopback 且底层 Loopback 须经 OSPF 可达；VXLAN 要在 VSI 下与 Tunnel 绑定；接 PC 的物理口用 `service-instance` + `encapsulation s-vid 100` 匹配 VLAN 帧，再 `xconnect vsi vpna`。原文未提及 HCL 对 VXLAN 的镜像支持度提醒，不作臆测。

## 090 EVPN 实验

1. **实验目的**：以 BGP EVPN 为控制平面，在分布式网关场景实现同 VXLAN 内基于 ARP 代答的二层互通，以及跨 VXLAN 基于对称 IRB（L3 VNI 1000）的三层互通。
2. **拓扑与设备**：VTEP1（1.1.1.1）、Spine（2.2.2.2）、VTEP2（3.3.3.3）；Underlay OSPF；Spine 为 IBGP EVPN 路由反射器，VTEP 为反射客户端；VTEP1/VTEP2 分别下挂 VXLAN10、VXLAN20 的 VM；VPN 实例 `user1`（RD 1:1，IPv4 RT 2:2，EVPN RT 1:1）；L3 VNI 1000。
3. **关键配置命令**：
   ```
   [VTEP1]l2vpn enable
   [VTEP1]vxlan tunnel mac-learning disable
   [VTEP1]vxlan tunnel arp-learning disable
   [VTEP1]bgp 100
   [VTEP1-bgp-default]peer 2.2.2.2 as-number 100
   [VTEP1-bgp-default]peer 2.2.2.2 connect-interface LoopBack0
   [VTEP1-bgp-default]address-family l2vpn evpn
   [VTEP1-bgp-default-evpn]peer 2.2.2.2 enable
   [VTEP1]ip vpn-instance user1
   [VTEP1-vpn-instance-user1]route-distinguisher 1:1
   [VTEP1-vpn-ipv4-user1]vpn-target 2:2
   [VTEP1-vpn-evpn-user1]vpn-target 1:1
   [VTEP1]vsi vpn1
   [VTEP1-vsi-vpn1]arp suppression enable
   [VTEP1-vsi-vpn1]vxlan 10
   [VTEP1-vsi-vpn1]evpn encapsulation vxlan
   [VTEP1-vsi-vpn1-evpn-vxlan]route-distinguisher auto
   [VTEP1-vsi-vpn1-evpn-vxlan]vpn-target auto
   [VTEP1]interface Vsi-interface 1
   [VTEP1-Vsi-interface1]ip binding vpn-instance user1
   [VTEP1-Vsi-interface1]ip address 192.168.1.254 255.255.255.0
   [VTEP1-Vsi-interface1]mac-address 0001-0001-0001
   [VTEP1-Vsi-interface1]distributed-gateway local
   [VTEP1]interface Vsi-interface 3
   [VTEP1-Vsi-interface3]ip binding vpn-instance user1
   [VTEP1-Vsi-interface3]l3-vni 1000
   [VTEP1-vsi-vpn1]gateway vsi-interface 1
   [VTEP1-GigabitEthernet1/0/2]port link-mode route
   [VTEP1-GigabitEthernet1/0/2]xconnect vsi vpn1
   [Spine]bgp 100
   [Spine-bgp-default]group in internal
   [Spine-bgp-default]peer in connect-interface LoopBack0
   [Spine-bgp-default]peer 1.1.1.1 group in
   [Spine-bgp-default]peer 3.3.3.3 group in
   [Spine-bgp-default-evpn]peer in enable
   [Spine-bgp-default-evpn]peer in reflect-client
   [Spine-bgp-default-evpn]undo policy vpn-target
   ```
   VTEP2 配置与 VTEP1 一致（相同 RT/RD、相同 Vsi-interface IP 与 MAC）；另有 Vsi-interface 2（192.168.2.254/24，mac 0002-0002-0002）及 `vsi vpn2 → vxlan 20`。
4. **验证命令与预期结果**：
   - VM1~VM4 均可互 Ping 通；
   - `display bgp peer l2vpn evpn`（Spine）— 2 个邻居均 `Established`；
   - `display l2vpn mac-address` — 远端 MAC 经 Tunnel0 学习，类型 `EVPN`、`NotAging`；
   - `display arp suppression vsi` — 学习到对端主机 ARP（远端项 Aging 为 N/A）；
   - `display evpn routing-table vpn-instance user1` — `Local L3VNI:1000`，对端主机路由下一跳 3.3.3.3、出接口 Vsi-interface3；
   - Spine 抓包：同 VXLAN 流量用 **L2VNI** 封装，内层源目 MAC 为双方 VM 真实 MAC；跨 VXLAN 流量用 **L3VNI** 封装，内层源目 MAC 为双方 VTEP 的 Router MAC。
5. **易错点**：分布式网关必须关闭隧道 MAC/ARP 学习（`vxlan tunnel mac-learning disable` / `arp-learning disable`），改由 EVPN（RT2/RT5）通告；Spine 作为 RR 必须 `undo policy vpn-target` 才能反射；两台 VTEP 的 Vsi-interface IP/MAC、VPN 实例 RT/RD 必须一致（对称 IRB 要求）；VSI 要绑定 `gateway vsi-interface` 才能做三层转发；同 VXLAN 走 L2VNI、跨 VXLAN 走 L3VNI。原文未提及 HCL 对 EVPN 的镜像支持度提醒。

## 091 IPsec VPN 实验（旁挂设备 + GUI 配置）

1. **实验目的**：深圳总部旁挂 SSL VPN 设备与长沙分公司旁挂 WOC 设备，通过 IPsec VPN 实现两端内网互通。
2. **拓扑与设备**：深圳总部双线路接入（本实验只映射电信线路），出口 AD 旁挂 SSL VPN；长沙分公司出口 AC 旁挂 WOC；两端公网出口做端口映射 UDP 500（IKE）和 UDP 4500（NAT-T）到 VPN 设备；因 VPN 设备旁挂，必须使用**野蛮模式 + FQDN** 身份；本实验为 GUI 操作，无 Comware CLI。
3. **关键配置步骤**（GUI 路径）：
   - 深圳出口 AD：`网络配置-端口映射` → 新建，将电信公网地址的 UDP500、UDP4500 映射到 SSL VPN；
   - 长沙出口 AC：`系统管理-端口映射` → 新增简单规则，将公网 UDP500、UDP4500 映射到 WOC；
   - 深圳 SSL VPN：`IPsec VPN 设置-第一阶段` → 新增（名称、固定 IP=长沙公网、预共享密钥）→ 高级：模式选**野蛮模式**、身份类型 FQDN、配置本端/对端 FQDN；第二阶段新增入站策略（子网=长沙私网）、出站策略（子网=深圳私网）；
   - 长沙 WOC：`IPsec VPN-IPsec 连接` → 新建第一阶段（野蛮模式、深圳公网 IP、预共享密钥、本端/对端 FQDN）；第二阶段入站远程 IP=深圳私网、出站本地 IP=长沙私网；
   - 网关私网路由：深圳 AF、长沙 AC 各配置到对端私网的静态路由，下一跳指向本地 VPN 设备。
4. **验证命令与预期结果**：在 VPN 设备的 `VPN 状态` 查看中可见 IPsec VPN 连接已建立；深圳总部 PC Ping 通长沙分公司内网 PC。
5. **易错点**：旁挂部署必须在两端出口设备映射 **UDP500 和 UDP4500** 两个端口；旁挂场景无法用固定 IP 主模式，必须用野蛮模式 + FQDN；必须在两端网关配置到对端私网的静态路由（下一跳指向旁挂 VPN 设备），否则私网报文不会送到 VPN 设备做公网封装；第二阶段的入站/出站策略子网分别对应对端/本端私网，不可填反。

## 本组共性要点

**1. 封装层次与隧道接口位置（核心区别）**

| 实验 | 封装关系 | IPsec 策略下发位置 / 控制平面 |
|---|---|---|
| 079 GRE VPN | 私网 IP → GRE → 公网 IP | 无加密，RIPv2 传私网路由 |
| 080 IPsec VPN | 私网 IP → ESP 隧道 → 公网 IP | 公网接口；ACL 感兴趣流触发，无 Tunnel 口 |
| 082 IPsec over GRE | 私网 → ESP → GRE → 公网 | **Tunnel 口**；IKE 身份用 Tunnel 口地址 |
| 081/083 GRE over IPsec | 私网 → GRE → ESP → 公网 | **公网口**；Tunnel 源目用 Loopback，总部策略模板适配动态分支 |
| 084-087 BGP/MPLS VPN | 私网路由 → vpnv4 MP-BGP + MPLS 标签 | 域内 LDP；A：子接口+IPv4 EBGP；B：ASBR 间 MP-EBGP；C：PE 间多跳 MP-EBGP + 带标签 IPv4 路由拼 LSP |
| 089 VXLAN | 二层帧 → VXLAN(UDP 4789) → Underlay IP | VSI + Tunnel + service-instance 手工静态建立 |
| 090 EVPN | 在 VXLAN 上叠加 BGP EVPN 控制平面 | RT2/RT5 自动发布 MAC/IP；分布式网关对称 IRB（L2VNI 同段 / L3VNI 跨段） |

**2. 验证套路（由浅入深）**：① 连通性 `ping`（注意 079 用 PC 源、081/084-087 用 Loopback0 源）；② 隧道状态 `display interface Tunnel` / `display ike sa` / `display ipsec sa`；③ 控制平面 `display bgp vpnv4 peer`、`display bgp peer l2vpn evpn`；④ 转发表 `display ip routing-table [vpn-instance]`、`display l2vpn mac-address`、`display arp suppression vsi`、`display evpn routing-table vpn-instance`；⑤ 抓包确认封装（EVPN 中 L2VNI 内层为 VM 真实 MAC，L3VNI 内层为 VTEP Router MAC）。

**3. 通用设计原则**：RD 用于区分重叠路由前缀，RT（import/export）控制 VRF 之间路由收发；多 VRF/多 VPN 实例解决地址复用冲突；PE/ASBR/网关设备必须先绑定 VRF 再配 IP（绑定会清除接口 IP）。

**4. 身份与模式选择**：对端固定公网 IP 可用主模式 + `address` 身份（如 080）；对端动态地址或旁挂部署必须用**野蛮模式 + FQDN** 身份（如 081、083、091）。总部侧可用 `ipsec policy-template` 简化多分支配置，动态分支侧配感兴趣流主动发起。

**5. 镜像说明**：本组 13 篇原文均未给出 HCL 对 MPLS/VXLAN/EVPN 的镜像支持度提醒，故本笔记不作臆测；其中 091 为防火墙/SSL VPN/WOC 的 GUI 配置实验，不涉及路由器 Comware CLI。
