#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plan, confirm and create a normal-privilege HCL launcher.

Hard rules implemented here:
- Never hardcode SimwareClient.exe path; discover it first.
- Always show the exact command containing: --namepipe hclctrl "<project.net>".
- Never create a shortcut unless --confirm CREATE is supplied.
- Launcher .bat content is ASCII + CRLF, because cmd.exe parses bytes using the
  active OEM code page and UTF-8 Chinese text corrupts commands.
- The launcher only loads the project; device power-on is always manual.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

import hcl_common
import hcl_picker


def resolve_exe(args):
    if args.exe:
        exe = hcl_common.norm(args.exe)
        return exe if os.path.isfile(exe) else None
    return hcl_common.find_one("SimwareClient.exe", extra_roots=args.root,
                               max_depth=5, deep=args.deep)


def print_plan(exe, net, pipe, configdir):
    cmd = hcl_common.build_hcl_command(exe, net, pipe=pipe, configdir=configdir)
    print("Planned HCL command:")
    print("  " + hcl_common.format_command(cmd))
    print("")
    print("Important:")
    print("  - Start HCL as a NORMAL user process, not 'Run as administrator'.")
    print("  - Agent and HCL must have the same Windows integrity level.")
    print("  - This launcher only loads the project. Device power-on is MANUAL.")
    return cmd


def is_ascii(text):
    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def safe_name(name):
    return re.sub(r'[\\/:*?"<>|]+', "_", name)[:80] or "HCL"


def cmd_plan(args):
    exe = resolve_exe(args)
    net = hcl_common.norm(args.net)
    if not exe:
        print("SimwareClient.exe not found. Run hcl_doctor.py or pass --exe.")
        return 2
    if not net or not os.path.isfile(net):
        print(".net file not found: %s" % net)
        return 2
    print_plan(exe, net, args.pipe, args.configdir)
    return 0


def ps_quote(value):
    """Quote a value for a PowerShell single-quoted string."""
    return str(value).replace("'", "''")


def create_lnk(out_path, exe, cmd_args, working_dir):
    """Create a Windows .lnk shortcut via PowerShell WScript.Shell.

    The .ps1 is written as UTF-8 with BOM so Unicode paths (Chinese project
    folders) survive PowerShell 5.1's default ANSI decoding.
    """
    ps = (
        "$ws = New-Object -ComObject WScript.Shell\r\n"
        "$sc = $ws.CreateShortcut('%s')\r\n"
        "$sc.TargetPath = '%s'\r\n"
        "$sc.Arguments = '%s'\r\n"
        "$sc.WorkingDirectory = '%s'\r\n"
        "$sc.Save()\r\n"
    ) % (ps_quote(out_path), ps_quote(exe),
         ps_quote(cmd_args), ps_quote(working_dir))
    handle = tempfile.NamedTemporaryFile(
        mode="w", suffix=".ps1", prefix="hcl_lnk_", delete=False,
        encoding="utf-8-sig", newline="")
    try:
        handle.write(ps)
        handle.close()
        proc = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", handle.name],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError((proc.stderr or proc.stdout or "PowerShell failed").strip())
    finally:
        try:
            os.unlink(handle.name)
        except OSError:
            pass


def cmd_create_shortcut(args):
    exe = resolve_exe(args)
    net = hcl_common.norm(args.net)
    if not exe:
        print("SimwareClient.exe not found. Run hcl_doctor.py or pass --exe.")
        return 2
    if not net or not os.path.isfile(net):
        print(".net file not found: %s" % net)
        return 2

    cmd = print_plan(exe, net, args.pipe, args.configdir)
    cmd_line = hcl_common.format_command(cmd)
    if args.confirm != "CREATE":
        print("")
        print("Refusing to create anything. After showing the command above to the")
        print("user and receiving explicit approval, rerun with: --confirm CREATE")
        return 2

    if not is_ascii(exe) or not is_ascii(net) or not is_ascii(cmd_line):
        print("Launcher path contains non-ASCII characters.")
        print("Use an ASCII path for the project/launcher, or create the shortcut manually.")
        return 2

    out_dir = hcl_common.norm(args.output_dir) or os.path.join(
        os.environ.get("USERPROFILE", ""), "Desktop")
    os.makedirs(out_dir, exist_ok=True)
    name = safe_name(args.name or "HCL-" + os.path.splitext(os.path.basename(net))[0])
    ext = ".lnk" if args.shortcut_type == "lnk" else ".bat"
    out_path = os.path.join(out_dir, name + ext)
    if os.path.exists(out_path) and not args.force:
        print("Refusing to overwrite existing launcher: %s" % out_path)
        print("Use --force only after user approval.")
        return 2
    if not is_ascii(out_path):
        print("Launcher output path contains non-ASCII characters: %s" % out_path)
        return 2

    exe_dir = os.path.dirname(exe)
    if args.shortcut_type == "bat":
        content = (
            "@echo off\r\n"
            'cd /d "%s"\r\n'
            'start "" %s\r\n'
        ) % (exe_dir, cmd_line)
        with open(out_path, "w", encoding="ascii", newline="") as fh:
            fh.write(content)
    else:
        cmd_args = hcl_common.format_command(cmd[1:])
        try:
            create_lnk(out_path, exe, cmd_args, exe_dir)
        except Exception as exc:
            print("Failed to create .lnk shortcut: %s: %s" % (type(exc).__name__, exc))
            return 3

    print("")
    print("Launcher created: %s" % out_path)
    print("Ask the user to double-click it with normal privileges.")
    return 0


