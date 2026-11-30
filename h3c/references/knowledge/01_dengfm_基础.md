# dengfm 基础实验蒸馏（014-033）

> 来源：dengfm 实验教程库（邓方鸣-在线云识），H3C Comware V7 / HCL 模拟器。命令均来自原文，未臆造；纯计算题的答案标注为推算。

## 014 IP和TCP抓包分析

- **目的**：在链路上抓包，分析 ICMP（ping）与 FTP 明文登录报文。
- **拓扑与设备**：R1、R2 直连；R1 g0/0 = 1.1.1.1/24，R2 g0/0 = 1.1.1.2/24；HCL 右键链路开启抓包 + Wireshark。
- **关键配置**：
  ```
  [R1]interface g0/0
  [R1-GigabitEthernet0/0]ip address 1.1.1.1 24
  [R2-GigabitEthernet0/0]ip address 1.1.1.2 24
  [R2]ftp server enable
  [R2]local-user wangdaye class manage
  [R2-luser-manage-wangdaye]password simple 123456
  [R2-luser-manage-wangdaye]authorization-attribute user-role level-15
  [R2-luser-manage-wangdaye]service-type ftp
  ```
- **验证/预期**：`[R1]ping 1.1.1.2` 收到 5 个 reply；Wireshark 中紫色高亮为 ICMP，展开 IPv4 看 IP 头部；`<R1>ftp 1.1.1.2` 输入 wangdaye/123456 后，抓包可见明文用户名密码。
- **易错点**：FTP 登录只能在用户视图 `<R1>` 下执行，系统视图下无 `ftp` 命令；服务端用户需 `class manage` + `service-type ftp` + `user-role level-15`。

## 015 Telnet配置

- **目的**：开启 Telnet 服务，用本地 AAA 用户认证远程登录设备。
- **拓扑与设备**：真机（VirtualBox Host-Only 网卡 1.1.1.x）— R1 g0/0 = 1.1.1.1；SecureCRT 作 Telnet 客户端。
- **关键配置**：
  ```
  [R1]telnet server enable
  [R1]local-user wangdaye class manage
  [R1-luser-manage-wangdaye]password simple 123456
  [R1-luser-manage-wangdaye]service-type telnet
  [R1-luser-manage-wangdaye]authorization-attribute user-role level-15
  [R1]user-interface vty 0 4
  [R1-line-vty0-4]authentication-mode scheme
  [R1-line-vty0-4]user-role level-15
  ```
- **验证/预期**：CRT 新建连接：协议 Telnet、主机 1.1.1.1、端口默认 23；出现 login/password，输入 wangdaye/123456 登录成功。
- **易错点**：`authentication-mode scheme` 才走 AAA（用户名+密码）；若配 `password` 则只验证密码。用户必须 `service-type telnet` 且 `user-role level-15`，否则能连上但无权限。

## 016 H3C配置管理

- **目的**：掌握保存、FTP 备份、清空、还原配置及指定启动配置文件。
- **拓扑与设备**：真机 Host-Only — R1；真机作 FTP 客户端存取 `startup.cfg`。
- **关键配置**：
  ```
  [R1]save                         // 确认 y，文件名默认 flash:/startup.cfg
  [R1]ftp server enable
  [R1]local-user wangdaye class manage
  [R1-luser-manage-wangdaye]password simple 123456
  [R1-luser-manage-wangdaye]authorization-attribute user-role level-15
  [R1-luser-manage-wangdaye]service-type ftp
  <R1>reset saved-configuration
  <R1>reboot
  <H3C>startup saved-configuration startup.cfg
  <R1>display current-configuration
  ```
- **验证/预期**：清空重启后 `display current-configuration` 只剩默认空配（sysname H3C）；还原并指定启动文件再重启后，sysname 恢复为 R1。
- **易错点**：`reset saved-configuration` / `reboot` 是用户视图命令；**reboot 时第一次确认问"是否保存当前配置"要输 n，第二次确认"是否重启"才输 y**（顺序反了会清空失败）。

