# tracert 全 `*` 根因与修复（原"模拟器限制"判断已更正）

> **更正说明（2026-11-30）**：本文初版把 tracert 全 `*` 判为"模拟器能力限制、不判 FAIL"，是**错误结论**。用户指出 H3C 每台设备需单独开启允许追踪命令；实测证明开启 `ip ttl-expires enable` + `ip unreachables enable` 后 tracert 立即恢复完整一跳。根因是 Comware 默认不发送 ICMP TTL 超时 / 目的不可达报文，属**默认配置基线缺失**，不是设备或模拟器能力限制。以下按正确结论重写。

## 1. 现象

- 发生场景：两台 MSR36-20 直连 OSPF 建成后的通信测试阶段。
- 具体表现（开启前）：
  - R1 `tracert -a 1.1.1.1 2.2.2.2` → `1  * *`
  - R2 `tracert -a 2.2.2.2 1.1.1.1` → `1  * *`
  - 同期 `ping -a 1.1.1.1 2.2.2.2` 5/5 收到、0.0% 丢包
- 预期 vs 实际：预期显示 1 跳到达对端；实际每跳均为 `*`。
- `display current-configuration | include ttl-expires` 与 `| include unreachables` 均**无回显**，确认两条命令未配置。

## 2. 环境与拓扑

- 设备：HCL 5.10.3 内 MSR36-20 ×2，Comware `version 7.1.064, Release 0427P22`
- 相关接口与 IP：R1 GE0/0 `192.168.1.1/24`、Loop0 `1.1.1.1/32`；R2 GE0/0 `192.168.1.2/24`、Loop0 `2.2.2.2/32`
- `2.2.2.2/32` / `1.1.1.1/32` 经 OSPF 学习（O_INTRA）

## 3. 怎么发现的（排查过程）

1. `display ospf peer` Full、`display ip routing-table` 有对端 Loopback 的 O_INTRA 路由，控制面正常。
2. `ping -a 1.1.1.1 2.2.2.2` 5/5 通，数据面可达，排除路由/邻居故障。
3. `tracert -a 2.2.2.2 1.1.1.1` 长等待仍只有 `1  * *`。
4. `display current-configuration | include ttl-expires` / `| include unreachables` 回显为空 → 定位到 ICMP 报文开关缺失，而非链路问题。
5. 用户提示"H3C 模拟器追踪时每个设备好像都需要单独开启对应的命令" → 查证 Comware 的 `ip ttl-expires enable` / `ip unreachables enable`。
6. 两台各下发两条并保存后，tracert 立即恢复完整一跳（前后对照见第 5 节）。
7. 附带坑：tracert 未结束就发下一条命令会串台（回显出现 `* *` 与 `2`）；先发 `Ctrl+C` 中断后单独采集，ping 恢复正常。

## 4. 为什么会错（根因）

- 根本原因：Comware 默认**不发送** ICMP TTL 超时报文与 ICMP 目的不可达报文。traceroute 靠 TTL 递减触发中间设备回 ICMP Time Exceeded、靠终点回 ICMP Port/Protocol Unreachable；这两类报文被抑制后每跳都超时显示 `*`。而 ping 用的是 ICMP Echo Reply，不受影响，于是出现"ping 通但 tracert 全 `*`"。
- **每台设备各自的开关**：路径上每台三层设备都要单独开启，只配一台仍会有 `*`。用户记忆正确。
- 属于哪一类：☑ 配置基线缺失（默认配置未包含必要命令）　□ 设备能力限制（已排除）
- 关联知识点：traceroute 依赖 TTL + ICMP Time Exceeded；ICMP 报文类型与设备发送开关。

## 5. 如何解决的（修复）

- 修复命令（每台设备，系统视图）：

```text
system-view
ip ttl-expires enable
ip unreachables enable
save force
```

- 为什么这样改：分别放开 TTL 超时与目的不可达两类 ICMP 报文的生成，traceroute 的中间跳与终点才有响应；两台都开，保证路径上每个节点都能回包。
- 修复后验证证据：
  - 开启前 R2：`tracert -a 2.2.2.2 1.1.1.1` → `1  * *`
  - 开启后 R2：`1  192.168.1.1 (192.168.1.1)  0.569 ms  0.705 ms  0.320 ms`
  - 开启后 R1：`1  192.168.1.2 (192.168.1.2)  1.619 ms  0.908 ms  1.211 ms`
  - 两台 `save force` 回显 `Configuration is saved to device successfully.`
  - 命令下发回显无 `Unrecognized` / `Wrong parameter`，提示符正常回到 `[R1]` / `[R2]`
- 采集纪律：`ping` / `tracert` 用 `ComwareConsole.cmd(cmd, wait=6, max_wait=25)`；发下一条前确认提示符已回到 `<H3C>`，必要时先发 `Ctrl+C`，避免串台。
- 结果：☑ PASS

## 6. 预防 / 回写

- `topo_gen.py` 的 `DEFAULT_CFG` 加入两条 → 新工程 `.cfg` 开机启动配置自带；
- 所有 `lab_config*.json` 的 `configs` 开头加入两条（含工程 `ospf_2rt/lab_config.json`）；
- `SKILL.md` 阶段 5 新增"默认配置基线：允许 tracert（必做）"；`references/04-Telnet与配置下发.md` 新增 6.2 节，并纠正 6.1 节里"模拟器限制"的错误说法；
- 通信测试清单：ping 判定丢包率 + tracert 判定路径，两者都做；tracert 仍全 `*` 时先逐台查这两条命令是否开启，不要直接归咎模拟器。

## 7. 关联需求

- 对应需求：OSPF 双路由器实验通信测试；display 多展开协议/邻居信息；把允许追踪命令加入默认配置工作流。
- 是否曾挂起询问用户：否；用户主动纠正了 AI 的错误结论。
