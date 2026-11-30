#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Common discovery helpers for the H3C/HCL skill.

The skill must not hardcode machine-specific paths. Use this module to locate
HCL, SimwareClient.exe, VBoxManage.exe, terminal tools and the HCL Projects
directory. Python standard library only.
"""
import glob
import os
import shutil
import string

# 终端工具泛化（准则 7）：不绑定 Xshell，发现到哪个用哪个。
# 未列出的终端仍可用 telnet <host> <port> 手工连接，能力不依赖特定厂商。
TERMINALS = {
    "xshell": "Xshell.exe",
    "securecrt": "SecureCRT.exe",
    "putty": "putty.exe",
    "mobaxterm": "MobaXterm.exe",
    "windterm": "WindTerm.exe",
    "finalshell": "FinalShell.exe",
    "tabby": "Tabby.exe",
    "electerm": "electerm.exe",
}

SKIP_DIRS = {
    "$recycle.bin", "system volume information", "windows", "programdata",
    "appdata", "node_modules", ".git", "__pycache__", "temp", "tmp",
}


def norm(path):
    if not path:
        return None
    return os.path.abspath(os.path.expandvars(os.path.expanduser(str(path))))


def uniq(paths):
    seen = set()
    out = []
    for p in paths:
        if not p:
            continue
        p = norm(p)
        key = os.path.normcase(p)
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def quote_arg(value):
    text = str(value)
    if not text:
        return '""'
    if '"' in text:
        return text
    looks_like_path = ("\\" in text or "/" in text or ":" in text)
    if looks_like_path or " " in text or "\t" in text:
        return '"%s"' % text
    return text


def format_command(cmd):
    return " ".join(quote_arg(x) for x in cmd)


def build_hcl_command(exe, net, pipe="hclctrl", configdir=None):
    """Build the command line that loads a project with the requested start args.

    The --namepipe flag is kept because the user requires it in the launcher,
    but it is not used for any device power-on automation.
    """
    cmd = [exe]
    if configdir:
        cmd += ["--configdir", configdir]
    if pipe:
        cmd += ["--namepipe", pipe]
    cmd += [net]
    return cmd


def _registry_entries():
    """Yield (display_name, candidate_paths) from installed-program registry keys."""
    try:
        import winreg
    except ImportError:
        return
    roots = []
    for root in (getattr(winreg, "HKEY_LOCAL_MACHINE", None),
                 getattr(winreg, "HKEY_CURRENT_USER", None)):
        if root is None:
            continue
        for sub in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                    r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
            roots.append((root, sub))
    for root, sub in roots:
        try:
            key = winreg.OpenKey(root, sub)
        except OSError:
            continue
        try:
            count = winreg.QueryInfoKey(key)[0]
        except OSError:
            count = 0
        for i in range(count):
            try:
                sk = winreg.OpenKey(key, winreg.EnumKey(key, i))
            except OSError:
                continue
            try:
                display = str(winreg.QueryValueEx(sk, "DisplayName")[0])
            except OSError:
                display = ""
            candidates = []
            for value in ("DisplayIcon", "InstallLocation", "UninstallString"):
                try:
                    raw = str(winreg.QueryValueEx(sk, value)[0]).strip()
                except OSError:
                    continue
                if not raw:
                    continue
                raw = raw.strip('"')
                if value == "DisplayIcon":
                    raw = raw.split(",")[0].strip('"')
                    if os.path.isfile(raw):
                        candidates.append(raw)
                    else:
                        candidates.append(os.path.dirname(raw))
                elif value == "InstallLocation":
                    candidates.append(raw)
                else:
                    candidates.append(os.path.dirname(raw))
            if display or candidates:
                yield display, candidates


def _registry_matches(needle, exe_name=None):
    needle = needle.lower()
    exe_name = (exe_name or "").lower()
    found = []
    for display, candidates in _registry_entries():
        text = display.lower()
        if needle not in text and (exe_name and exe_name not in text):
            continue
        for cand in candidates:
            if not cand:
                continue
            if os.path.isdir(cand) and exe_name:
                found.append(os.path.join(cand, exe_name))
            elif os.path.isfile(cand):
                found.append(cand)
    return uniq(found)


def search_roots(extra_roots=None, deep=False):
    roots = []
    for p in extra_roots or []:
        roots.append(p)

    env_names = ["USERPROFILE", "PROGRAMFILES", "PROGRAMFILES(X86)",
                 "LOCALAPPDATA", "APPDATA", "SYSTEMDRIVE"]
    for name in env_names:
        roots.append(os.environ.get(name))

    user = norm(os.environ.get("USERPROFILE"))
    if user:
        roots += [
            os.path.join(user, "Desktop"),
            os.path.join(user, "HCL"),
            os.path.join(user, "OneDrive", "Desktop"),
        ]

    roots += [
        r"C:\Program Files",
        r"C:\Program Files (x86)",
        r"C:\Program Files\NetSarang",
        r"C:\Program Files (x86)\NetSarang",
        r"C:\Program Files\HCL",
        r"C:\Program Files (x86)\HCL",
    ]

    for drive in string.ascii_uppercase:
        root = "%s:\\" % drive
        if os.path.isdir(root):
            roots.append(root)

    if deep:
        # Deep mode keeps every drive root but allows a larger walk depth.
        return uniq(roots)
    return uniq(roots)


def find_files(filename, extra_roots=None, max_depth=4, deep=False):
    """Find files by exact basename in common roots, with bounded depth."""
    filename = filename.lower()
    found = []
    skip = set(SKIP_DIRS)
    if deep:
        skip.discard("appdata")
        skip.discard("programdata")
    for root in search_roots(extra_roots, deep=deep):
        if not os.path.isdir(root):
            continue
        root_hits = []
        for dirpath, dirs, files in os.walk(root, topdown=True):
            dirs[:] = [d for d in dirs if d.lower() not in skip]
            rel = os.path.relpath(dirpath, root)
            depth = 0 if rel == "." else len(rel.split(os.sep))
            if depth >= max_depth:
                dirs[:] = []
            for name in files:
                if name.lower() == filename:
                    root_hits.append(os.path.join(dirpath, name))
            if root_hits and not deep:
                # One good hit per root is enough; preference is applied later.
                break
        found.extend(root_hits)
    return uniq(found)


def find_one(filename, extra_roots=None, max_depth=4, deep=False):
    hits = find_files(filename, extra_roots=extra_roots,
                      max_depth=max_depth, deep=deep)
    return hits[0] if hits else None


def choose_path(candidates, prefer=(), avoid=()):
    """Choose a discovery hit, preferring HCL/VirtualBox folders."""
    for p in candidates:
        low = str(p).lower()
        if any(str(x).lower() in low for x in avoid):
            continue
        if any(str(x).lower() in low for x in prefer):
            return p
    return candidates[0] if candidates else None


def find_terminals(extra_roots=None, deep=False):
    """Discover terminal tools. Xshell is checked first by caller preference."""
    found = {}
    for kind, exe in TERMINALS.items():
        candidates = _registry_matches(kind, exe)
        if not candidates:
            candidates = find_files(exe, extra_roots=extra_roots,
                                    max_depth=4, deep=deep)
        which = shutil.which(exe)
        if which:
            candidates.append(which)
        candidates = uniq(candidates)
        if candidates:
            found[kind] = candidates[0]
    return found


def default_projects_dir(hcl_client=None, extra_roots=None, deep=False):
    """Return the most plausible HCL Projects directory."""
    candidates = []
    user = norm(os.environ.get("USERPROFILE"))
    if user:
        candidates.append(os.path.join(user, "HCL", "Projects"))
    if hcl_client:
        hcl_dir = os.path.dirname(hcl_client)
        candidates += [
            os.path.join(os.path.dirname(hcl_dir), "Projects"),
            os.path.join(hcl_dir, "Projects"),
        ]
    for pattern in ("HCL\\Projects", "HCL\\projects"):
        for root in search_roots(extra_roots, deep=deep):
            candidates += glob.glob(os.path.join(root, pattern))
    for p in uniq(candidates):
        if os.path.isdir(p):
            return p
    return uniq(candidates)[0] if candidates else (os.path.join(user, "HCL", "Projects") if user else "")


def discover_all(extra_roots=None, deep=False):
    """Discover everything the HCL workflow needs."""
    hcl_client = choose_path(
        find_files("SimwareClient.exe", extra_roots, max_depth=5, deep=deep),
        prefer=("hcl", "h3c"), avoid=("ldplayer",))
    hcl_launcher = choose_path(
        find_files("H3C Cloud Lab.exe", extra_roots, max_depth=5, deep=deep),
        prefer=("hcl", "h3c"), avoid=("ldplayer",))
    vbox_hits = find_files("VBoxManage.exe", extra_roots, max_depth=6, deep=deep)
    vbox_manage = choose_path(
        vbox_hits, prefer=("hcl", "h3c", "virtualbox"),
        avoid=("ldplayer", "ldplayer9box"))
    return {
        "hcl_client": hcl_client,
        "hcl_launcher": hcl_launcher,
        "vbox_manage": vbox_manage,
        "projects_dir": default_projects_dir(hcl_client, extra_roots, deep=deep),
        "terminals": find_terminals(extra_roots, deep=deep),
    }