## 017 Vlan和Trunk

- **目的**：验证同 VLAN 互通、不同 VLAN 二层隔离。
- **拓扑与设备**：SW1、SW2；PC3/PC5 属 Vlan10，PC4/PC6 属 Vlan20；两交换机 g1/0/3 互联。
- **关键配置**：
  ```
  [SW1]vlan 10
  [SW1-vlan10]port g1/0/1
  [SW1-vlan10]vlan 20
  [SW1-vlan20]port g1/0/2
  [SW1]interface g1/0/3
  [SW1-GigabitEthernet1/0/3]port link-type trunk
  [SW1-GigabitEthernet1/0/3]port trunk permit vlan 10 20
  ```
  SW2 配置与 SW1 完全一致（同样 g1/0/1→Vlan10、g1/0/2→Vlan20、g1/0/3→trunk）。
- **验证/预期**：PC3 ping PC5 通；PC3 ping PC4、PC6 均为 `Request time out`。
- **易错点**：Trunk 两端都要 `port trunk permit vlan 10 20`；原文 PC3 ping PC5 的回显写成了 `Ping 127.0.0.1`（原文笔误），判断以同 VLAN 互通为准。

## 018 STP

- **目的**：观察 MSTP 状态，通过优先级/cost 控制根桥与阻塞端口，配置边缘端口。
- **拓扑与设备**：SW1~SW4 环形组网；默认 SW1（MAC 最小）为根，SW4 g1/0/2 阻塞。
- **关键配置**：
  ```
  [SW1]display stp                 // 查看 Bridge ID / Root ID
  [SW4]display stp brief           // ROOT FORWARDING / ALTE DISCARDING
  [SW4]stp priority 4096           // 优先级小于默认 32768，成为新根桥
  [SW2]interface g1/0/2
  [SW2-GigabitEthernet1/0/2]stp cost 1000   // 千兆口默认 cost 20，改大使此口阻塞
  [SW4]interface g1/0/3
  [SW4-GigabitEthernet1/0/3]stp edged-port
  ```
- **验证/预期**：SW4 的 `Bridge ID` 变为 `4096.xxxx`，Root ID 指向 SW4；阻塞端口由 SW4 g1/0/2 转移到 SW2 g1/0/2（`ALTE DISCARDING`）。
- **易错点**：优先级**越小越优先**，cost**越大越易被阻塞**；边缘端口只能接终端，接交换机会产生临时环路。原文需求说"把 SW1 连接 PC 的端口设为边缘端口"，但实际命令配在 SW4 的 g1/0/3、g1/0/4（按原文照录）。

## 019 交换机端口安全

- **目的**：在接 PC 端口开启 802.1X 认证，并用端口隔离组实现三台 PC 互不可访。
- **拓扑与设备**：SW1 的 g1/0/1、g1/0/2、g1/0/3 各接一台 PC。
- **关键配置**：
  ```
  [SW1]dot1x                       // 全局开启
  [SW1]interface g1/0/1
  [SW1-GigabitEthernet1/0/1]dot1x  // 接口下开启（g1/0/2、g1/0/3 同理）
  [SW1]local-user wangdaye class network
  [SW1-luser-network-wangdaye]password simple 123456
  [SW1-luser-network-wangdaye]service-type lan-access
  [SW1]port-isolate group 1
  [SW1-GigabitEthernet1/0/1]port-isolate enable group 1   // 三个接口都加入
  ```
- **验证/预期**：原文注明 802.1X 和端口隔离均无法在模拟器环境验证，故不做效果测试。
- **易错点**：802.1X 用户必须 `class network` + `service-type lan-access`，且**无需配置 user-role**；端口隔离只在同 VLAN 内生效，同组接口不能互通，要把所有相关接口加入**同一个**隔离组。

## 020 链路聚合

