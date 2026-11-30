# -*- coding: utf-8 -*-
"""按 lab_config.json 执行 Comware display 系列验证，分设备/分阶段留档。

准则 1（自主校验）：每条命令可声明 expect 期望，自动判定 PASS/FAIL，
并在结尾输出汇总表。功能校验之外务必核对形态（如网关是 Vlan-interface
还是子接口），用 expect.contains 逐字匹配 display current-configuration。

用法:
  python verify.py                 # 按 device 类型通用验证
  python verify.py before_acl      # 执行 verify_plan 里名为 before_acl 的阶段
  python verify.py after_acl
  python verify.py --config mylab.json

verify_plan 里的命令支持两种写法:
  "display ospf peer"                              # 纯字符串，只留档不判定
  {"cmd": "display ospf peer",                     # 带期望，自动判定
   "why": "OSPF 邻居须 Full",
   "expect": {"contains": ["Full"], "forbid": ["Down"]}}

expect 字段:
  contains : list[str]  每个字符串都必须出现在回显中
  any_of   : list[str]  至少有一个出现在回显中
  regex    : list[str]  每个正则都必须命中回显
  forbid   : list[str]  任一个出现在回显中即判 FAIL

依赖: 同目录 connect.py
"""
import os
import re
import sys
import json
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "lab_config.json")

GENERIC = {
    "switch": [
        "display interface brief",
        "display vlan",
        "display link-aggregation verbose",
        "display stp",
        "display ip interface brief",
        "display ip routing-table",
    ],
    "router": [
        "display interface brief",
        "display ip interface brief",
        "display ip routing-table",
        "display current-configuration | include ospf|bgp|isis|vrrp",
    ],
    "firewall": [
        "display interface brief",
        "display ip interface brief",
        "display ip routing-table",
        "display security-policy rule all",
        "display session table",
    ],
    "ap": [
        "display interface brief",
        "display wlan ap all",
        "display wlan service-template",
    ],
    "ac": [
        "display wlan ap all",
        "display wlan service-template",
        "display wlan client",
    ],
}


def load_config(path):
    if not os.path.exists(path):
        sys.stderr.write("未找到配置文件: %s\n" % path)
        sys.exit(2)
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def parse_spec(item):
    """Normalize a verify command into (cmd_text, why, expect_dict)."""
    if isinstance(item, str):
        return item, "", {}
    if isinstance(item, dict):
        return item.get("cmd", ""), item.get("why", ""), item.get("expect", {}) or {}
    return str(item), "", {}


def judge(text, expect):
    """Return (status, reason). status in PASS/FAIL/INFO."""
    if not expect:
        return "INFO", "无 expect，仅留档"
    missing = [s for s in expect.get("contains", []) if s not in text]
    if missing:
        return "FAIL", "缺少期望内容: %s" % ", ".join(missing)
    any_of = expect.get("any_of", [])
    if any_of and not any(s in text for s in any_of):
        return "FAIL", "以下任一项均未出现: %s" % ", ".join(any_of)
    for pattern in expect.get("regex", []):
        try:
            if re.search(pattern, text) is None:
                return "FAIL", "正则未命中: %s" % pattern
        except re.error as exc:
            return "FAIL", "正则错误 %s: %s" % (pattern, exc)
    hit = [s for s in expect.get("forbid", []) if s in text]
    if hit:
        return "FAIL", "出现禁止内容: %s" % ", ".join(hit)
    return "PASS", "全部期望满足"


def run_one(host, name, spec, commands):
    import connect as C
    try:
        c = C.ComwareConsole(host, spec["port"]).open()
    except OSError as exc:
        msg = "无法连接 %s:%s（%s）。请确认设备已开机，并用 connect.py scan 重新确认端口映射。" % (
            host, spec["port"], exc)
        print("[%s] CONNECT FAILED: %s" % (name, msg))
        return msg, [(name, "-", "FAIL", msg)]
    dtype = spec.get("type", "switch")
    lines = ["=== VERIFY %s (port %s type %s) ===" % (name, spec["port"], dtype)]
    results = []
    for item in commands:
        cmd, why, expect = parse_spec(item)
        lines.append("\n### %s" % cmd)
        if why:
            lines.append("why: %s" % why)
        text = ""
        try:
            if cmd.startswith("display"):
                c.cmd("screen-length 0 temporary", wait=0.3, max_wait=1.0)
            text = c.cmd(cmd, wait=1.5, max_wait=20)
            lines.append(text)
        except Exception as e:
            text = "ERROR: %s" % e
            lines.append(text)
        status, reason = judge(text, expect)
        if expect:
            lines.append("JUDGE: %s - %s" % (status, reason))
            results.append((name, cmd, status, reason))
    c.close()
    ldir = os.path.join(HERE, "..", "verify_logs")
    os.makedirs(ldir, exist_ok=True)
    open(os.path.join(ldir, name + ".verify.txt"), "w", encoding="utf-8").write("\n".join(lines))
    print("[%s] %d commands -> verify_logs/%s.verify.txt" % (name, len(commands), name))
    return "\n".join(lines), results


def main():
    ap = argparse.ArgumentParser(description="Comware 分阶段验证（含期望值自动判定）")
    ap.add_argument("stage", nargs="?", default="", help="verify_plan 中的阶段名，缺省用通用验证")
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--device", help="仅验证单台设备")
    args = ap.parse_args()

    cfg = load_config(args.config)
    host = cfg.get("host") or os.environ.get("HCL_HOST")
    devices = cfg.get("devices", {})
    plan = cfg.get("verify_plan", {})

    if args.stage and args.stage not in plan:
        print("verify_plan 中无阶段 '%s'，可用: %s" % (args.stage, list(plan.keys())))
        sys.exit(2)

    names = [args.device] if args.device else list(devices.keys())
    all_results = []
    failed = 0
    for name in names:
        if name not in devices:
            print("skip %s: 未在 devices 中定义" % name)
            continue
        spec = devices[name]
        if args.stage:
            stage = plan[args.stage]
            commands = stage.get(name, stage.get("_all", []))
        else:
            commands = GENERIC.get(spec.get("type", "switch"), GENERIC["switch"])
        if not commands:
            print("skip %s: 该阶段无验证命令" % name)
            continue
        out, results = run_one(host, name, spec, commands)
        all_results.extend(results)
        if out.startswith("无法连接"):
            failed += 1

    if all_results:
        print("\n=== 校验汇总（准则 1：display/ping 回显证据）===")
        print("%-12s %-46s %-6s %s" % ("设备", "命令", "结论", "说明"))
        for name, cmd, status, reason in all_results:
            print("%-12s %-46s %-6s %s" % (name, cmd[:46], status, reason))
        fails = [r for r in all_results if r[2] == "FAIL"]
        passes = [r for r in all_results if r[2] == "PASS"]
        print("\nPASS=%d  FAIL=%d  INFO=%d" % (
            len(passes), len(fails), len(all_results) - len(passes) - len(fails)))
        if fails:
            print("存在 FAIL 项，不得报告为“已完成”。请逐项修复后重验。")
            failed += len(fails)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
