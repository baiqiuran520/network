#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Discover HCL/VirtualBox/terminal paths without hardcoding.

Usage:
  python hcl_doctor.py
  python hcl_doctor.py --json
  python hcl_doctor.py --root D:\\h3c --root E:\\tools --deep
"""
import argparse
import json

import hcl_common


def main():
    ap = argparse.ArgumentParser(description="Discover local HCL automation paths")
    ap.add_argument("--root", action="append", default=[], help="extra search root; repeatable")
    ap.add_argument("--deep", action="store_true", help="deeper but slower search")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args()

    data = hcl_common.discover_all(extra_roots=args.root, deep=args.deep)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    print("HCL SimwareClient :", data["hcl_client"] or "NOT FOUND")
    print("HCL launcher      :", data["hcl_launcher"] or "NOT FOUND")
    print("VBoxManage        :", data["vbox_manage"] or "NOT FOUND")
    print("HCL Projects dir  :", data["projects_dir"] or "NOT FOUND")
    print("Terminal tools:")
    if not data["terminals"]:
        print("  NOT FOUND")
    for kind in ("xshell", "securecrt", "mobaxterm", "putty", "windterm"):
        if kind in data["terminals"]:
            print("  %-10s %s" % (kind, data["terminals"][kind]))


if __name__ == "__main__":
    main()