- **目的**：手工聚合两条直连链路，实现冗余与带宽叠加，断一条链路业务不中断。
- **拓扑与设备**：SW1、SW2 经 g1/0/1 与 g1/0/2 双链路直连；PC3、PC4。
- **关键配置**：
  ```
  [SW1]interface Bridge-Aggregation 1
  [SW1]interface g1/0/1
  [SW1-GigabitEthernet1/0/1]port link-aggregation group 1
  [SW1]interface g1/0/2
  [SW1-GigabitEthernet1/0/2]port link-aggregation group 1
  [SW1]display link-aggregation verbose
  [SW1]interface Bridge-Aggregation 1
  [SW1-Bridge-Aggregation1]port link-type trunk
  [SW1-Bridge-Aggregation1]port trunk permit vlan all
  [SW1-GigabitEthernet1/0/1]shutdown     // 断链测试
  ```
- **验证/预期**：聚合成员状态为 `S`；shutdown 一条物理链路后 PC3 仍能 ping 通 PC4（流量自动切换到另一条）。
- **易错点**：配置聚合前**物理口保持默认、不做任何 VLAN 配置**；加入聚合口后 VLAN/Trunk 配置在 `Bridge-Aggregation 1` 下做，物理口自动继承，不要逐个物理口配 trunk。

## 021 IP子网划分计算

- **目的**：在 192.168.1.0/24 内用 VLSM 划出 1 个容纳 100 台、1 个容纳 50 台、2 个容纳 25 台主机的子网。
- **拓扑与设备**：纯计算题，无设备与命令。
- **关键配置**（无命令；以下为按 VLSM 推算的答案，原文仅给出题目）：

  | 子网 | 掩码 | 可用主机数 | 广播地址 |
  |---|---|---|---|
  | 192.168.1.0/25 | 255.255.255.128 | 126 | 192.168.1.127 |
  | 192.168.1.128/26 | 255.255.255.192 | 62 | 192.168.1.191 |
  | 192.168.1.192/27 | 255.255.255.224 | 30 | 192.168.1.223 |
  | 192.168.1.224/27 | 255.255.255.224 | 30 | 192.168.1.255 |

- **验证/预期**：四段地址不重叠且覆盖整个 /24；按主机需求从小到大分配（/25→/26→/27×2）。
- **易错点**：网络号与广播地址不可分配给主机；/25 可用 126 个地址满足 100 台，/26 可用 62 个满足 50 台，/27 可用 30 个满足 25 台。

## 022 DHCP

- **目的**：R1 作为 DHCP 服务器为同网段 PC 自动分配地址，并排除专用地址段。
- **拓扑与设备**：R1 g0/0 与 PC3、PC4 同处 192.168.1.0/24 网段。
- **关键配置**：
  ```
  [R1]dhcp enable
  [R1]dhcp server ip-pool 1
  [R1-dhcp-pool-1]network 192.168.1.0 mask 255.255.255.0
  [R1-dhcp-pool-1]gateway-list 192.168.1.254
  [R1-dhcp-pool-1]dns-list 202.103.24.68 202.103.0.117
  [R1]dhcp server forbidden-ip 192.168.1.10 192.168.1.20
  ```
- **验证/预期**：PC3、PC4 设为自动获取后，得到 192.168.1.0/24 内地址（不含 .10~.20），网关 .254，DNS 为上述两个。
- **易错点**：`dhcp server forbidden-ip` 必须在**系统视图**下配置（退出地址池视图）。原文未在接口下演示 `dhcp select`（模拟器简化）；工程补充：全局地址池方案实机需在接客户端接口下 `dhcp select server`，接口地址池方案为 `dhcp select interface`。

## 023 DHCP中继

