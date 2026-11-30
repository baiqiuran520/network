#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Interactive HCL project picker (one launcher, many projects).

A single desktop launcher points here. On double-click it:
  1. discovers SimwareClient.exe and the HCL Projects directory (no hardcoding);
  2. lists every .net topology found there as a numbered menu;
  3. lets the user type a number to pick one;
  4. starts that project with --namepipe hclctrl as a NORMAL user process.

Hard rules:
- Device power-on is ALWAYS manual. This script only loads a project.
- Never hardcode machine-specific paths; discover or accept them as arguments.
- Non-interactive mode (--list / --select) is available for agent use.
- Python standard library only.
"""
import argparse
import os
import subprocess
import sys

import hcl_common


def collect_projects(projects_dir, extra_roots=None, deep=False):
    """Return [(display_name, net_path), ...] sorted by name."""
    projects_dir = hcl_common.norm(projects_dir)
    if not projects_dir or not os.path.isdir(projects_dir):
        raise RuntimeError("Projects directory not found: %s" % projects_dir)

    hits = []
    for dirpath, dirs, files in os.walk(projects_dir, topdown=True):
        dirs[:] = [d for d in dirs if d.lower() not in hcl_common.SKIP_DIRS]
        for name in files:
            if name.lower().endswith(".net"):
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, projects_dir)
                display = os.path.splitext(rel)[0]
                hits.append((display.replace("\\", " / "), full))

    # de-duplicate by real path, keep first occurrence
    seen = set()
    uniq = []
    for display, full in hits:
        key = os.path.normcase(full)
        if key in seen:
            continue
        seen.add(key)
        uniq.append((display, full))
    uniq.sort(key=lambda item: item[0].lower())
    return uniq


def show_menu(projects, projects_dir):
    print("")
    print("=" * 68)
    print(" HCL project launcher")
    print(" Projects: %s" % projects_dir)
    print("=" * 68)
    if not projects:
        print(" No .net project found here.")
        return
    for idx, (display, full) in enumerate(projects, 1):
        print("  [%2d] %s" % (idx, display))
    print("-" * 68)
    print("  Enter a number to open, or 'q' to quit.")
    print("=" * 68)


def choose_project(projects):
    """Prompt until a valid index is chosen. Returns project tuple or None."""
    while True:
        try:
            answer = input("Select project [1-%d], q to quit: " % len(projects)).strip()
        except (EOFError, KeyboardInterrupt):
            print("")
            return None
        if answer.lower() in ("q", "quit", "exit"):
            return None
        if answer.isdigit():
            idx = int(answer)
            if 1 <= idx <= len(projects):
                return projects[idx - 1]
        print("Invalid input. Type a number from 1 to %d, or q." % len(projects))


def launch(exe, net, pipe, configdir):
    cmd = hcl_common.build_hcl_command(exe, net, pipe=pipe, configdir=configdir)
    print("")
    print("Opening project:")
    print("  %s" % net)
    print("Command:")
    print("  " + hcl_common.format_command(cmd))
    print("")
    print("Reminder:")
    print("  - Double-click / run as a NORMAL user, never 'Run as administrator'.")
    print("  - This only LOADS the project. Power on devices MANUALLY in HCL.")
    try:
        proc = subprocess.Popen(cmd, cwd=os.path.dirname(exe), shell=False)
        print("HCL started, PID=%s" % proc.pid)
        return 0
    except Exception as exc:
        print("Launch failed: %s: %s" % (type(exc).__name__, exc))
        if "740" in str(exc):
            print("WinError 740 means elevation is required; use normal privileges.")
        return 3


def main():
    ap = argparse.ArgumentParser(
        description="One HCL launcher: choose which project to open")
    ap.add_argument("--projects-dir", help="HCL Projects root; discovered if omitted")
    ap.add_argument("--exe", help="explicit SimwareClient.exe path")
    ap.add_argument("--pipe", default="hclctrl", help="namepipe name, default hclctrl")
    ap.add_argument("--configdir", help="optional HCL config directory")
    ap.add_argument("--root", action="append", default=[], help="extra search root; repeatable")
    ap.add_argument("--deep", action="store_true", help="deeper but slower search")
    ap.add_argument("--list", action="store_true",
                    help="list projects without launching (agent use)")
    ap.add_argument("--select", help="select by number or name substring, non-interactive")
    ap.add_argument("--yes", action="store_true",
                    help="confirm non-interactive launch (required with --select)")
    args = ap.parse_args()

    exe = hcl_common.norm(args.exe) if args.exe else hcl_common.find_one(
        "SimwareClient.exe", extra_roots=args.root, max_depth=5, deep=args.deep)
    if not exe or not os.path.isfile(exe):
        print("SimwareClient.exe not found. Run hcl_doctor.py or pass --exe.")
        return 2

    projects_dir = hcl_common.norm(args.projects_dir) if args.projects_dir else \
        hcl_common.default_projects_dir(exe, extra_roots=args.root, deep=args.deep)
    try:
        projects = collect_projects(projects_dir)
    except RuntimeError as exc:
        print(str(exc))
        print("Pass --projects-dir or run hcl_doctor.py.")
        return 2

    if not projects:
        print("No .net project found under: %s" % projects_dir)
        return 2

    if args.list:
        for idx, (display, full) in enumerate(projects, 1):
            print("%2d\t%s\t%s" % (idx, display, full))
        return 0

    selected = None
    if args.select:
        token = args.select.strip()
        if token.isdigit():
            idx = int(token)
            if 1 <= idx <= len(projects):
                selected = projects[idx - 1]
        else:
            matches = [p for p in projects if token.lower() in p[0].lower()]
            if len(matches) == 1:
                selected = matches[0]
            elif len(matches) > 1:
                print("Ambiguous name '%s', matches %d projects:" % (token, len(matches)))
                for display, _ in matches:
                    print("  " + display)
                return 2
        if selected is None:
            print("No matching project for '%s'." % token)
            return 2
        if not args.yes:
            print("Non-interactive launch requires --yes after user confirmation.")
            print("Would open: %s" % selected[1])
            return 2
    else:
        if not sys.stdin.isatty():
            print("No interactive console. Use --list to see projects, or --select N --yes.")
            return 2
        show_menu(projects, projects_dir)
        selected = choose_project(projects)
        if selected is None:
            print("Cancelled. No project opened.")
            return 0

    return launch(exe, selected[1], args.pipe, args.configdir)


if __name__ == "__main__":
    sys.exit(main())
