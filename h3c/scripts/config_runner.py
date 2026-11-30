# -*- coding: utf-8 -*-
"""按设备计划逐条下发命令并打印回显（可视化配置过程）。

与 deploy.py 的区别：
- 直接从计划 JSON 读取每台设备的 port / label / commands，不依赖 lab_config 结构；
- 每条命令的 commands 由使用者显式书写（包括 system-view），因此当设备
  卡在向导、enter_system_view() 识别失败时仍可可靠进入系统视图；
- 逐条打印命令与有实质内容的回显，便于向用户展示完整配置过程。

这是 HCL 5.10 实测中跑通 VLAN/DHCP/OSPF 综合实验所用的下发方式。
端口映射仍须用户手工开机后实测确认（默认 30001+，每次可能变化）。

用法:
  python config_runner.py --plan plan.json --host 127.0.0.1
  python config_runner.py --plan plan.json --host 127.0.0.1 --wait 0.8

计划文件格式:
  {
    "devices": [
      {"port": 30001, "label": "R1", "commands": ["system-view", "sysname R1", "..."]}
    ]
  }
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import connect as C


def configure(host, port, label, commands, wait=0.7):
    print("\n" + "=" * 60)
    print("设备 %s  (telnet %s:%d)" % (label, host, port))
    print("=" * 60)
    try:
        c = C.ComwareConsole(host, int(port)).open()   # open() 内含回车+Ctrl+C 唤醒
    except OSError as exc:
        print("无法连接 %s:%s（%s）。请确认设备已开机、端口映射正确。" % (host, port, exc))
        return 1
    try:
        for command in commands:
            out = c.cmd(command, wait=wait, max_wait=max(8, int(wait * 12)))
            print("> %s" % command)
            for line in out.splitlines():
                ls = line.strip()
                if not ls or ls.startswith("<") or ls.startswith("[") or ls == command:
                    continue
                # 只展示报错、成功与统计类回显，避免刷屏
                if ("%" in ls or "Error" in ls or "succeed" in ls.lower()
                        or ls.startswith("Total") or "Unrecognized" in ls):
                    print("    " + ls[:90])
    finally:
        c.close()
    return 0


def main():
    ap = argparse.ArgumentParser(description="按计划逐条下发并打印设备回显")
    ap.add_argument("--plan", required=True, help="设备计划 JSON 文件")
    ap.add_argument("--host", default="127.0.0.1", help="HCL 所在主机")
    ap.add_argument("--wait", type=float, default=0.7, help="每条命令基础等待秒数")
    args = ap.parse_args()

    plan = json.load(open(args.plan, encoding="utf-8-sig"))
    failed = 0
    for dev in plan.get("devices", []):
        failed += configure(args.host, dev["port"], dev.get("label", str(dev["port"])),
                            dev.get("commands", []), wait=args.wait)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