- **目的**：通过 DHCP 中继实现跨网段地址分配（R1 为服务器，为 192.168.2.0/24 的 PC3 分配地址）。
- **拓扑与设备**：R1（192.168.1.1）— R2（g0/1 = 192.168.2.254）— PC3；R2 互联地址 192.168.1.2。
- **关键配置**：
  ```
  [R1]dhcp enable
  [R1]dhcp server ip-pool 1
  [R1-dhcp-pool-1]network 192.168.2.0 mask 255.255.255.0
  [R1-dhcp-pool-1]gateway-list 192.168.2.254
  [R1-dhcp-pool-1]dns-list 202.103.24.68 202.103.0.117
  [R2]dhcp enable
  [R2]interface g0/1
  [R2-GigabitEthernet0/1]dhcp select relay
  [R2-GigabitEthernet0/1]dhcp relay server-address 192.168.1.1
  [R1]ip route-static 0.0.0.0 0 192.168.1.2
  ```
- **验证/预期**：PC3 自动获取 192.168.2.0/24 地址；`<H3C>ping 192.168.1.1` 通（ttl=254）。
- **易错点**：`gateway-list` 必须是客户端的**真实网关 R2 g0/1（192.168.2.254）**，不是 DHCP 服务器 R1；DHCP 广播报文不能穿越路由器，须在客户端网关接口配 `dhcp select relay`；服务器 R1 还要有到 192.168.2.0/24 的回程路由。

## 024 IPv6

- **目的**：验证链路本地地址自动生成，并通过 RA 实现全球单播地址自动配置（SLAAC）。
- **拓扑与设备**：R1 g0/0 直连 PC3（用路由器模拟 PC）。
- **关键配置**：
  ```
  [R1]interface g0/0
  [R1-GigabitEthernet0/0]ipv6 address auto
  [R1]display ipv6 interface g0/0
  [PC3]ping ipv6 -i g0/0 FE80::7C9F:E8FF:FE51:105
  [R1-GigabitEthernet0/0]ipv6 address 2001::1 64
  [R1-GigabitEthernet0/0]undo ipv6 nd ra halt
  [PC3]display ipv6 interface g0/0
  [PC3]ping ipv6 2001::1
  ```
- **验证/预期**：接口生成 FE80:: 链路本地地址；PC3 自动获得 `2001::.../64 [AUTOCFG]`，且链路本地地址保留；全球单播 ping 通。
- **易错点**：路由器需手动 `ipv6 address auto`（真 PC 默认开启）；**ping 链路本地地址必须指定出接口** `ping ipv6 -i g0/0 FE80::...`；SLAAC 不依赖 DHCP，靠 RA，须 `undo ipv6 nd ra halt` 解除 RA 抑制。

## 025 单臂路由

- **目的**：用路由器子接口实现 Vlan10 与 Vlan20 的三层互通（网关在路由器）。
- **拓扑与设备**：SW2 g1/0/1→Vlan10（PC3）、g1/0/2→Vlan20（PC4）、g1/0/3→Trunk；R1 g0/0 接 SW2。
- **关键配置**：
  ```
  [SW2]vlan 10
  [SW2-vlan10]port g1/0/1
  [SW2-vlan10]vlan 20
  [SW2-vlan20]port g1/0/2
  [SW2-GigabitEthernet1/0/3]port link-type trunk
  [SW2-GigabitEthernet1/0/3]port trunk permit vlan 10 20
  [R1]interface g0/0.1
  [R1-GigabitEthernet0/0.1]vlan-type dot1q vid 10
  [R1-GigabitEthernet0/0.1]ip address 192.168.1.254 24
  [R1]interface g0/0.2
  [R1-GigabitEthernet0/0.2]vlan-type dot1q vid 20
  [R1-GigabitEthernet0/0.2]ip address 192.168.2.254 24
  ```
- **验证/预期**：`[R1]display ip routing-table` 出现指向 GE0/0.1、GE0/0.2 的两条直连路由；PC3 ping PC4（192.168.2.1）通。
- **易错点**：子接口必须 `vlan-type dot1q vid <vlan>` 才能识别 Trunk 的 802.1Q 帧，对端交换机口必须配 Trunk。**术语铁律：网关放在路由器上用"单臂子接口"，不要与三层交换机的 Vlan-interface（见 026）混称。**

## 026 三层交换