def resolve_python(explicit=None):
    """Find a stable python interpreter for the picker launcher.

    Prefer the current interpreter, then PATH 'python'/'py'. Return the
    absolute path. Machine paths are discovered, never hardcoded in the skill.
    """
    if explicit:
        candidate = hcl_common.norm(explicit)
        if candidate and os.path.isfile(candidate):
            return candidate
        return None
    # Prefer a stable system python on PATH over the agent's own interpreter,
    # whose versioned path breaks when the agent is upgraded.
    candidates = []
    for name in ("python.exe", "py.exe"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    candidates.append(sys.executable)
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return hcl_common.norm(candidate)
    return None


def cmd_create_picker(args):
    """Create ONE launcher that lists all projects and lets the user choose."""
    exe = resolve_exe(args)
    if not exe:
        print("SimwareClient.exe not found. Run hcl_doctor.py or pass --exe.")
        return 2

    projects_dir = hcl_common.norm(args.projects_dir) if args.projects_dir else \
        hcl_common.default_projects_dir(exe, extra_roots=args.root, deep=args.deep)
    if not projects_dir or not os.path.isdir(projects_dir):
        print("Projects directory not found: %s" % projects_dir)
        print("Pass --projects-dir pointing to the HCL Projects folder.")
        return 2

    python_exe = resolve_python(args.python)
    if not python_exe:
        print("Python interpreter not found. Pass --python <python.exe>.")
        return 2

    picker_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hcl_picker.py")
    if not os.path.isfile(picker_py):
        print("hcl_picker.py not found next to hcl_launch.py: %s" % picker_py)
        return 2

    projects = hcl_picker.collect_projects(projects_dir)
    print("Unified HCL launcher plan:")
    print("  - SimwareClient.exe : %s" % exe)
    print("  - Projects dir      : %s" % projects_dir)
    print("  - Projects found    : %d" % len(projects))
    for display, full in projects:
        print("      * %s" % display)
    print("  - Python interpreter: %s" % python_exe)
    print("  - Picker script     : %s" % picker_py)
    print("")
    print("The single launcher will show this project list on double-click and")
    print("open the chosen project with --namepipe hclctrl as a NORMAL process.")
    print("Device power-on remains MANUAL.")

    if args.confirm != "CREATE":
        print("")
        print("Refusing to create anything. After showing this plan to the user")
        print("and receiving explicit approval, rerun with: --confirm CREATE")
        return 2

    picker_args = [python_exe, picker_py, "--projects-dir", projects_dir,
                   "--exe", exe, "--pipe", args.pipe]
    if args.configdir:
        picker_args += ["--configdir", args.configdir]
    cmd_line = hcl_common.format_command(picker_args)

    out_dir = hcl_common.norm(args.output_dir) or os.path.join(
        os.environ.get("USERPROFILE", ""), "Desktop")
    os.makedirs(out_dir, exist_ok=True)
    name = safe_name(args.name or "HCL-Launcher")
    ext = ".lnk" if args.shortcut_type == "lnk" else ".bat"
    out_path = os.path.join(out_dir, name + ext)
    if os.path.exists(out_path) and not args.force:
        print("Refusing to overwrite existing launcher: %s" % out_path)
        print("Use --force only after user approval.")
        return 2

    if args.shortcut_type == "bat":
        # cmd.exe parses bat bytes with the OEM code page -> keep it ASCII.
        if not all(is_ascii(v) for v in [python_exe, picker_py, projects_dir,
                                         exe, cmd_line, out_path]):
            print("Launcher paths contain non-ASCII characters.")
            print("Use --shortcut-type lnk for Unicode-safe paths instead.")
            return 2
        content = (
            "@echo off\r\n"
            "title HCL Project Launcher\r\n"
            "%s\r\n"
        ) % cmd_line
        with open(out_path, "w", encoding="ascii", newline="") as fh:
            fh.write(content)
    else:
        # .lnk target is python.exe; arguments are the picker script + paths.
        cmd_args = hcl_common.format_command(picker_args[1:])
        try:
            create_lnk(out_path, python_exe, cmd_args, os.path.dirname(picker_py))
        except Exception as exc:
            print("Failed to create .lnk shortcut: %s: %s" % (type(exc).__name__, exc))
            return 3

    print("")
    print("Unified launcher created: %s" % out_path)
    print("Double-click it, pick a project number, then power on devices manually.")
    return 0


def cmd_launch(args):
    exe = resolve_exe(args)
    net = hcl_common.norm(args.net)
    if not exe:
        print("SimwareClient.exe not found. Run hcl_doctor.py or pass --exe.")
        return 2
    if not net or not os.path.isfile(net):
        print(".net file not found: %s" % net)
        return 2
    cmd = print_plan(exe, net, args.pipe, args.configdir)
    if not args.yes:
        print("")
        print("Direct launch is not recommended from an automation session.")
        print("Prefer creating a launcher and asking the user to double-click it.")
        print("Rerun with --yes if the user explicitly accepted direct launch.")
        return 2
    try:
        # Detach the emulator from the automation shell's process group.
        # Without this, the tool runner kills the emulator as soon as the
        # launching command finishes (it looks like an instant exit).
        flags = 0
        if os.name == "nt":
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | \
                    getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        proc = subprocess.Popen(cmd, cwd=os.path.dirname(exe), shell=False,
                                creationflags=flags)
        print("Submitted launch request. PID=%s" % proc.pid)
        print("Process detached from automation shell (survives command exit).")
        return 0
    except Exception as exc:
        print("Launch failed: %s: %s" % (type(exc).__name__, exc))
        if "740" in str(exc):
            print("WinError 740 means elevation is required; use a normal-user launcher instead.")
        return 3


def add_common_args(sub):
    sub.add_argument("--net", required=True, help="path to the .net project")
    sub.add_argument("--pipe", default="hclctrl", help="namepipe name, default hclctrl")
    sub.add_argument("--configdir", help="optional HCL config directory")
    sub.add_argument("--exe", help="explicit SimwareClient.exe path")
    sub.add_argument("--root", action="append", default=[], help="extra search root; repeatable")
    sub.add_argument("--deep", action="store_true", help="deeper but slower search")


def main():
    ap = argparse.ArgumentParser(description="Plan/create a controlled HCL launcher")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("plan", help="show the exact namepipe command")
    add_common_args(p)
    p.set_defaults(func=cmd_plan)

    c = sub.add_parser("create-shortcut", help="create one-project launcher after confirmation")
    add_common_args(c)
    c.add_argument("--confirm", default="", help="must be exactly CREATE")
    c.add_argument("--name", help="launcher name")
    c.add_argument("--output-dir", help="default: current user Desktop")
    c.add_argument("--shortcut-type", choices=["bat", "lnk"], default="bat",
                   help="bat is recommended; lnk uses a normal Windows shortcut")
    c.add_argument("--force", action="store_true", help="overwrite existing launcher")
    c.set_defaults(func=cmd_create_shortcut)

    cp = sub.add_parser("create-picker", help="create ONE launcher that lists all projects")
    cp.add_argument("--pipe", default="hclctrl", help="namepipe name, default hclctrl")
    cp.add_argument("--configdir", help="optional HCL config directory")
    cp.add_argument("--exe", help="explicit SimwareClient.exe path")
    cp.add_argument("--projects-dir", help="HCL Projects dir; discovered if omitted")
    cp.add_argument("--python", help="python interpreter; discovered if omitted")
    cp.add_argument("--root", action="append", default=[], help="extra search root; repeatable")
    cp.add_argument("--deep", action="store_true", help="deeper but slower search")
    cp.add_argument("--confirm", default="", help="must be exactly CREATE")
    cp.add_argument("--name", help="launcher name, default HCL-Launcher")
    cp.add_argument("--output-dir", help="default: current user Desktop")
    cp.add_argument("--shortcut-type", choices=["bat", "lnk"], default="bat",
                   help="bat is recommended; lnk handles Unicode paths")
    cp.add_argument("--force", action="store_true", help="overwrite existing launcher")
    cp.set_defaults(func=cmd_create_picker)

    l = sub.add_parser("launch", help="directly launch HCL; not recommended")
    add_common_args(l)
    l.add_argument("--yes", action="store_true", help="user explicitly accepted direct launch")
    l.set_defaults(func=cmd_launch)

    args = ap.parse_args()
    if not getattr(args, "cmd", None):
        ap.print_help()
        return 0
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
