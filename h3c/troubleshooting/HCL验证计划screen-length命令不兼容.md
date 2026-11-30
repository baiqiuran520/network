# HCL 验证计划 screen-length 命令不兼容 排错记录

## 1. 现象

- 发生场景：两台 MSR36-20 直连 OSPF 实验，配置下发并 `save force` 后执行 `strict_check` 验证计划。
- 具体表现：验证计划 `_all` 项的辅助命令在两种视图下均被拒绝，原样回显：

```text
<R1> screen-length 0 temporary
                     ^
 % Unrecognized command found at '^' position.
```

  - 用户视图 `screen-length 0`：同样 `% Unrecognized command found`
  - 系统视图 `screen-length 0`：`% Wrong parameter found at '^' position.`（`^` 指向 `0`）
  - 用户视图 `screen-length disable`：`% Wrong parameter found at '^' position.`
- 预期 vs 实际：预期临时关闭分页以保证 `display current-configuration` 回显完整；实际命令被拒绝，但 `connect.py` 会自动处理 `---- More ----` 翻页，回显仍完整。

## 2. 环境与拓扑

- 设备型号 / Comware 版本：HCL 5.10.3 内 MSR36-20 ×2，`version 7.1.064, Release 0427P22`
- 相关接口与 IP：R1 GE0/0 `192.168.1.1/24`、Loop0 `1.1.1.1/32`；R2 GE0/0 `192.168.1.2/24`、Loop0 `2.2.2.2/32`
- 相关配置片段：`HCL\Projects\ospf_2rt\lab_config.json` 的 `verify_plan.strict_check._all`

## 3. 怎么发现的（排查过程）

1. 端口扫描：30001/30002 监听，Xshell 双标签常驻，会话双向同步可见。
2. 设备身份：`display current-configuration | include sysname` 两台均返回 `sysname H3C`（出厂空配），确认尚未配置。
3. 下发：`deploy.py --config <工程>\lab_config.json --yes` → R1/R2 各 14 条、`errors=0`、`save force` 完成。
4. 验证执行 `_all` 的 `screen-length 0 temporary` 时首次出现 `% Unrecognized command`；逐条尝试 `0`、`disable`、系统视图变体均报参数错，锁定为该镜像不支持此命令，而非 OSPF 配置故障。
5. 后续 `display ip interface brief` / `display ospf peer` / `display ip routing-table` / `display current-configuration` 全部正常，`---- More ----` 被 `connect.py` 自动翻页，证据完整。

## 4. 为什么会错（根因）

- 根本原因：`screen-length` 在该 HCL 精简镜像（Release 0427P22）中未实现或语法与通用 Comware V7 文档不同；验证计划照搬通用写法，未在目标镜像实测即写入 `_all`。属于版本/镜像差异，不是设备配置错误。
- 属于哪一类：☑ 版本/镜像差异　☑ 设备能力限制
- 关联知识点：Comware 用户视图/系统视图命令差异；HCL 镜像命令集与真机不完全一致。

## 5. 如何解决的（修复）

- 修复内容：`ospf_2rt\lab_config.json` 中 `verify_plan.strict_check._all` 由含 `screen-length 0 temporary` 改为 `[]`，并在 `verify_plan.verify_note` 写明镜像不支持及自动翻页保障。
- 为什么这样改：该命令只是回显完整性的辅助项，不影响 OSPF 配置与验证结论；删除后核心检查项（接口地址、邻居 Full、路由、`current-configuration` 形态）全部保留，回显完整性由 `connect.py` 的 `More` 自动翻页保证。
- 修复后验证：JSON 解析通过（`_all: []`）；R1/R2 邻居 `Full`、路由互通、双向 Loopback ping 各 5/5、0.0% 丢包。
- 结果：☑ PASS

## 6. 预防 / 回写

- 需要回写到 Skill：在 `references/05` 或知识库缺陷清单补一条「HCL 镜像不支持 `screen-length`，验证计划不要放该命令；`connect.py` 自动翻页」。
- 回写位置：验证计划模板 / `deploy.py` 相关说明，移除该辅助命令。

## 7. 关联需求

- 对应需求：两台 MSR36-20 直连配 OSPF 并完成验证；Xshell 旁听工作流程。
- 是否曾挂起询问用户：否（设备开机由用户手工完成，参数沿用已固化默认）。