- **目的**：用三层交换机的 SVI（Vlan-interface）实现 Vlan10/Vlan20 三层互通（网关在三层交换机）。
- **拓扑与设备**：SW1 g1/0/1→Vlan10（PC2）、g1/0/2→Vlan20（PC3）。
- **关键配置**：
  ```
  [SW1]vlan 10
  [SW1-vlan10]port g1/0/1
  [SW1-vlan10]vlan 20
  [SW1-vlan20]port g1/0/2
  [SW1]interface Vlan-interface 10
  [SW1-Vlan-interface10]ip address 192.168.1.254 24
  [SW1]interface Vlan-interface 20
  [SW1-Vlan-interface20]ip address 192.168.2.254 24
  ```
- **验证/预期**：`[SW1]display ip routing-table` 出现出接口为 Vlan10 / Vlan20 的直连路由；PC ping 通。
- **易错点**：**SVI = interface vlan（锐捷/思科）= Vlanif（华为）= Vlan-interface（H3C）**。原文需求写"Vlanif 三层接口"，但实际 H3C 命令是 `interface Vlan-interface`（同一概念不同厂商叫法）。此方案与 025 单臂路由是**两种不同方案**，按网关位置选择，不可混称。

## 027 静态路由

- **目的**：按指定路径逐跳配置静态路由实现业务网段互通，含等价负载分担与默认路由。
- **拓扑与设备**：R1~R5；业务网段 192.168.1.0/24、192.168.2.0/24、192.168.3.0/24；互联段 10.1~10.6.x.x。
- **关键配置**：
  ```
  [R1]ip route-static 192.168.2.0 24 10.2.2.2
  [R2]ip route-static 192.168.2.0 24 10.3.3.3
  [R3]ip route-static 192.168.1.0 24 10.4.4.4
  [R4]ip route-static 192.168.1.0 24 10.1.1.1
  [R1]ip route-static 192.168.3.0 24 10.1.1.4
  [R4]ip route-static 192.168.3.0 24 10.5.5.5
  [R4]ip route-static 192.168.3.0 24 10.6.6.5
  [R3]ip route-static 192.168.3.0 24 10.4.4.4
  [R5]ip route-static 0.0.0.0 0 10.5.5.4
  [R5]ip route-static 0.0.0.0 0 10.6.6.4
  [R4]ip route-static 192.168.2.0 24 10.4.4.3
  ```
- **验证/预期**：按规划路径业务网段互通；R4、R5 经等价路由实现负载分担。
- **易错点**：明确"只要求业务网段互通"时，**不必配到达互联网段的路由**，直连网段也无需配；R5 不允许出现明细路由 → 用**两条默认路由**实现且满足来回路径一致；同一目的多条同优先级下一跳即等价负载分担。

## 028 RIP

- **目的**：RIP v2 实现全网互通，并做手动聚合、静默接口、接口认证。
- **拓扑与设备**：R1、R2、R3；业务网段 172.16.0.0/23、172.16.2.0/23；互联 192.168.1.0/24、192.168.2.0/24。
- **关键配置**：
  ```
  [R1]rip 1
  [R1-rip-1]version 2
  [R1-rip-1]undo summary
  [R1-rip-1]network 172.16.0.0
  [R1-rip-1]network 192.168.1.0
  [R1-GigabitEthernet0/0]rip summary-address 172.16.0.0 23
  [R3-GigabitEthernet0/0]rip summary-address 172.16.2.0 23
  [R1-rip-1]silent-interface g0/1
  [R1-rip-1]silent-interface g0/2
  [R1-GigabitEthernet0/0]rip authentication-mode simple plain runtime
  [R2-GigabitEthernet0/0]rip authentication-mode simple plain runtime
  ```
  R2、R3 同样配 `rip 1` + `version 2` + `undo summary` + 宣告直连网段；R3 静默 g0/1、g0/2。
