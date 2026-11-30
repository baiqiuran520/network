#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""探测 HCL telnet 端口上的设备：banner / sysname / 接口简表 / 接口数量。

用途：用户手工开机后，端口按启动顺序分配且会变化。本脚本扫描端口，
对每个开放端口执行只读 display 命令，输出识别报告，帮助建立
“端口 -> 设备名”映射，并拿到 Comware 真实接口名（GigabitEthernetx/x/x）。

用法：
  python probe_devices.py --host 127.0.0.1 --start 30001 --end 30030
  python probe_devices.py --host 127.0.0.1 --ports 30001,30002,30003
  python probe_devices.py --host 127.0.0.1 --format json
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import connect as C


def probe(host, port):
    try:
        c = C.ComwareConsole(host, port).open()
    except OSError as exc:
        return {"port": port, "error": str(exc)}
    try:
        ver = c.cmd("display version", wait=1.0, max_wait=8)
        c.cmd("screen-length 0 temporary", wait=0.3, max_wait=2)
        sys_out = c.cmd("display current-configuration | include sysname",
                        wait=0.8, max_wait=8)
        brief = c.cmd("display interface brief", wait=1.2, max_wait=12)
    finally:
        c.close()

    # 只取以 sysname 开头的配置行，排除命令回显行
    # （`display ... | include sysname` 会把命令本身也回显，直接 search 会误匹配成 "sysname"）。
    sysname = ""
    for ln in sys_out.splitlines():
        s = ln.strip()
        if "display" in s or "include" in s:
            continue
        sm = re.match(r"^sysname\s+(\S+)", s)
        if sm:
            sysname = sm.group(1)
            break
    vendor = "Comware" if re.search(r"Comware|H3C|HP", ver, re.I) else "?"
    model = ""
    mm = re.search(r"(\w+)\s+(?:Router|Switch|MSR\s*\d+|S\d{4}\w*)", ver)
    if mm:
        model = mm.group(0).strip()

    # 统计接口：GE/xGE 行
    if_lines = [ln for ln in brief.splitlines()
                if re.search(r"(GigabitEthernet|GE|Ten-GigabitEthernet)", ln)]
    ge_names = []
    for ln in if_lines:
        gm = re.match(r"\s*(GigabitEthernet[\d/]+|GE[\d/]+|Ten-GigabitEthernet[\d/]+)", ln)
        if gm:
            ge_names.append(gm.group(1))

    up_ports = [ln.strip() for ln in if_lines if re.search(r"\bup\b", ln, re.I)]

    return {
        "port": port,
        "vendor": vendor,
        "model_hint": model,
        "sysname": sysname,
        "interface_count": len(ge_names),
        "interfaces": ge_names[:40],
        "up_interfaces": up_ports[:20],
        "is_switch_hint": "switch" if len(ge_names) >= 10 else "router/pc",
        "version_head": " | ".join(
            [x.strip() for x in ver.splitlines() if x.strip()][:4]),
    }


def main():
    ap = argparse.ArgumentParser(description="探测 HCL 端口上的设备")
    ap.add_argument("--host", default="127.0.0.1")
    # HCL 5.10 实测设备 telnet 在 30001+；旧版本可能是 2000 段。
    ap.add_argument("--start", type=int, default=30001)
    ap.add_argument("--end", type=int, default=30030)
    ap.add_argument("--ports", help="逗号分隔的指定端口，给定后忽略 start/end")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()

    if args.ports:
        ports = [int(x.strip()) for x in args.ports.split(",") if x.strip()]
    else:
        # 先用 connect.scan 找开放端口，避免逐端口做耗时 display
        hits = C.scan_ports(args.host, args.start, args.end, timeout=0.4)
        ports = [p for p, _ in hits]

    if not ports:
        if args.format == "json":
            print(json.dumps([], ensure_ascii=False, indent=2))
        else:
            print("未发现开放 telnet 端口。请确认设备已开机。")
        return 0

    results = [probe(args.host, p) for p in ports]

    if args.format == "json":
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    print("探测到 %d 个端口：" % len(results))
    for r in results:
        if "error" in r:
            print("  port %-5s ERROR %s" % (r["port"], r["error"]))
            continue
        print("  port %-5s sysname=%-10s %-12s if=%-3d %s" % (
            r["port"], r["sysname"] or "(默认H3C)", r["is_switch_hint"],
            r["interface_count"], r["version_head"][:60]))
        print("        interfaces: %s" % ", ".join(r["interfaces"][:8]))
        if r["up_interfaces"]:
            print("        up: %s" % ", ".join(r["up_interfaces"][:6]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
