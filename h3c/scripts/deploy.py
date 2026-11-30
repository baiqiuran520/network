# -*- coding: utf-8 -*-
"""按 lab_config.json 批量下发 Comware V7 配置。带错误检测、save force、下发前备份、dry-run。

用法:
  python deploy.py                       # 下发 configs 里全部设备
  python deploy.py <设备名1> <设备名2>   # 仅指定设备
  python deploy.py ACL                  # 仅下发 acl_stage（策略建议最后发）
  python deploy.py --dry-run            # 只打印计划，不连设备不下发
  python deploy.py --config mylab.json  # 指定配置文件
  python deploy.py --yes                # 跳过确认交互

安全护栏:
  - 下发前把每台网络设备的 current-configuration 备份到 ../backups/<name>.cfg.txt
  - 打印设备清单要求确认（--yes 跳过）
  - --dry-run 完全不连接设备

依赖: 同目录 connect.py（仅 python 标准库）
"""
import os
import re
import sys
import json
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "lab_config.json")

ERR = re.compile(
    r"Error:|% Unrecognized|Invalid|Wrong parameter|Ambiguous command|"
    r"Too many parameters|Incomplete command|Permission denied|Failed", re.I)


def load_config(path):
    if not os.path.exists(path):
        sys.stderr.write("未找到配置文件: %s\n" % path)
        sys.stderr.write("请先复制 %s 为 lab_config.json 并按实验修改。\n"
                         % os.path.join(HERE, "lab_config.example.json"))
        sys.exit(2)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def deploy_device(host, devices, name, lines, backup=True):
    import connect as C
    spec = devices[name]
    port = spec["port"]
    try:
        c = C.ComwareConsole(host, port).open()
    except OSError as exc:
        msg = "无法连接 %s:%s（%s）。请确认设备已开机，并用 connect.py scan 重新确认端口映射。" % (
            host, port, exc)
        print("[%s] CONNECT FAILED: %s" % (name, msg))
        return [("<connect>", msg)]
    declared = spec.get("type", "switch")
    kind = c.prompt_kind()
    # HCL 里名为 PC 的节点通常是 MSR 路由器模拟，同样有 system-view。
    # 因此是否当“无系统终端”处理必须以实际提示符为准：仅当声明为终端
    # 且提示符真的是终端（PC> / #）时才跳过系统视图。否则一律按 Comware 处理。
    terminal_declared = declared in ("pc", "server", "phone", "terminal")
    is_terminal = terminal_declared and kind == "terminal"
    is_comware = not is_terminal
    log = ["=== DEVICE %s (port %s type %s prompt=%s comware=%s) ===" %
           (name, port, declared or "switch", kind, is_comware)]

    if is_comware:
        c.enter_system_view()

    if backup and is_comware:
        c.cmd("return", wait=0.3)
        cfg = c.cmd("display current-configuration", wait=2.0, max_wait=25)
        bdir = os.path.join(HERE, "..", "backups")
        os.makedirs(bdir, exist_ok=True)
        open(os.path.join(bdir, name + ".cfg.txt"), "w", encoding="utf-8").write(cfg)
        log.append("\n--- BACKUP saved to backups/%s.cfg.txt ---\n" % name)
        c.enter_system_view()

    errors = []
    for line in lines:
        out = c.push(line, 0.4)
        log.append(">>> %s" % line)
        if out.strip():
            log.append(out.rstrip())
        if ERR.search(out):
            errors.append((line, " ".join(out.split())[:180]))

    if is_comware:
        c.cmd("return", wait=0.4)
        save = c.cmd("save force", wait=1.5, max_wait=8)
        log.append("\n--- SAVE (save force) ---\n" + save)
    c.close()

    ldir = os.path.join(HERE, "..", "deploy_logs")
    os.makedirs(ldir, exist_ok=True)
    open(os.path.join(ldir, name + ".log"), "w", encoding="utf-8").write("\n".join(log))
    print("[%s] cmds=%d errors=%d" % (name, len(lines), len(errors)))
    for line, msg in errors:
        print("   ERR %-50s -> %s" % (line[:50], msg))
    return errors


def main():
    ap = argparse.ArgumentParser(description="按 lab_config.json 下发 Comware 配置")
    ap.add_argument("devices", nargs="*", help="设备名（与 lab_config 一致）；ACL 表示策略阶段")
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--no-backup", action="store_true")
    args = ap.parse_args()

    cfg = load_config(args.config)
    host = cfg.get("host") or os.environ.get("HCL_HOST")
    devices = cfg.get("devices", {})
    configs = cfg.get("configs", {})
    acl_stage = cfg.get("acl_stage", {})

    do_acl = "ACL" in args.devices
    names = [n for n in args.devices if n != "ACL"] or list(configs.keys())

    plan = []
    for n in names:
        if n not in devices:
            print("skip %s: 未在 devices 中定义" % n); continue
        if n not in configs:
            print("skip %s: 未在 configs 中定义" % n); continue
        plan.append(("cfg", n))
    if do_acl:
        for n in acl_stage:
            if n not in devices:
                print("skip ACL %s: 未在 devices 中定义" % n); continue
            plan.append(("acl", n))

    if not plan:
        print("没有可下发的设备，请检查 lab_config.json。")
        sys.exit(1)

    if args.dry_run:
        print("DRY-RUN  host=%s" % host)
        for kind, n in plan:
            spec = devices[n]
            tag = "ACL阶段" if kind == "acl" else "基础配置"
            src = acl_stage[n] if kind == "acl" else configs[n]
            print("  将连接 %s:%s (%s) 下发 %s 共 %d 条命令"
                  % (host, spec["port"], spec.get("type"), tag, len(src)))
        print("（未连接任何设备，未做任何改动）")
        return

    if not args.yes:
        print("准备向以下设备下发配置 (host=%s):" % host)
        for kind, n in plan:
            spec = devices[n]
            tag = "ACL阶段" if kind == "acl" else "基础配置"
            print("  %-6s %s:%s (%s)  %s" % (n, host, spec["port"], spec.get("type"), tag))
        ans = input("确认下发? [y/N] ").strip().lower()
        if ans != "y":
            print("已取消。")
            return

    total = []
    for kind, n in plan:
        src = acl_stage[n] if kind == "acl" else configs[n]
        total += [(n, *e) for e in deploy_device(host, devices, n, src, backup=not args.no_backup)]
    print("\nTOTAL ERRORS:", len(total))
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