- **验证/预期**：`[R2]display ip routing-table` 学到 `172.16.0.0/23`、`172.16.2.0/23` 聚合路由（Proto 为 RIP）。
- **易错点**：RIP 只能**主类宣告**（B 类 172.16.0.0 只宣告一次）；必须 `version 2` + `undo summary` 才支持 VLSM、避免环路；自动聚合会环路，故用**手动聚合**；旧明细路由有延迟才会从路由表删除；认证密钥两端必须一致；静默接口只收不发协议报文，避免业务网段收到 RIP 报文。

## 029 OSPF

- **目的**：多区域 OSPF 实现全网互通，用环回口作 Router-id，ABR 环回宣告进骨干区域。
- **拓扑与设备**：R1~R5；Area 0/1/2；互联 100.1/100.2/100.3/100.4.0/24；环回 1.1.1.1~5.5.5.5。
- **关键配置**：
  ```
  [R1]ospf 1 router-id 1.1.1.1
  [R1-ospf-1]area 0
  [R1-ospf-1-area-0.0.0.0]network 1.1.1.1 0.0.0.0
  [R1-ospf-1-area-0.0.0.0]network 100.1.1.0 0.0.0.255
  [R1-ospf-1-area-0.0.0.0]area 1
  [R1-ospf-1-area-0.0.0.1]network 100.3.3.0 0.0.0.255
  ```
  R2/R3 在 area 0 宣告各自环回与互联（R3 另在 area 2 宣告 100.4.4.0）；R4 在 area 1 宣告 4.4.4.4 与 100.3.3.0；R5 在 area 2 宣告 5.5.5.5 与 100.4.4.0。
- **验证/预期**：`[R1]display ospf peer` 邻居状态 `Full`（Full/BDR、Full/DR）；`display ip routing-table` 出现 O_INTRA / O_INTER 全网路由。
- **易错点**：`network` 后面是**反掩码**（0.0.0.255 而非 255.255.255.0），环回口用 `network x.x.x.x 0.0.0.0`；ABR（R1/R3）的环回口要宣告进 area 0；Router-id 建议手动指定环回口地址保证稳定；邻居 FULL 且路由表完整才算互通。

## 030 ACL

- **目的**：用基本 ACL 限制网段互访，用高级 ACL 按服务（端口）精细控制访问。
- **拓扑与设备**：R1、R2、R3；SERVER1 = 192.168.3.1（Telnet/FTP）；PC1 = 192.168.1.1、PC2 = 192.168.1.2、PC3 = 192.168.2.3；RIP 保证全网路由互通。
- **关键配置**：
  ```
  [R2]acl basic 2000
  [R2-acl-ipv4-basic-2000]rule deny source 192.168.1.0 0.0.0.255
  [R2-GigabitEthernet0/2]packet-filter 2000 outbound
  [R1]acl advanced 3000
  [R1-acl-ipv4-adv-3000]rule deny tcp source 192.168.1.1 0 destination 192.168.3.1 0 destination-port range 20 21
  [R1-acl-ipv4-adv-3000]rule deny tcp source 192.168.1.2 0 destination 192.168.3.1 0 destination-port eq 23
  [R1-GigabitEthernet0/1]packet-filter 3000 inbound
  [R2]acl advanced 3000
  [R2-acl-ipv4-adv-3000]rule deny ip source 192.168.2.0 0.0.0.255 destination 192.168.3.1 0
  [R2-GigabitEthernet0/2]packet-filter 3000 inbound
  ```
- **验证/预期**：PC1、PC2 ping 不通 PC3；PC1 能 Telnet SERVER1 但不能 FTP；PC2 能 FTP 但不能 Telnet；PC3 ping 不通 SERVER1。
- **易错点**：基本 ACL 只看源 IP，放在靠近**目的**的出方向（R2 g0/2 outbound），否则误伤其他网段；高级 ACL 放靠近源的入方向；**H3C 包过滤默认动作为 permit，只需写 deny 规则**；禁止所有服务用 `rule deny ip`；FTP 端口 range 20 21，Telnet 端口 eq 23。

## 031 NAT

