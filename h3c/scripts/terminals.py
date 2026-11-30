#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Discover Xshell/SecureCRT/PuTTY/MobaXterm/WindTerm and open HCL telnet windows.

Usage:
  python terminals.py detect
  python terminals.py list --config lab_config.json
  python terminals.py open --config lab_config.json --yes
"""
import argparse
import json
import os
import subprocess
import sys

import hcl_common


# 终端泛化（准则 7）：Xshell / CRT / PuTTY 等均可用，按偏好自动选择。
# 未发现任何终端时输出通用 telnet 命令，用户可用任意终端手工连接。
PREFERENCE = ["xshell", "securecrt", "mobaxterm", "putty",
              "windterm", "finalshell", "tabby", "electerm"]


def load_config(path):
    if not os.path.isfile(path):
        raise SystemExit("config not found: %s" % path)
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def build_args(kind, exe, host, port, name):
    if kind == "putty":
        return [exe, "-telnet", "-P", str(port), str(host), "-title", name]
    if kind == "securecrt":
        return [exe, "/TELNET", str(host), str(port)]
    if kind == "xshell":
        # Xshell 5/7 command line requires -url; a bare URL is ignored and
        # the process exits immediately (observed 2026-11-30).
        return [exe, "-url", "telnet://%s:%d" % (host, int(port))]
    return [exe, "telnet://%s:%d" % (host, int(port))]


def select_tool(tools, wanted):
    if wanted != "auto":
        if wanted not in tools:
            raise SystemExit("tool not found: %s (run detect)" % wanted)
        return wanted, tools[wanted]
    for kind in PREFERENCE:
        if kind in tools:
            return kind, tools[kind]
    return None, None


def main():
    ap = argparse.ArgumentParser(description="Discover/open terminal consoles for HCL devices")
    sub = ap.add_subparsers(dest="cmd")

    d = sub.add_parser("detect", help="list discovered terminal tools")
    d.add_argument("--root", action="append", default=[])
    d.add_argument("--deep", action="store_true")
    d.add_argument("--json", action="store_true")

    l = sub.add_parser("list", help="list telnet commands without opening anything")
    l.add_argument("--config", default="lab_config.json")
    l.add_argument("--devices", help="comma separated device names")
    l.add_argument("--root", action="append", default=[])
    l.add_argument("--deep", action="store_true")

    o = sub.add_parser("open", help="open terminal windows")
    o.add_argument("--config", default="lab_config.json")
    o.add_argument("--tool", choices=["auto"] + PREFERENCE, default="auto")
    o.add_argument("--devices", help="comma separated device names")
    o.add_argument("--yes", action="store_true", help="user explicitly allowed opening windows")
    o.add_argument("--root", action="append", default=[])
    o.add_argument("--deep", action="store_true")

    args = ap.parse_args()
    if not getattr(args, "cmd", None):
        ap.print_help()
        return 0

    tools = hcl_common.find_terminals(extra_roots=args.root, deep=args.deep)

    if args.cmd == "detect":
        if args.json:
            print(json.dumps(tools, ensure_ascii=False, indent=2))
            return 0
        if not tools:
            print("No terminal tool found.")
            return 0
        for kind in PREFERENCE:
            if kind in tools:
                print("%-10s %s" % (kind, tools[kind]))
        return 0

    cfg = load_config(args.config)
    host = cfg.get("host") or "127.0.0.1"
    devices = cfg.get("devices", {})
    wanted_devices = getattr(args, "devices", None)
    if wanted_devices:
        keep = {x.strip() for x in wanted_devices.split(",")}
        devices = {k: v for k, v in devices.items() if k in keep}
    if not devices:
        raise SystemExit("no devices in config")

    if args.cmd == "list":
        print("telnet command list (host=%s):" % host)
        for name, spec in devices.items():
            print("  %-10s telnet %s %s" % (name, host, spec.get("port")))
        if not tools:
            print("No terminal tool found. Install Xshell or use the list above manually.")
        return 0

    kind, exe = select_tool(tools, args.tool)
    if not exe:
        print("No terminal tool found. Manual commands:")
        for name, spec in devices.items():
            print("  telnet %s %s  # %s" % (host, spec.get("port"), name))
        return 2
    if not args.yes:
        print("Tool selected: %s (%s)" % (kind, exe))
        print("Refusing to open windows without --yes after user approval.")
        return 2

    print("Using terminal: %s (%s)" % (kind, exe))
    for name, spec in devices.items():
        cmd = build_args(kind, exe, host, spec.get("port"), name)
        try:
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            subprocess.Popen(cmd, shell=False, creationflags=flags)
            print("  opened %s -> %s:%s" % (name, host, spec.get("port")))
        except Exception as exc:
            print("  failed %s: %s" % (name, exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
