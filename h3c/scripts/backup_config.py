# -*- coding: utf-8 -*-
"""校验后备份：读取各设备 current-configuration，按
    「<设备名>配置文件-YYYYMM-HHMMSS.backup.cfg」命名保存到 backups/。

命名示例: R1配置文件-202611-153652.backup.cfg
（年月份 YYYYMM、时间 HHMMSS、.backup.<原扩展名>）

用法:
  python backup_config.py --config lab_config.json
  python backup_config.py --config lab_config.json --devices R1 R2
  python backup_config.py --config lab_config.json --host 127.0.0.1 --outdir ../backups

依赖: 同目录 connect.py（仅标准库）
"""
import os
import sys
import json
import argparse
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "lab_config.json")


def load_config(path):
    if not os.path.exists(path):
        sys.stderr.write("未找到配置文件: %s\n" % path)
        sys.exit(2)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def backup_device(host, devices, name, outdir, stamp, suffix):
    import connect as C
    port = devices[name]["port"]
    try:
        c = C.ComwareConsole(host, port).open()
    except OSError as exc:
        print("[%s] CONNECT FAILED: %s" % (name, exc))
        return None
    try:
        c.cmd("return", wait=0.3)
        cfg = c.cmd("display current-configuration", wait=2.0, max_wait=25)
    finally:
        c.close()
    os.makedirs(outdir, exist_ok=True)
    fname = "%s配置文件-%s.backup.%s" % (name, stamp, suffix)
    path = os.path.join(outdir, fname)
    with open(path, "w", encoding="utf-8") as f:
        f.write(cfg)
    print("[%s] BACKUP -> %s" % (name, path))
    return path


def main():
    ap = argparse.ArgumentParser(description="校验后按规范命名备份设备配置")
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--host", default=None)
    ap.add_argument("--devices", nargs="*", help="设备名；省略则备份 configs 内全部")
    ap.add_argument("--outdir", default=os.path.join(HERE, "..", "backups"))
    ap.add_argument("--suffix", default="cfg", help=".backup.<suffix> 的后缀，默认 cfg")
    args = ap.parse_args()

    cfg = load_config(args.config)
    host = args.host or cfg.get("host") or os.environ.get("HCL_HOST") or "127.0.0.1"
    devices = cfg.get("devices", {})
    names = args.devices or list(cfg.get("configs", {}).keys()) or list(devices.keys())
    if not names:
        print("没有可备份的设备。")
        sys.exit(1)

    now = datetime.datetime.now()
    stamp = now.strftime("%Y%m") + "-" + now.strftime("%H%M%S")
    ok = 0
    for n in names:
        if n not in devices:
            print("skip %s: 未在 devices 中定义" % n)
            continue
        if backup_device(host, devices, n, args.outdir, stamp, args.suffix):
            ok += 1
    print("DONE %d/%d 备份完成，时间戳 %s" % (ok, len(names), stamp))
    sys.exit(0 if ok == len(names) else 1)


if __name__ == "__main__":
    main()