- **目的**：掌握 NAPT、EASY IP、NAT SERVER 三种 NAT 部署。
- **拓扑与设备**：私网 A（Vlan10/20，经 R1 单臂路由，公网口 g0/1 = 100.1.1.1）含 FTPA 192.168.1.10；私网 B 经 R3（g0/0 = 100.2.2.3）；PCB 测试。
- **关键配置**：
  ```
  [R1]acl basic 2000
  [R1-acl-ipv4-basic-2000]rule permit source 192.168.1.0 0.0.0.255
  [R1-acl-ipv4-basic-2000]rule permit source 192.168.2.0 0.0.0.255
  [R1]nat address-group 1
  [R1-address-group-1]address 100.1.1.1 100.1.1.1
  [R1-GigabitEthernet0/1]nat outbound 2000 address-group 1
  [R3]acl basic 2000
  [R3-acl-ipv4-basic-2000]rule permit source 192.168.1.0 0.0.0.255
  [R3-GigabitEthernet0/0]nat outbound 2000
  [R1-GigabitEthernet0/1]nat server protocol tcp global current-interface 20 21 inside 192.168.1.10 20 21
  ```
- **验证/预期**：PCA ping 100.2.2.3 通；PCB ping 100.1.1.1 通；`<PCB>ftp 100.1.1.1` 能登录到 FTPA。
- **易错点**：NAPT 要建地址池（只有一个公网地址时起止地址写成相同）；**EASY IP 无需地址池**，`nat outbound 2000` 自动使用出接口 IP；NAT SERVER 用 `global current-interface ... inside ...` 映射 20/21 端口；所有 NAT 都在**公网出接口**下调用，且要有指向公网的默认路由。

## 032 PPP

- **目的**：配置 PPP MP 链路捆绑，并实现单向、双向 CHAP 认证。
- **拓扑与设备**：R1—R2（Serial3/0 接 R1）；R2—R3 两条串口 S1/0、S2/0 捆绑为 MP-group 1。
- **关键配置**：
  ```
  [R2]interface MP-group 1
  [R2]interface s1/0
  [R2-Serial1/0]ppp mp MP-group 1
  [R2]interface s2/0
  [R2-Serial2/0]ppp mp MP-group 1
  [R2-MP-group1]ip address 192.168.2.2 24
  [R2]local-user user1 class network
  [R2-luser-network-user1]password simple 123
  [R2-luser-network-user1]service-type ppp
  [R2-Serial3/0]ppp authentication-mode chap
  [R1-Serial1/0]ppp chap user user1
  [R1-Serial1/0]ppp chap password simple 123
  ```
  双向认证：R2/R3 均创建 `user2`（class network / password simple 123 / service-type ppp），并在各自 S1/0、S2/0 配 `ppp authentication-mode chap` + `ppp chap user user2`。
- **验证/预期**：原文以 shutdown/undo shutdown 链路后检查验证是否通过（步骤略）。
- **易错点**：配了 PPP MP 后，**IP 地址必须配在 MP-group 逻辑口**，不能配在物理串口；但**认证仍须配在物理串口上**（即使已捆绑 MP）；单向认证时主验证方建本地用户、被验证方配 `ppp chap user/password`；双向认证两端都要建用户并互配用户名。

## 033 PPPOE

- **目的**：配置 PPPoE Server/Client 自动拨号、永久在线，配合默认路由和 EASY IP 让内网访问互联网。
- **拓扑与设备**：R2 为 Server（Loopback0 模拟互联网）；R1 为 Client；PC3 在 192.168.1.0/24。
- **关键配置**：
  ```
  [R2]local-user wangdaye class network
  [R2-luser-network-wangdaye]password simple 123456
  [R2-luser-network-wangdaye]service-type ppp
  [R2]domain name h3c
  [R2-isp-h3c]authentication ppp local
  [R2]ip pool 1 200.1.1.1 200.1.1.10
  [R2]interface Virtual-Template 1
  [R2-Virtual-Template1]ppp authentication-mode chap domain h3c
  [R2-Virtual-Template1]remote address pool 1
  [R2-Virtual-Template1]ip address 200.1.1.254 24
  [R2-GigabitEthernet0/0]pppoe-server bind virtual-template 1
  [R1]dialer-group 1 rule ip permit
  [R1]interface Dialer 1
  [R1-Dialer1]ip address ppp-negotiate
  [R1-Dialer1]dialer bundle enable
  [R1-Dialer1]dialer-group 1
  [R1-Dialer1]ppp chap user wangdaye
  [R1-Dialer1]ppp chap password simple 123456
  [R1-Dialer1]dialer timer idle 0
  [R1-GigabitEthernet0/1]pppoe-client dial-bundle-number 1
  [R1]ip route-static 0.0.0.0 0 dialer 1
  [R1-Dialer1]nat outbound 2000
  ```
- **验证/预期**：`[R1]display ip interface brief` 显示 Dia1 up/up、获得 200.1.1.1；`<PC3>ping 202.1.1.1` 通。
- **易错点**：`dialer timer idle 0` 表示永久在线（不按时长断开）；**默认路由出接口和 EASY IP 都要下发在 Dialer1 逻辑口**，不能配在物理口；Server 端用 `ip pool` + `remote address pool` 给客户端分配地址，客户端用 `ip address ppp-negotiate` 自动获取。

## 本组共性要点

- **技能进阶路线**：设备基础（抓包 / Telnet / FTP / 配置管理）→ 二层（VLAN+Trunk / STP / 链路聚合 / 端口隔离）→ 网关方案（单臂路由 / 三层交换）→ 三层路由（静态 / RIP / OSPF）→ 服务与安全（IPv6 / DHCP / ACL / NAT / PPP / PPPoE）。
- **术语铁律**：SVI = `interface vlan`（锐捷/思科）= `Vlanif`（华为）= **`Vlan-interface`（H3C）**，是三层交换机上的逻辑三层接口；网关放三层交换机用 `interface Vlan-interface`（026），网关放路由器用**单臂子接口** `interface g0/0.1` + `vlan-type dot1q vid`（025）——两者是**不同方案，不能混称**。
- **VLAN 间路由两方案对照**：单臂路由靠子接口 dot1q 绑定 + 对端 Trunk；三层交换靠 Vlan-interface + 物理口 access 加入 VLAN；两者都会产生到业务网段的**直连路由**，可用 `display ip routing-table` 验证。
- **DHCP 三种模式**：同网段全局地址池 = `dhcp enable` + `dhcp server ip-pool` + `network/gateway-list/dns-list` + `dhcp server forbidden-ip`（022，原文未演示接口下 select，实机全局池方案需 `dhcp select server`，接口池方案为 `dhcp select interface`）；跨网段 = 客户端网关接口 `dhcp select relay` + `dhcp relay server-address`，且 `gateway-list` 必须写客户端的真实网关（023）；IPv6 不用 DHCP，靠 RA + SLAAC（024）。
- **路由验证三板斧**：`display ip routing-table`（有无目标网段路由）、`display ospf peer`（邻居是否 Full）、`ping`（业务是否通）。只要求业务网段互通时不必配互联网段路由，直连网段无需手动配。
- **高危易错点清单**：`reset saved-configuration` 后 `reboot` 的确认顺序是**先 n 后 y**（016）；聚合前物理口保持默认，配置在聚合口（020）；STP 优先级越小越优先、cost 越大越易阻塞，边缘端口只接终端（018）；RIP 必须 `version 2` + `undo summary` + 手动聚合（028）；OSPF `network` 用反掩码、ABR 环回宣告进 area 0（029）；H3C ACL 包过滤默认 permit，只写 deny，基本 ACL 靠近目的出向、高级 ACL 靠近源入向（030）；NAT 在公网出接口调用，EASY IP 无地址池（031）；PPP MP 的 IP 在逻辑口、认证在物理口（032）；PPPoE 默认路由与 NAT 都下发在 Dialer 口（033）。
