#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HCL 统一启动器（网页 UI 版）。

一个桌面快捷方式 -> 启动本地网页 -> 全局索引所有 .net 工程 -> 点选即自动载入工程。
全局索引：主工程目录 + 桌面/文档/下载/HCL/各盘符 + 用户在页面里添加的自定义路径。
设备开机仍由用户手工完成（铁律，不自动开机）。

依赖：仅 Python 标准库（http.server / subprocess / webbrowser / socket）。
路径全部由 hcl_common / hcl_picker 动态发现，不硬编码个人路径。

用法（脚本在 webui/ 目录，依赖自动从 ../scripts 加载）：
  python webui/hcl_launcher_ui.py                  # 启动服务并打开浏览器
  python webui/hcl_launcher_ui.py --no-browser     # 只启动服务（调试）
  python webui/hcl_launcher_ui.py --port 18765     # 指定端口（默认自动选空闲）
  python webui/hcl_launcher_ui.py --dry-run        # 打开工程只回命令不真启动（测试）
  python webui/hcl_launcher_ui.py --install        # 创建桌面唯一快捷方式 HCL-Launcher.bat
"""
import os
import sys
import json
import html
import socket
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

HERE = os.path.dirname(os.path.abspath(__file__))        # .../h3c-skill/webui
SKILL_ROOT = os.path.dirname(HERE)                        # skill 根目录（不写死盘符）
SCRIPTS_DIR = os.path.join(SKILL_ROOT, "scripts")         # 依赖的公共脚本
for _p in (SCRIPTS_DIR, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hcl_common
import hcl_picker

PIPE = "hclctrl"
# Persisted config at skill root (moves with the skill directory, never hardcode a drive).
CONFIG_PATH = os.path.join(SKILL_ROOT, "launcher_roots.json")


def load_extra_roots():
    """User-configured extra project roots (persisted across moves)."""
    try:
        if os.path.isfile(CONFIG_PATH):
            data = json.load(open(CONFIG_PATH, encoding="utf-8"))
            roots = data.get("extra_roots", []) if isinstance(data, dict) else []
            return [hcl_common.norm(r) for r in roots if r]
    except Exception:
        pass
    return []


def save_extra_roots(roots):
    data = {"extra_roots": roots}
    with open(CONFIG_PATH, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return CONFIG_PATH


def discover():
    """Fast discovery of (exe, projects_dir) without a full-disk os.walk.

    hcl_common.discover_all() walks every drive root and can take tens of
    seconds; the UI must start instantly. We check registry + known paths.
    """
    exe = None
    # 1) registry-installed HCL (fast, no walk)
    try:
        hits = hcl_common._registry_matches("hcl", "SimwareClient.exe")
        for h in hits:
            if os.path.isfile(h):
                exe = h
                break
    except Exception:
        pass
    # 2) known install locations on common drives (direct stat, no walk)
    if not exe:
        candidates = []
        for drive in ("C:", "D:", "E:", "F:", "G:", "H:"):
            for rel in ("h3c\\HCL\\SimwareClient.exe", "HCL\\SimwareClient.exe",
                        "Program Files\\HCL\\SimwareClient.exe",
                        "Program Files (x86)\\HCL\\SimwareClient.exe"):
                candidates.append(os.path.join(drive + "\\", rel))
        user = os.environ.get("USERPROFILE", "")
        if user:
            candidates.append(os.path.join(user, "HCL", "SimwareClient.exe"))
        for c in candidates:
            if os.path.isfile(c):
                exe = c
                break
    # 3) projects dir: sibling/nearby of exe + standard location
    projects_dir = None
    user = os.environ.get("USERPROFILE", "")
    proj_candidates = []
    if exe:
        base = os.path.dirname(exe)
        proj_candidates += [os.path.join(os.path.dirname(base), "HCL", "Projects"),
                            os.path.join(base, "Projects")]
    if user:
        proj_candidates.append(os.path.join(user, "HCL", "Projects"))
    for c in proj_candidates:
        if os.path.isdir(c):
            projects_dir = c
            break
    return exe, projects_dir


def discover_all_slow():
    """Fallback: full discovery (slow). Only used when fast discovery fails."""
    d = hcl_common.discover_all()
    return d.get("hcl_client"), d.get("projects_dir")


def global_roots(projects_dir, extra_roots):
    """Roots to scan: primary Projects dir + configured extra + common locations."""
    roots = []
    if projects_dir and os.path.isdir(projects_dir):
        roots.append(projects_dir)
    for r in extra_roots:
        if r and os.path.isdir(r):
            roots.append(r)
    user = os.path.normpath(os.environ.get("USERPROFILE", ""))
    common = [
        os.path.join(user, "Desktop"),
        os.path.join(user, "Documents"),
        os.path.join(user, "Downloads"),
        os.path.join(user, "HCL"),
        hcl_common.norm("D:\\h3c"),
    ]
    for c in common:
        if c and os.path.isdir(c):
            roots.append(c)
    return hcl_common.uniq(roots)


def get_projects(projects_dir, extra_roots=None, max_depth=5):
    """Globally index all .net projects across every root.

    Returns [(display_name, net_path), ...] sorted by name, de-duplicated by
    real path. The primary Projects dir shows a plain name; projects found in
    other roots show their parent folder as a prefix so the user knows where
    each one lives.
    """
    extra_roots = extra_roots or load_extra_roots()
    roots = global_roots(projects_dir, extra_roots)
    primary = hcl_common.norm(projects_dir) if projects_dir else None
    skip = set(hcl_common.SKIP_DIRS)
    hits = []
    for root in roots:
        for dirpath, dirs, files in os.walk(root, topdown=True):
            dirs[:] = [d for d in dirs if d.lower() not in skip]
            rel = os.path.relpath(dirpath, root)
            depth = 0 if rel == "." else len(rel.split(os.sep))
            if depth >= max_depth:
                dirs[:] = []
            for name in files:
                if name.lower().endswith(".net"):
                    full = os.path.join(dirpath, name)
                    norm_full = hcl_common.norm(full)
                    if primary and norm_full.startswith(primary + os.sep):
                        display = os.path.splitext(os.path.relpath(full, primary))[0]
                    else:
                        parent = os.path.basename(os.path.dirname(full))
                        display = "%s / %s" % (parent, os.path.splitext(name)[0])
                    hits.append((display.replace("\\", " / "), full))
            if hits and root != primary and len(hits) > 400:
                break  # safety cap per non-primary root
    seen = set()
    uniq = []
    for display, full in hits:
        key = os.path.normcase(os.path.realpath(full))
        if key in seen:
            continue
        seen.add(key)
        uniq.append((display, full))
    uniq.sort(key=lambda item: item[0].lower())
    return uniq


def launch_project(exe, net, dry_run=False):
    """Launch SimwareClient loading net. Returns (ok, message)."""
    if not exe or not os.path.isfile(exe):
        return False, "SimwareClient.exe not found"
    if not net or not os.path.isfile(net):
        return False, ".net file not found: %s" % net
    cmd = hcl_common.build_hcl_command(exe, net, PIPE)
    shown = hcl_common.format_command(cmd)
    if dry_run:
        return True, "[DRY-RUN] would launch:\n%s" % shown
    try:
        flags = 0
        if os.name == "nt":
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | \
                    getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        proc = subprocess.Popen(cmd, cwd=os.path.dirname(exe), shell=False,
                                creationflags=flags)
        return True, "Launched PID=%s\n%s" % (proc.pid, shown)
    except Exception as exc:
        return False, "Launch failed: %s: %s" % (type(exc).__name__, exc)


def is_running():
    """Check whether SimwareClient.exe process exists (best effort)."""
    try:
        # 中文 Windows 的 tasklist 输出是 GBK，必须手动解码，不能用 text=True(UTF-8)
        proc = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq SimwareClient.exe"],
            capture_output=True, timeout=6,
        )
        out = (proc.stdout or b"").decode("gbk", "ignore")
        return "SimwareClient.exe" in out
    except Exception:
        return False


def get_sysinfo():
    """Collect live host system info using the Python standard library only.

    No psutil dependency: CPU via GetSystemTimes (two samples), memory via
    GlobalMemoryStatusEx, disk via shutil, uptime via GetTickCount64.
    Returns a plain dict; safe to call from the HTTP handler thread.
    """
    import platform
    import shutil
    import time as _t
    d = {}
    d["host"] = socket.gethostname()
    d["os"] = platform.system() + " " + platform.release()
    d["osver"] = platform.version()
    d["arch"] = platform.machine()
    d["cpu_count"] = os.cpu_count() or 0
    try:
        d["ip"] = socket.gethostbyname(socket.gethostname())
    except Exception:
        d["ip"] = "127.0.0.1"
    try:
        u = shutil.disk_usage("C:\\")
        d["disk_pct"] = int(round(u.used * 100.0 / u.total))
        d["disk_used"] = round(u.used / (1024.0 ** 3), 1)
        d["disk_total"] = round(u.total / (1024.0 ** 3), 1)
    except Exception:
        d["disk_pct"] = d["disk_used"] = d["disk_total"] = 0
    if os.name == "nt":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            d["mem_pct"] = int(m.dwMemoryLoad)
            d["mem_total"] = round(m.ullTotalPhys / (1024.0 ** 3), 1)
            d["mem_used"] = round((m.ullTotalPhys - m.ullAvailPhys) / (1024.0 ** 3), 1)
            d["uptime"] = int(ctypes.windll.kernel32.GetTickCount64() // 1000)
        except Exception:
            d["mem_pct"] = d["mem_total"] = d["mem_used"] = d["uptime"] = 0
        try:
            import ctypes

            class FILETIME(ctypes.Structure):
                _fields_ = [("lo", ctypes.c_ulong), ("hi", ctypes.c_ulong)]

            def ft(x):
                return (x.hi << 32) | x.lo

            def sample():
                i, k, u = FILETIME(), FILETIME(), FILETIME()
                ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i),
                                                      ctypes.byref(k), ctypes.byref(u))
                return ft(i), ft(k) + ft(u)

            a_idle, a_tot = sample()
            _t.sleep(0.12)
            b_idle, b_tot = sample()
            dt = b_tot - a_tot
            d["cpu_pct"] = int(round(max(0, min(100, (dt - (b_idle - a_idle)) * 100.0 / dt)))) \
                if dt > 0 else 0
        except Exception:
            d["cpu_pct"] = 0
        # 额外性能指标：进程数 / 句柄数 / TCP 连接 / 磁盘空闲
        try:
            import subprocess as _sp
            tl = _sp.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True,
                         timeout=4).stdout.decode("gbk", "ignore") or ""
            d["proc_count"] = max(0, len([x for x in tl.splitlines() if x.strip()]) - 1)
        except Exception:
            d["proc_count"] = 0
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.GetCurrentProcess()
            k32.GetProcessHandleCount.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
            k32.GetProcessHandleCount.restype = ctypes.c_int
            hc = ctypes.c_ulong()
            if k32.GetProcessHandleCount(h, ctypes.byref(hc)):
                d["handle_count"] = int(hc.value)
            else:
                d["handle_count"] = 0
        except Exception:
            d["handle_count"] = 0
        try:
            import subprocess as _sp
            ns = _sp.run(["netstat", "-ano", "-p", "TCP"], capture_output=True,
                         timeout=4).stdout.decode("gbk", "ignore") or ""
            d["tcp_count"] = len([x for x in ns.splitlines()
                                  if "ESTABLISHED" in x.upper()])
        except Exception:
            d["tcp_count"] = 0
        try:
            import shutil as _sh
            u = _sh.disk_usage("C:\\")
            d["disk_free"] = round(u.free / (1024.0 ** 3), 1)
        except Exception:
            d["disk_free"] = 0
    else:
        d["mem_pct"] = d["mem_total"] = d["mem_used"] = d["uptime"] = d["cpu_pct"] = 0
        d["proc_count"] = d["handle_count"] = d["tcp_count"] = d["disk_free"] = 0
    return d


def pick_port(start=18765, tries=60):
    for port in range(start, start + tries):
        s = socket.socket()
        s.settimeout(0.15)
        try:
            s.connect(("127.0.0.1", port))
            s.close()
            continue  # in use
        except OSError:
            s.close()
            return port
    return start


def render_page(projects, projects_dir, exe, running, dry_run, extra_roots=None,
                roots_count=1):
    extra_roots = extra_roots or []
    cards = []
    for idx, (display, net) in enumerate(projects):
        mtime = ""
        try:
            import datetime
            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(net)) \
                            .strftime("%Y-%m-%d %H:%M")
        except Exception:
            pass
        # display 形如 "父目录 / 工程名"：拆开，主标题只显示工程名并单行省略，
        # 避免长哈希名折成两行显得杂乱（title 属性保留完整串供悬浮查看）。
        if " / " in display:
            parent, name = display.rsplit(" / ", 1)
        else:
            parent, name = "", display
        # data-search 只用于前端过滤：工程名 + 父目录 + 完整路径，全部转小写。
        # 百分号必须翻倍，避免被外层 % 格式化当成占位符。
        search_key = html.escape((display + " " + net).lower(), quote=True) \
                         .replace("%", "%%")
        cards.append(
            '<div class="card" data-search="%s">'
            '<span class="frame"></span>'
            '<span class="cnum">%02d</span>'
            '<div class="card-head"><span class="badge">%02d</span><span class="ftype">.NET PROJECT</span></div>'
            '<div class="cname" title="%s">%s</div>'
            '<div class="csub" title="%s">%s</div>'
            '<div class="cpath" title="%s">%s</div>'
            '<div class="cmeta">更新于 %s</div>'
            '<button class="open" onclick="openProject(%d)">打开工程 <span class="arrow">&#8594;</span></button>'
            '</div>' % (search_key, idx + 1, idx + 1,
                        html.escape(display), html.escape(name),
                        html.escape(parent), html.escape(parent),
                        html.escape(net), html.escape(net),
                        html.escape(mtime), idx)
        )
    body = "\n".join(cards) if cards else \
        '<div class="empty">未找到任何 .net 工程，请检查搜索路径设置。</div>'
    status = ("运行中" if running.get("value") else "未运行")
    status_cls = "ok" if running.get("value") else "off"
    banner = ""
    if dry_run:
        banner = '<div class="banner">测试模式（--dry-run）：点打开只显示命令，不真正启动。</div>'
    root_items = "".join(
        '<li>%s <button class="rm" onclick="removeRoot(%d)">移除</button></li>' %
        (html.escape(r), i) for i, r in enumerate(extra_roots)
    ) or '<li class="muted">（未添加，默认已自动扫描桌面/文档/下载/HCL/各盘符）</li>'
    roots_panel = """
 <div class="roots">
   <div class="roots-title">全局项目索引 <span class="cnt">已扫描 %d 个路径 · 找到 %d 个工程</span></div>
   <div class="roots-sub">默认自动扫描主工程目录、桌面、文档、下载、HCL 目录及各磁盘根目录。若你的项目在其他位置，添加到下面（永久保存）：</div>
   <ul class="rootlist">%s</ul>
   <div class="addroot"><input id="newroot" type="text" placeholder="粘贴文件夹完整路径，例如 D:\\我的实验\\拓扑">
     <button class="btn" onclick="addRoot()">添加路径</button></div>
 </div>""" % (roots_count, len(projects), root_items)
    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>HCL 工程启动器</title>
<style>
 *{box-sizing:border-box}
 :root{--cy:#38e0f5;--cy2:#0891b2;--mg:#7dd3fc;--pu:#1e40af;--bd:rgba(56,189,248,.18);--bg:#040914;--panel:rgba(10,22,48,.66);--txt:#e6f1fb;--mut:#64809f}
 body{font-family:"Microsoft YaHei",Segoe UI,sans-serif;color:var(--txt);margin:0;padding:30px 28px 52px;min-height:100vh;
   background-color:var(--bg);
   background-image:radial-gradient(ellipse 80%% 55%% at 50%% -10%%,rgba(37,99,235,.28),transparent 70%%),
                    linear-gradient(rgba(56,189,248,.045) 1px,transparent 1px),
                    linear-gradient(90deg,rgba(56,189,248,.045) 1px,transparent 1px);
   background-size:100%% 100%%,40px 40px,40px 40px;background-attachment:fixed}
 .wrap{max-width:1060px;margin:0 auto}
 .hero{position:relative;background:linear-gradient(135deg,rgba(8,20,48,.92),rgba(12,32,70,.72));border:1px solid var(--bd);border-radius:4px;padding:26px 30px;margin-bottom:18px;overflow:hidden;
   box-shadow:0 0 34px rgba(34,211,238,.08),inset 0 0 46px rgba(37,99,235,.07)}
 .hero:before,.hero:after{content:"";position:absolute;width:26px;height:26px}
 .hero:before{left:0;top:0;border-left:2px solid var(--cy);border-top:2px solid var(--cy)}
 .hero:after{right:0;bottom:0;border-right:2px solid var(--cy);border-bottom:2px solid var(--cy)}
 .heroscan{position:absolute;left:0;right:0;top:0;height:2px;background:linear-gradient(90deg,transparent,var(--cy),transparent);opacity:.45;animation:scan 5s linear infinite}
 @keyframes scan{0%%{top:0}100%%{top:100%%}}
 .hero h1{font-size:27px;margin:0 0 10px;font-weight:800;letter-spacing:3px;color:#f0f9ff;text-shadow:0 0 22px rgba(56,224,245,.6);position:relative;z-index:1}
 .hero h1:before{content:"";display:inline-block;width:5px;height:22px;background:var(--cy);box-shadow:0 0 12px var(--cy);margin-right:12px;vertical-align:-3px}
 .glitch{position:relative;display:inline-block}
 .glitch:before,.glitch:after{content:attr(data-text);position:absolute;left:0;top:0;width:100%%;overflow:hidden;pointer-events:none;opacity:.85}
 .glitch:before{color:#60a5fa;clip-path:inset(0 0 62%% 0);animation:gl1 2.6s infinite steps(2,end)}
 .glitch:after{color:#0ff;clip-path:inset(58%% 0 0 0);animation:gl2 3.1s infinite steps(2,end)}
 @keyframes gl1{0%%,92%%,100%%{transform:translate(0,0);opacity:0}93%%{transform:translate(-2px,-1px);opacity:.85}95%%{transform:translate(2px,1px)}97%%{transform:translate(-1px,0)}}
 @keyframes gl2{0%%,90%%,100%%{transform:translate(0,0);opacity:0}91%%{transform:translate(2px,1px);opacity:.8}94%%{transform:translate(-2px,-1px)}96%%{transform:translate(1px,1px)}}
 .hero .sub{color:#7ba7cc;font-size:12.5px;margin:0;word-break:break-all;position:relative;z-index:1;font-family:Consolas,monospace}
 .hero .hero-stats{display:flex;gap:36px;margin-top:20px;position:relative;z-index:1}
 .hero .stat b{display:block;font-size:30px;font-weight:700;color:var(--cy);line-height:1.1;text-shadow:0 0 16px rgba(34,211,238,.5);font-family:Consolas,monospace}
 .hero .stat span{font-size:11px;color:#6f90b3;letter-spacing:1px}
 .hero .author{position:absolute;right:30px;bottom:24px;text-align:right;z-index:1;pointer-events:none;font-family:Consolas,monospace}
 .hero .author .lbl{display:block;font-size:9px;color:#5c7a9c;letter-spacing:1.6px;margin-bottom:4px}
 .hero .author .name{display:block;font-size:14px;font-weight:700;color:#7dd3fc;letter-spacing:2px;text-shadow:0 0 12px rgba(125,211,252,.5)}
 .hero .author .name:before{content:"";display:inline-block;width:4px;height:12px;background:var(--cy);box-shadow:0 0 8px var(--cy);margin-right:8px;vertical-align:-1px}
 .topbar{display:flex;align-items:center;gap:12px;background:var(--panel);border:1px solid var(--bd);border-radius:4px;padding:13px 18px;margin-bottom:18px}
 .dot{width:9px;height:9px;border-radius:50%%;display:inline-block;margin-right:8px}
 .ok .dot{background:#22c55e;box-shadow:0 0 10px #22c55e}
 .off .dot{background:#475569}
 .ok{color:#4ade80}.off{color:#7a8ba3}
 .topbar .state{font-weight:600;font-size:13px;font-family:Consolas,monospace}
 .topbar .sp{flex:1}
 button{font-family:inherit;cursor:pointer;border-radius:3px;padding:9px 15px;font-size:13px;transition:all .18s ease}
 button:active{transform:translateY(1px)}
 .btn{background:rgba(15,30,60,.7);border:1px solid var(--bd);color:#93c5fd}
 .btn:hover{border-color:var(--cy);color:var(--cy);box-shadow:0 0 12px rgba(34,211,238,.2)}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(204px,1fr));gap:13px}
 .card{background:linear-gradient(160deg,rgba(16,32,64,.86),rgba(8,18,40,.9));border:1px solid var(--bd);border-radius:5px;padding:13px 14px 14px;position:relative;overflow:hidden;
   transition:transform .22s cubic-bezier(.2,.8,.2,1),box-shadow .22s ease,border-color .22s ease;backdrop-filter:blur(8px)}
 /* 内侧四周彩色渐变边框：默认隐藏，hover 时浮现（mask 挖空只保留 1px 边） */
 .frame{position:absolute;inset:4px;border-radius:4px;padding:1px;pointer-events:none;z-index:3;opacity:0;
   background:linear-gradient(135deg,#22d3ee 0%%,#38bdf8 35%%,#60a5fa 70%%,#7dd3fc 100%%);
   -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;
   transition:opacity .25s ease}
 .card:hover .frame{opacity:1;filter:drop-shadow(0 0 6px rgba(34,211,238,.85))}
 .card:before{content:"";position:absolute;left:0;top:0;height:2px;width:100%%;background:linear-gradient(90deg,var(--cy),rgba(37,99,235,.5),transparent);opacity:.55;transition:opacity .22s ease}
 .card:after{content:"";position:absolute;right:-1px;bottom:-1px;width:14px;height:14px;border-right:1px solid var(--cy);border-bottom:1px solid var(--cy);opacity:.25;transition:opacity .22s ease}
 .card:hover{transform:translateY(-6px);border-color:rgba(125,211,252,.55);box-shadow:0 16px 40px rgba(2,8,24,.55),0 0 26px rgba(34,211,238,.18),0 0 34px rgba(125,211,252,.1),inset 0 0 30px rgba(34,211,238,.04)}
 .card:hover:before{opacity:1;background:linear-gradient(90deg,var(--cy),var(--mg),transparent)}.card:hover:after{opacity:.9;border-color:var(--mg)}
 .cnum{position:absolute;right:9px;top:8px;font-family:Consolas,monospace;font-size:34px;font-weight:700;line-height:1;color:rgba(56,189,248,.07);letter-spacing:-2px;user-select:none;pointer-events:none}
 .card-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:7px;position:relative;z-index:1}
 .badge{display:inline-flex;align-items:center;justify-content:center;min-width:25px;height:20px;padding:0 6px;background:rgba(34,211,238,.12);border:1px solid rgba(34,211,238,.45);color:var(--cy);border-radius:3px;font-family:Consolas,monospace;font-size:10px;font-weight:700;box-shadow:0 0 12px rgba(34,211,238,.1)}
 .ftype{font-size:8px;color:#5c7a9c;font-weight:600;letter-spacing:1px;font-family:Consolas,monospace}
 .cname{font-size:14px;font-weight:700;margin-bottom:3px;color:#f0f9ff;letter-spacing:.3px;position:relative;z-index:1;
   white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .csub{font-size:10px;color:var(--cy);opacity:.72;margin-bottom:7px;font-family:Consolas,monospace;
   white-space:nowrap;overflow:hidden;text-overflow:ellipsis;position:relative;z-index:1}
 .cpath{font-size:9px;color:#6886a8;background:rgba(2,8,24,.6);border:1px solid rgba(56,189,248,.1);border-radius:3px;padding:4px 7px;font-family:Consolas,monospace;
   white-space:nowrap;overflow:hidden;text-overflow:ellipsis;position:relative;z-index:1}
 .cmeta{font-size:9.5px;color:#5c7a9c;margin:7px 0 9px;font-family:Consolas,monospace;display:flex;align-items:center;gap:6px}
 .cmeta:before{content:"";width:4px;height:4px;border-radius:50%%;background:var(--cy);box-shadow:0 0 7px var(--cy)}
 .open{background:linear-gradient(100deg,rgba(34,211,238,.18),rgba(37,99,235,.14));border:1px solid rgba(34,211,238,.5);color:#a5f3fc;width:100%%;padding:6px 8px;font-size:11px;font-weight:600;letter-spacing:.8px;position:relative;z-index:1;overflow:hidden}
 .open:after{content:"";position:absolute;top:0;left:-60%%;width:40%%;height:100%%;background:linear-gradient(90deg,transparent,rgba(255,255,255,.18),transparent);transform:skewX(-20deg);transition:left .5s ease}
 .open:hover{background:linear-gradient(100deg,rgba(34,211,238,.32),rgba(37,99,235,.26));color:#fff;box-shadow:0 0 20px rgba(34,211,238,.3)}
 .open:hover:after{left:120%%}
 .open .arrow{font-size:14px;margin-left:5px;vertical-align:-1px}
 .empty{background:var(--panel);border:1px dashed var(--bd);border-radius:4px;padding:44px;text-align:center;color:#6886a8}
 .banner{background:rgba(251,191,36,.08);border:1px solid rgba(251,191,36,.4);color:#fcd34d;padding:11px 15px;border-radius:4px;margin-bottom:18px;font-size:13px}
 #toast{position:fixed;left:50%%;bottom:30px;transform:translateX(-50%%);background:rgba(6,16,38,.96);border:1px solid var(--cy);color:#a5f3fc;padding:12px 20px;border-radius:4px;font-size:13px;
        display:none;max-width:80%%;white-space:pre-wrap;box-shadow:0 0 26px rgba(34,211,238,.25);z-index:50;font-family:Consolas,monospace}
 .note{font-size:12px;color:#5c7a9c;margin-top:22px;line-height:1.7;text-align:center}
 .roots{background:var(--panel);border:1px solid var(--bd);border-radius:4px;padding:16px 18px;margin-bottom:18px}
 .roots-title{font-size:14px;font-weight:650;margin-bottom:6px;color:#e0f2fe;letter-spacing:.5px}
 .roots-title:before{content:"▸ ";color:var(--cy)}
 .roots-title .cnt{font-size:11px;color:#6f90b3;font-weight:400;margin-left:8px;background:rgba(34,211,238,.08);border:1px solid rgba(34,211,238,.18);padding:2px 9px;border-radius:20px;font-family:Consolas,monospace}
 .roots-sub{font-size:11px;color:#6886a8;line-height:1.6;margin-bottom:10px}
 .rootlist{margin:0 0 12px;padding-left:18px;font-size:12px;color:#93c5fd;line-height:1.9;font-family:Consolas,monospace}
 .rootlist .muted{color:#5c7a9c}
 .rm{background:rgba(239,68,68,.12);border:1px solid rgba(239,68,68,.3);color:#f87171;font-size:11px;padding:2px 8px;margin-left:5px}
 .rm:hover{background:rgba(239,68,68,.24)}
 .addroot{display:flex;gap:8px}
 .addroot input{flex:1;background:rgba(2,8,24,.6);border:1px solid var(--bd);border-radius:3px;padding:9px 12px;font-size:13px;font-family:Consolas,monospace;color:var(--txt);outline:none;transition:all .18s ease}
 .addroot input:focus{border-color:var(--cy);box-shadow:0 0 0 3px rgba(34,211,238,.12)}
 .addroot input::placeholder{color:#4a6484}
 /* --- 项目搜索栏：按工程名/路径字母实时过滤 --- */
 .searchbar{display:flex;align-items:center;gap:12px;background:var(--panel);border:1px solid var(--bd);border-radius:4px;padding:11px 15px;margin-bottom:18px;position:relative;overflow:hidden;transition:border-color .2s ease,box-shadow .2s ease}
 .searchbar:before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--cy);box-shadow:0 0 10px var(--cy);opacity:.6}
 .searchbar:focus-within{border-color:rgba(56,224,245,.6);box-shadow:0 0 22px rgba(34,211,238,.15),inset 0 0 20px rgba(34,211,238,.04)}
 .searchbar .sico{font-family:Consolas,monospace;font-size:17px;font-weight:700;color:var(--cy);line-height:1;text-shadow:0 0 10px var(--cy)}
 .searchbar input{flex:1;min-width:0;background:none;border:0;outline:0;color:#e0f4ff;font-family:Consolas,monospace;font-size:13px;letter-spacing:.4px}
 .searchbar input::placeholder{color:#4a6484}
 .searchbar .scnt{font-family:Consolas,monospace;font-size:11px;color:var(--cy);border:1px solid rgba(34,211,238,.25);background:rgba(34,211,238,.07);padding:4px 10px;border-radius:20px;white-space:nowrap}
 .searchbar .sclr{background:rgba(34,211,238,.08);border:1px solid var(--bd);color:#7ba7cc;font-size:11px;padding:5px 12px;flex:none}
 .searchbar .sclr:hover{color:var(--cy);border-color:var(--cy)}
 .noresult{display:none;background:var(--panel);border:1px dashed var(--bd);border-radius:4px;padding:32px;text-align:center;color:#6886a8;font-family:Consolas,monospace;font-size:12px;letter-spacing:1px;margin-top:2px}
 /* --- 科技大屏屏幕级装饰：填充两侧留白 --- */
 .bgdeco{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden}
 .rail{position:absolute;top:0;bottom:0;width:42px;border-left:1px solid rgba(56,189,248,.10);border-right:1px solid rgba(56,189,248,.10)}
 .rail.l{left:0}.rail.r{right:0}
 .rail:before{content:"";position:absolute;inset:0;background:repeating-linear-gradient(180deg,transparent 0 22px,rgba(56,189,248,.13) 22px 24px);mask-image:linear-gradient(180deg,transparent,#000 12%%,#000 88%%,transparent)}
 .rail .tick{position:absolute;left:8px;right:8px;height:2px;background:var(--cy);opacity:.35;box-shadow:0 0 8px var(--cy)}
 .rail .t1{top:18%%}.rail .t2{top:50%%}.rail .t3{top:82%%}
 .watermark{position:absolute;left:50%%;top:44%%;transform:translate(-50%%,-50%%);font-family:Consolas,monospace;font-size:clamp(120px,20vw,320px);font-weight:700;letter-spacing:24px;
   color:rgba(56,189,248,.035);white-space:nowrap;user-select:none}
 .glow{position:absolute;border-radius:50%%;filter:blur(80px);opacity:.5}
 .glow.a{width:520px;height:520px;left:-180px;top:8%%;background:rgba(8,145,178,.18)}
 .glow.b{width:560px;height:560px;right:-200px;bottom:2%%;background:rgba(37,99,235,.18)}
 .cross{position:absolute;width:22px;height:22px;opacity:.22}
 .cross:before,.cross:after{content:"";position:absolute;background:var(--cy)}
 .cross:before{left:50%%;top:0;width:1px;height:100%%}
 .cross:after{top:50%%;left:0;height:1px;width:100%%}
 .cross.c1{left:6%%;top:14%%}.cross.c2{right:7%%;top:22%%}.cross.c3{left:9%%;bottom:18%%}.cross.c4{right:8%%;bottom:12%%}
 .scanline{position:absolute;left:0;right:0;height:1px;background:linear-gradient(90deg,transparent,rgba(34,211,238,.25),transparent);animation:vscan 9s linear infinite}
 @keyframes vscan{0%%{top:0}100%%{top:100%%}}
 .corner{position:fixed;width:38px;height:38px;z-index:1;pointer-events:none}
 .corner.tl{left:14px;top:14px;border-left:2px solid var(--cy);border-top:2px solid var(--cy)}
 .corner.tr{right:14px;top:14px;border-right:2px solid var(--cy);border-top:2px solid var(--cy)}
 .corner.bl{left:14px;bottom:14px;border-left:2px solid var(--cy);border-bottom:2px solid var(--cy)}
 .corner.br{right:14px;bottom:14px;border-right:2px solid var(--cy);border-bottom:2px solid var(--cy)}
 .wrap{position:relative;z-index:2}
 /* --- 侧边数据刻度栏：进一步填充两侧空白 --- */
 .side-data{position:absolute;top:12%%;bottom:12%%;width:74px;display:flex;flex-direction:column;justify-content:space-around;opacity:.55}
 .side-data.l{left:50px}.side-data.r{right:50px}
 .side-data .row{display:flex;align-items:center;gap:6px}
 .side-data.r .row{flex-direction:row-reverse}
 .side-data .num{font-family:Consolas,monospace;font-size:9px;color:var(--cy);opacity:.75;min-width:22px}
 .side-data .bar{height:2px;background:var(--cy);box-shadow:0 0 7px var(--cy);opacity:.5}
 .side-data .b1{width:12px}.side-data .b2{width:22px}.side-data .b3{width:17px}.side-data .b4{width:30px}
 .side-label{position:absolute;writing-mode:vertical-rl;font-family:Consolas,monospace;font-size:9px;letter-spacing:3px;color:var(--cy);opacity:.3;text-transform:uppercase}
 .side-label.l{left:14px;top:30%%}.side-label.r{right:14px;top:34%%;transform:rotate(180deg)}
 /* --- 几何六瓣梅花点缀（淡色，科技风） --- */
 .plum{position:absolute;width:30px;height:30px;opacity:.16}
 .plum i{position:absolute;left:50%%;top:50%%;width:6px;height:11px;margin:-11px 0 0 -3px;background:var(--cy);border-radius:50%% 50%% 45%% 45%%;transform-origin:50%% 100%%;box-shadow:0 0 6px rgba(34,211,238,.4)}
 .plum i:nth-child(1){transform:rotate(0deg)}
 .plum i:nth-child(2){transform:rotate(60deg)}
 .plum i:nth-child(3){transform:rotate(120deg)}
 .plum i:nth-child(4){transform:rotate(180deg)}
 .plum i:nth-child(5){transform:rotate(240deg)}
 .plum i:nth-child(6){transform:rotate(300deg)}
 .plum b{position:absolute;left:50%%;top:50%%;width:5px;height:5px;margin:-2.5px 0 0 -2.5px;border-radius:50%%;background:#a5f3fc}
 .plum.p1{left:6%%;top:36%%}.plum.p2{right:7%%;top:46%%;transform:scale(.8)}
 .plum.p3{left:8%%;bottom:30%%;transform:scale(.65)}.plum.p4{right:5%%;bottom:26%%}
 /* --- 科幻强化：数字流 / 雷达 / CRT 扫描线 --- */
 .radar{position:absolute;width:360px;height:360px;right:4%%;top:8%%;border-radius:50%%;
   border:1px solid rgba(56,189,248,.14);opacity:.34;
   background:repeating-radial-gradient(circle,transparent 0 42px,rgba(56,189,248,.12) 42px 43px)}
 .radar:before{content:"";position:absolute;inset:0;border-radius:50%%;border-left:1px solid rgba(56,189,248,.25);border-top:1px solid rgba(56,189,248,.25)}
 .radar:after{content:"";position:absolute;left:50%%;top:50%%;width:50%%;height:1px;transform-origin:left center;
   background:linear-gradient(90deg,rgba(56,224,245,.75),transparent);animation:radar 4s linear infinite}
 @keyframes radar{0%%{transform:rotate(0)}100%%{transform:rotate(360deg)}}
 .crt{position:fixed;inset:0;z-index:9;pointer-events:none;opacity:.35;
   background:repeating-linear-gradient(180deg,rgba(0,0,0,0) 0 2px,rgba(0,0,0,.16) 2px 3px)}
 .crt:after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at center,transparent 55%%,rgba(0,0,0,.35) 100%%)}
 .clock-stat b{color:var(--mg);text-shadow:0 0 16px rgba(125,211,252,.6)}
 /* --- 两侧科技信息面板 + 连线（错落布局，大小不一） --- */
 .board{display:grid;grid-template-columns:236px minmax(0,1fr) 236px;gap:16px;align-items:start;position:relative;z-index:2;max-width:1420px;margin:0 auto}
 .side{display:flex;flex-direction:column;gap:0}
 /* 左侧：三块面板宽度/缩进各不同，形成错落 */
 .side.left .tpanel:nth-child(1){width:100%%}
 .side.left .tpanel:nth-child(3){width:88%%;margin-left:auto}
 .side.left .tpanel:nth-child(5){width:94%%;margin-left:6px}
 /* 右侧镜像错落 */
 .side.right .tpanel:nth-child(1){width:88%%;margin-left:auto}
 .side.right .tpanel:nth-child(3){width:100%%}
 .side.right .tpanel:nth-child(5){width:92%%;margin-left:8px}
 .tpanel{position:relative;background:linear-gradient(150deg,rgba(12,28,58,.9),rgba(6,15,36,.92));border:1px solid rgba(56,189,248,.24);border-radius:4px;padding:13px 14px;
   box-shadow:inset 0 0 24px rgba(37,99,235,.08),0 4px 18px rgba(2,8,24,.45);backdrop-filter:blur(7px)}
 .tpanel:before,.tpanel:after{content:"";position:absolute;width:12px;height:12px}
 .tpanel:before{left:-1px;top:-1px;border-left:2px solid var(--cy);border-top:2px solid var(--cy)}
 .tpanel:after{right:-1px;bottom:-1px;border-right:2px solid var(--mg);border-bottom:2px solid var(--mg)}
 .tp-h{display:flex;align-items:center;gap:7px;font-family:"Segoe UI",Consolas,monospace;font-size:10.5px;font-weight:700;letter-spacing:1.6px;color:var(--cy);margin-bottom:11px;text-transform:uppercase}
 .tp-h i{width:6px;height:6px;border-radius:50%%;background:var(--cy);box-shadow:0 0 8px var(--cy);animation:tpblink 1.6s ease-in-out infinite;flex:none}
 .tp-h .cn{color:var(--mut);font-size:9px;letter-spacing:0;margin-left:auto;font-family:"Microsoft YaHei",sans-serif}
 .tp-h.mg{color:var(--mg)}.tp-h.mg i{background:var(--mg);box-shadow:0 0 8px var(--mg)}
 @keyframes tpblink{0%%,100%%{opacity:.35}50%%{opacity:1}}
 .tp-row{display:flex;justify-content:space-between;align-items:center;font-family:"Segoe UI",Consolas,monospace;font-size:11px;margin:7px 0;gap:8px}
 .tp-row .k{color:#5f7fa2;white-space:nowrap;font-size:10px;letter-spacing:.3px}
 .tp-row .v{color:#e0f4ff;text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:64%%;font-weight:600;letter-spacing:.3px}
 .tp-row .v.hi{color:var(--cy);text-shadow:0 0 8px rgba(56,224,245,.35)}
 .tp-row .v.mg{color:var(--mg);text-shadow:0 0 8px rgba(125,211,252,.35)}
 .tp-bar{height:4px;background:rgba(56,189,248,.12);border-radius:2px;margin:3px 0 9px;overflow:hidden}
 .tp-bar i{display:block;height:100%%;width:0;background:linear-gradient(90deg,var(--cy2),var(--cy));box-shadow:0 0 9px var(--cy);transition:width .5s ease}
 .tp-bar.mg i{background:linear-gradient(90deg,#0369a1,var(--mg));box-shadow:0 0 9px var(--mg)}
 .tp-link{height:34px;position:relative}
 .tp-link:before{content:"";position:absolute;left:50%%;top:0;bottom:0;width:1px;background:linear-gradient(180deg,rgba(56,224,245,.15),rgba(56,224,245,.6),rgba(125,211,252,.6),rgba(125,211,252,.1))}
 .tp-link .pulse{position:absolute;left:50%%;width:6px;height:6px;margin-left:-3px;border-radius:50%%;background:#fff;box-shadow:0 0 12px 3px var(--cy);animation:tpflow 2.2s linear infinite}
 @keyframes tpflow{0%%{top:-2%%;opacity:0}10%%{opacity:1}90%%{opacity:1}100%%{top:100%%;opacity:0}}
 .tp-link .diamond{position:absolute;left:50%%;top:50%%;width:7px;height:7px;margin:-3.5px 0 0 -3.5px;background:#0a1c3a;border:1px solid var(--cy);transform:rotate(45deg);box-shadow:0 0 8px var(--cy)}
 .board .main-col{min-width:0}
 /* --- 科幻开机启动动画（boot sequence） --- */
 #boot{position:fixed;inset:0;z-index:100;background:#030812;display:flex;flex-direction:column;align-items:center;justify-content:center;
   transition:opacity .7s ease,visibility .7s;overflow:hidden}
 #boot.done{opacity:0;visibility:hidden}
 .boot-grid{position:absolute;inset:0;background-image:linear-gradient(rgba(56,189,248,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(56,189,248,.05) 1px,transparent 1px);
   background-size:36px 36px;mask-image:radial-gradient(circle at 50%% 50%%,#000 18%%,transparent 72%%)}
 .boot-sweep{position:absolute;left:0;right:0;height:2px;background:linear-gradient(90deg,transparent,var(--cy),transparent);box-shadow:0 0 22px var(--cy);opacity:.6;animation:bsweep 2.2s linear infinite}
 @keyframes bsweep{0%%{top:0}100%%{top:100%%}}
 .boot-stage{position:relative;width:170px;height:170px;margin-bottom:26px}
 .boot-ring{position:absolute;border-radius:50%%;border:1px solid rgba(56,224,245,.28)}
 .boot-ring.r1{inset:0;border-top-color:var(--cy);border-right-color:var(--cy);animation:bspin 1.6s linear infinite}
 .boot-ring.r2{inset:16px;border-bottom-color:var(--cy);border-left-color:var(--cy);animation:bspin 2.4s linear infinite reverse}
 .boot-ring.r3{inset:38px;border-style:dashed;border-color:rgba(56,224,245,.22);animation:bspin 7s linear infinite}
 @keyframes bspin{0%%{transform:rotate(0)}100%%{transform:rotate(360deg)}}
 .boot-core{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-family:Consolas,monospace;
   font-size:30px;font-weight:800;letter-spacing:2px;color:#e0f9ff;text-shadow:0 0 20px var(--cy);animation:bpulse 1.1s ease-in-out infinite}
 @keyframes bpulse{0%%,100%%{opacity:.55}50%%{opacity:1}}
 .boot-title{font-family:Consolas,monospace;font-size:14px;letter-spacing:6px;color:var(--cy);margin-bottom:20px;text-shadow:0 0 12px rgba(56,224,245,.6)}
 .boot-log{width:min(420px,80vw);height:96px;font-family:Consolas,monospace;font-size:11px;line-height:1.8;color:#6ee7f5;text-align:left;overflow:hidden}
 .boot-log .ok{color:#4ade80}
 .boot-bar{width:min(420px,80vw);height:4px;background:rgba(56,189,248,.12);border-radius:2px;margin-top:12px;overflow:hidden}
 .boot-bar-fill{height:100%%;width:0;background:linear-gradient(90deg,var(--cy2),var(--cy));box-shadow:0 0 12px var(--cy);transition:width .14s linear}
 .boot-foot{margin-top:10px;font-family:Consolas,monospace;font-size:10px;letter-spacing:2px;color:#3f6384}
 .boot-skip{margin-top:20px;font-size:11px;color:#5c7a9c;cursor:pointer;border:1px solid rgba(56,189,248,.2);padding:5px 16px;border-radius:3px;background:none}
 .boot-skip:hover{color:var(--cy);border-color:var(--cy)}
</style></head><body>
<div class="crt"></div>
<div id="boot">
  <div class="boot-grid"></div><div class="boot-sweep"></div>
  <div class="boot-stage">
    <div class="boot-ring r1"></div><div class="boot-ring r2"></div><div class="boot-ring r3"></div>
    <div class="boot-core">HCL</div>
  </div>
  <div class="boot-title">SYSTEM INITIALIZING</div>
  <div class="boot-log" id="bootLog"></div>
  <div class="boot-bar"><div class="boot-bar-fill" id="bootFill"></div></div>
  <div class="boot-foot">LOADING <span id="bootPct">00%%</span> · HCL CONSOLE v5.10</div>
  <button class="boot-skip" onclick="skipBoot()">跳过动画 SKIP</button>
</div>
<div class="bgdeco">
  <div class="glow a"></div><div class="glow b"></div>
  <div class="radar"></div>
  <div class="watermark">HCL LAB</div>
  <div class="rail l"><span class="tick t1"></span><span class="tick t2"></span><span class="tick t3"></span></div>
  <div class="rail r"><span class="tick t1"></span><span class="tick t2"></span><span class="tick t3"></span></div>
  <span class="cross c1"></span><span class="cross c2"></span><span class="cross c3"></span><span class="cross c4"></span>
  <div class="side-label l">SYSTEM ONLINE</div><div class="side-label r">NODE STATUS</div>
  <div class="side-data l">
    <span class="row"><span class="num">00</span><i class="bar b2"></i></span>
    <span class="row"><span class="num">15</span><i class="bar b4"></i></span>
    <span class="row"><span class="num">30</span><i class="bar b1"></i></span>
    <span class="row"><span class="num">45</span><i class="bar b3"></i></span>
    <span class="row"><span class="num">60</span><i class="bar b2"></i></span>
    <span class="row"><span class="num">75</span><i class="bar b4"></i></span>
    <span class="row"><span class="num">90</span><i class="bar b1"></i></span>
  </div>
  <div class="side-data r">
    <span class="row"><span class="num">A1</span><i class="bar b3"></i></span>
    <span class="row"><span class="num">B2</span><i class="bar b1"></i></span>
    <span class="row"><span class="num">C3</span><i class="bar b4"></i></span>
    <span class="row"><span class="num">D4</span><i class="bar b2"></i></span>
    <span class="row"><span class="num">E5</span><i class="bar b3"></i></span>
    <span class="row"><span class="num">F6</span><i class="bar b1"></i></span>
  </div>
  <div class="plum p1"><i></i><i></i><i></i><i></i><i></i><i></i><b></b></div>
  <div class="plum p2"><i></i><i></i><i></i><i></i><i></i><i></i><b></b></div>
  <div class="plum p3"><i></i><i></i><i></i><i></i><i></i><i></i><b></b></div>
  <div class="plum p4"><i></i><i></i><i></i><i></i><i></i><i></i><b></b></div>
  <div class="scanline"></div>
</div>
<span class="corner tl"></span><span class="corner tr"></span><span class="corner bl"></span><span class="corner br"></span>
<div class="board">
 <!-- 左侧科技信息栏 -->
 <aside class="side left">
  <div class="tpanel">
   <div class="tp-h"><i></i>HOST SYSTEM<span class="cn">主机</span></div>
   <div class="tp-row"><span class="k">HOSTNAME</span><span class="v hi" id="si-host">--</span></div>
   <div class="tp-row"><span class="k">OS</span><span class="v" id="si-os">--</span></div>
   <div class="tp-row"><span class="k">ARCH</span><span class="v" id="si-arch">--</span></div>
   <div class="tp-row"><span class="k">IP ADDR</span><span class="v" id="si-ip">--</span></div>
  </div>
  <div class="tp-link"><span class="diamond"></span><span class="pulse"></span></div>
  <div class="tpanel" style="width:100%%">
   <div class="tp-h mg"><i></i>RESOURCE<span class="cn">资源消耗</span></div>
   <div class="tp-row"><span class="k">CPU LOAD</span><span class="v hi" id="si-cpu">--</span></div>
   <div class="tp-bar"><i id="si-cpu-bar"></i></div>
   <div class="tp-row"><span class="k">MEMORY</span><span class="v mg" id="si-mem">--</span></div>
   <div class="tp-bar mg"><i id="si-mem-bar"></i></div>
   <div class="tp-row"><span class="k">DISK C:</span><span class="v" id="si-disk">--</span></div>
   <div class="tp-bar"><i id="si-disk-bar"></i></div>
   <div class="tp-row"><span class="k">MEM USED</span><span class="v" id="si-memused">--</span></div>
   <div class="tp-row"><span class="k">DISK FREE</span><span class="v" id="si-diskfree">--</span></div>
  </div>
  <div class="tp-link"><span class="diamond"></span><span class="pulse"></span></div>
  <div class="tpanel">
   <div class="tp-h"><i></i>WORKLOAD<span class="cn">负载</span></div>
   <div class="tp-row"><span class="k">PROCESSES</span><span class="v hi" id="si-proc">--</span></div>
   <div class="tp-row"><span class="k">HANDLES</span><span class="v" id="si-handle">--</span></div>
   <div class="tp-row"><span class="k">TCP LINKS</span><span class="v" id="si-tcp">--</span></div>
   <div class="tp-row"><span class="k">THREADS×CPU</span><span class="v" id="si-threads">--</span></div>
   <div class="tp-row"><span class="k">SYS UP</span><span class="v mg" id="si-up">--</span></div>
   <div class="tp-row"><span class="k">OS BUILD</span><span class="v" id="si-osver">--</span></div>
  </div>
 </aside>

 <!-- 中间主内容 -->
 <div class="main-col">
 <div class="hero">
   <div class="heroscan"></div>
   <h1><span class="glitch" data-text="HCL 工程启动器">HCL 工程启动器</span></h1>
   <p class="sub">主工程目录：%s</p>
   <div class="hero-stats">
     <div class="stat"><b>%d</b><span>个工程</span></div>
     <div class="stat"><b>%d</b><span>个索引路径</span></div>
     <div class="stat clock-stat"><b id="clock">--:--:--</b><span>系统时间 / UTC+8</span></div>
   </div>
   <div class="author"><span class="lbl">AUTHOR · GITHUB</span><span class="name">白虬髯</span></div>
 </div>
 %s
 %s
 <div class="topbar">
   <span class="%s state"><span class="dot"></span>SimwareClient：%s</span>
   <span class="sp"></span>
   <button class="btn" onclick="checkStatus()">检测状态</button>
   <button class="btn" onclick="quit()">退出启动器</button>
 </div>
 <div class="searchbar">
   <span class="sico">&gt;_</span>
   <input id="searchInput" type="text" autocomplete="off" spellcheck="false"
          placeholder="SEARCH PROJECTS · 输入工程名/路径字母实时过滤（/ 聚焦，Esc 清空）">
   <span class="scnt" id="searchCnt">全部 -- 个</span>
   <button class="sclr" onclick="clearSearch()">清除</button>
 </div>
 <div class="grid">
%s
 </div>
 <div class="noresult" id="noresult">NO MATCH · 没有匹配的工程，试试其他字母或清空搜索</div>
 <div class="note">点“打开工程”将自动启动模拟器并载入该工程（普通权限）。设备开机仍需你在 HCL 界面手工完成。</div>
 </div>

 <!-- 右侧科技信息栏 -->
 <aside class="side right">
  <div class="tpanel">
   <div class="tp-h"><i></i>HCL ENGINE<span class="cn">模拟器</span></div>
   <div class="tp-row"><span class="k">ENGINE</span><span class="v hi" id="si-hcl">--</span></div>
   <div class="tp-row"><span class="k">PROJECTS</span><span class="v" id="si-proj">--</span></div>
   <div class="tp-row"><span class="k">DRIVER</span><span class="v" id="si-vbox">--</span></div>
  </div>
  <div class="tp-link"><span class="diamond"></span><span class="pulse"></span></div>
  <div class="tpanel">
   <div class="tp-h mg"><i></i>NETWORK<span class="cn">网络</span></div>
   <div class="tp-row"><span class="k">LOOPBACK</span><span class="v hi">127.0.0.1</span></div>
   <div class="tp-row"><span class="k">UI PORT</span><span class="v mg" id="si-port">--</span></div>
   <div class="tp-row"><span class="k">STATUS</span><span class="v" id="si-net">ONLINE</span></div>
  </div>
  <div class="tp-link"><span class="diamond"></span><span class="pulse"></span></div>
  <div class="tpanel">
   <div class="tp-h"><i></i>SESSION<span class="cn">会话</span></div>
   <div class="tp-row"><span class="k">CLOCK</span><span class="v hi" id="si-clock">--:--:--</span></div>
   <div class="tp-row"><span class="k">DATE</span><span class="v" id="si-date">--</span></div>
   <div class="tp-row"><span class="k">POWER-ON</span><span class="v mg">MANUAL</span></div>
  </div>
 </aside>
</div><div id="toast"></div>
<script>
/* --- 实时系统时钟（双面板） --- */
(function(){function pad(n){return(n<10?'0':'')+n;}function tick(){var d=new Date();
  var t=pad(d.getHours())+':'+pad(d.getMinutes())+':'+pad(d.getSeconds());
  ['clock','si-clock'].forEach(function(id){var e=document.getElementById(id);if(e)e.textContent=t;});
  var de=document.getElementById('si-date');if(de)de.textContent=d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
}tick();setInterval(tick,1000);})();
/* --- 工程搜索：按工程名/路径字母实时过滤（空格分隔多关键词 AND） --- */
(function(){
  var inp=document.getElementById('searchInput');
  if(!inp)return;
  var cnt=document.getElementById('searchCnt');
  var nores=document.getElementById('noresult');
  var cards=[].slice.call(document.querySelectorAll('.card'));
  function apply(){
    var q=(inp.value||'').trim().toLowerCase();
    var keys=q?q.split(/\\s+/):[];
    var n=0;
    cards.forEach(function(c){
      var s=c.getAttribute('data-search')||'';
      var ok=keys.every(function(k){return s.indexOf(k)>=0;});
      c.style.display=ok?'':'none';
      if(ok)n++;
    });
    if(nores)nores.style.display=(q&&n===0)?'block':'none';
    if(cnt)cnt.textContent=q?(n+' / '+cards.length+' MATCH'):('全部 '+cards.length+' 个');
    var pe=document.getElementById('si-proj');
    if(pe)pe.textContent=n+' / '+cards.length+' FOUND';
  }
  inp.addEventListener('input',apply);
  inp.addEventListener('keydown',function(e){
    if(e.key==='Escape'){inp.value='';apply();inp.blur();}
  });
  document.addEventListener('keydown',function(e){
    if(e.key==='/'&&document.activeElement!==inp){e.preventDefault();inp.focus();inp.select();}
  });
  window.clearSearch=function(){inp.value='';apply();inp.focus();};
  apply();
})();
/* --- 主机系统信息实时采集（每 3 秒刷新） --- */
(function(){
  function set(id,v){var e=document.getElementById(id);if(e)e.textContent=v;}
  function bar(id,p){var e=document.getElementById(id);if(e)e.style.width=(p||0)+'%%';}
  function fmtUp(s){s=s||0;var d=Math.floor(s/86400),h=Math.floor(s%%86400/3600),m=Math.floor(s%%3600/60);
    return(d?d+'d ':'')+pad2(h)+'h '+pad2(m)+'m';}
  function pad2(n){return(n<10?'0':'')+n;}
  function poll(){
    fetch('/sysinfo').then(function(r){return r.json()}).then(function(d){
      set('si-host',d.host||'--');set('si-os',(d.os||'--').replace('Windows ','Win '));
      set('si-arch',d.arch||'--');set('si-ip',d.ip||'--');
      set('si-cpu',(d.cpu_pct||0)+'%%');bar('si-cpu-bar',d.cpu_pct);
      set('si-mem',(d.mem_pct||0)+'%%');bar('si-mem-bar',d.mem_pct);
      set('si-disk',(d.disk_pct||0)+'%%');bar('si-disk-bar',d.disk_pct);
      set('si-memused',(d.mem_used||0)+' / '+(d.mem_total||0)+' GB');
      set('si-diskfree',(d.disk_free||0)+' GB FREE');
      set('si-proc',(d.proc_count||0)+' PROC');
      set('si-handle',d.handle_count||'--');
      set('si-tcp',(d.tcp_count||0)+' ESTAB');
      set('si-threads',(d.cpu_count||0)+' CORES');
      set('si-up',fmtUp(d.uptime));
      set('si-osver',(d.osver||'--').slice(0,18));
      set('si-hcl',d.hcl_running?'RUNNING':'OFFLINE');
      set('si-port',location.port||'--');
    }).catch(function(){});
  }
  // 静态项：si-proj 由搜索过滤逻辑统一维护（显示当前匹配数）
  set('si-vbox','VBOX 6.0');
  poll();setInterval(poll,3000);
})();
/* --- 科幻开机自检动画（纯视觉，无音效） --- */
(function(){
  var lines=[
    '[  OK  ] BOOTING CORE SYSTEM ........',
    '[  OK  ] LOADING COMWARE MODULES ....',
    '[  OK  ] SCANNING PROJECT INDEX .....',
    '[  OK  ] LINKING HCL CONTROLLER .....',
    '[ READY ] SYSTEM ONLINE .............'
  ];
  var log=document.getElementById('bootLog'),fill=document.getElementById('bootFill'),pct=document.getElementById('bootPct');
  var i=0,done=false;
  function finish(){if(done)return;done=true;document.getElementById('boot').classList.add('done');}
  window.skipBoot=finish;
  function step(){
    if(done)return;
    if(i<lines.length){
      var d=document.createElement('div');d.textContent=lines[i];
      if(i===lines.length-1)d.className='ok';
      log.appendChild(d);
      var p=Math.round((i+1)/lines.length*100);
      fill.style.width=p+'%%';pct.textContent=(p<10?'0':'')+p+'%%';
      i++;setTimeout(step,340);
    }else{setTimeout(finish,420);}
  }
  setTimeout(step,260);
})();
function toast(msg){var t=document.getElementById('toast');t.textContent=msg;t.style.display='block';
  clearTimeout(window._tt);window._tt=setTimeout(function(){t.style.display='none'},6000);}
function openProject(idx){fetch('/open?idx='+idx).then(function(r){return r.json()}).then(function(d){toast(d.message);});}
function checkStatus(){fetch('/status').then(function(r){return r.json()}).then(function(d){
  toast('SimwareClient：'+(d.running?'运行中':'未运行'));});}
function addRoot(){var v=document.getElementById('newroot').value.trim();if(!v){toast('请先输入路径');return;}
  fetch('/roots/add?path='+encodeURIComponent(v)).then(function(r){return r.json()}).then(function(d){toast(d.message);location.reload();});}
function removeRoot(i){fetch('/roots/remove?index='+i).then(function(r){return r.json()}).then(function(d){toast(d.message);location.reload();});}
function quit(){fetch('/quit').then(function(){toast('启动器已退出，可关闭此页面。');});}
</script></body></html>""" % (
        html.escape(projects_dir or ""), len(projects), roots_count,
        banner, roots_panel, status_cls, status, body)


def build_handler(exe, projects_dir, dry_run, server_holder):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send(self, data, content_type="text/html; charset=utf-8", code=200):
            raw = data.encode("utf-8") if isinstance(data, str) else data
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                extra = load_extra_roots()
                projects = get_projects(projects_dir, extra)
                roots_count = len(global_roots(projects_dir, extra))
                running = {"value": is_running()}
                self._send(render_page(projects, projects_dir, exe, running, dry_run,
                                       extra, roots_count))
            elif path == "/status":
                self._send('{"running": %s}' % ("true" if is_running() else "false"),
                           "application/json; charset=utf-8")
            elif path == "/sysinfo":
                info = get_sysinfo()
                info["hcl_running"] = is_running()
                self._send(json.dumps(info, ensure_ascii=False),
                           "application/json; charset=utf-8")
            elif path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            elif path in ("/open", "/roots/add", "/roots/remove", "/quit"):
                # Front-end buttons use fetch() with default GET, but these
                # endpoints are implemented in do_POST. Route them through so
                # a real page click works (not only programmatic POST tests).
                self.do_POST()
            else:
                self._send("Not found", "text/plain; charset=utf-8", 404)

        def do_POST(self):
            path = urlparse(self.path).path
            # Drain body if any, so the connection does not hang.
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length:
                    self.rfile.read(length)
            except Exception:
                pass
            if path == "/open":
                qs = parse_qs(urlparse(self.path).query)
                try:
                    idx = int(qs.get("idx", ["-1"])[0])
                except ValueError:
                    idx = -1
                projects = get_projects(projects_dir, load_extra_roots())
                if idx < 0 or idx >= len(projects):
                    ok, msg = False, "Invalid project index: %s" % idx
                else:
                    ok, msg = launch_project(exe, projects[idx][1], dry_run)
                self._send(json.dumps({"ok": ok, "message": msg}, ensure_ascii=False),
                           "application/json; charset=utf-8")
            elif path == "/roots/add":
                qs = parse_qs(urlparse(self.path).query)
                raw = qs.get("path", [""])[0]
                p = hcl_common.norm(unquote(raw))
                if not p or not os.path.isdir(p):
                    self._send(json.dumps({"ok": False, "message": "路径不存在: %s" % p},
                                          ensure_ascii=False), "application/json; charset=utf-8")
                else:
                    roots = load_extra_roots()
                    if p not in roots:
                        roots.append(p)
                    save_extra_roots(roots)
                    self._send(json.dumps({"ok": True, "message": "已添加: %s（重新扫描完成）" % p},
                                          ensure_ascii=False), "application/json; charset=utf-8")
            elif path == "/roots/remove":
                qs = parse_qs(urlparse(self.path).query)
                try:
                    idx = int(qs.get("index", ["-1"])[0])
                except ValueError:
                    idx = -1
                roots = load_extra_roots()
                removed = roots.pop(idx) if 0 <= idx < len(roots) else None
                save_extra_roots(roots)
                self._send(json.dumps({"ok": removed is not None,
                                       "message": "已移除: %s" % removed if removed else "无效的序号"},
                                      ensure_ascii=False), "application/json; charset=utf-8")
            elif path == "/quit":
                self._send('{"ok": true}', "application/json; charset=utf-8")
                srv = server_holder.get("server")
                if srv:
                    threading.Thread(target=srv.shutdown, daemon=True).start()
            else:
                self._send("Not found", "text/plain; charset=utf-8", 404)

    return Handler


def install_shortcut():
    """Create ONE desktop shortcut HCL-Launcher.bat that opens the web UI."""
    exe, projects_dir = discover()
    if not exe:
        print("SimwareClient.exe not found; cannot install launcher.")
        return 2
    # Use the very interpreter running this script: always valid, zero discovery.
    python_exe = sys.executable
    ui_script = os.path.join(HERE, "hcl_launcher_ui.py")
    portable = os.path.join(HERE, "HCL-Launcher.bat")   # skill 内置便携启动器
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    out = os.path.join(desktop, "HCL-Launcher.bat")
    if os.path.isfile(portable):
        # 优先转发到 skill 内的便携 bat：解释器探测/目录切换逻辑只有一份，skill 移动也不失效
        content = (
            '@echo off\r\n'
            'chcp 65001 >nul\r\n'
            'call "%s" %%*\r\n'
        ) % portable
    else:
        content = (
            '@echo off\r\n'
            'chcp 65001 >nul\r\n'
            'cd /d "%s"\r\n'
            '"%s" "%s"\r\n'
        ) % (HERE, python_exe, ui_script)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(content)
    print("Created desktop launcher: %s" % out)
    print("Double-click it -> browser opens -> choose a project -> auto-loads HCL.")
    print("Device power-on remains MANUAL.")
    return 0


def main():
    import argparse
    ap = argparse.ArgumentParser(description="HCL web UI launcher (one shortcut, all projects)")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--exe", help="explicit SimwareClient.exe (discovered if omitted)")
    ap.add_argument("--projects-dir", help="explicit Projects dir (discovered if omitted)")
    args = ap.parse_args()

    if args.install:
        return install_shortcut()

    exe, projects_dir = discover()
    if (not exe or not projects_dir) and not (args.exe and args.projects_dir):
        # Fast discovery missed; fall back to the thorough (slow) scan once.
        slow_exe, slow_dir = discover_all_slow()
        exe = exe or slow_exe
        projects_dir = projects_dir or slow_dir
    exe = args.exe or exe
    projects_dir = args.projects_dir or projects_dir
    if not exe:
        print("SimwareClient.exe not found. Run hcl_doctor.py or pass --exe.")
        return 2
    if not projects_dir or not os.path.isdir(projects_dir):
        print("Projects dir not found. Pass --projects-dir.")
        return 2

    extra = load_extra_roots()
    projects = get_projects(projects_dir, extra)
    roots_count = len(global_roots(projects_dir, extra))
    port = args.port or pick_port()
    holder = {"server": None}
    Handler = build_handler(exe, projects_dir, args.dry_run, holder)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as exc:
        print("Cannot bind port %d: %s" % (port, exc))
        return 3
    holder["server"] = server
    url = "http://127.0.0.1:%d/" % port
    print("HCL launcher UI: %s" % url)
    print("Projects: %d found across %d roots (primary: %s)" %
          (len(projects), roots_count, projects_dir))
    for display, net in projects:
        print("  - %s" % display)
    print("Press Ctrl+C in this window to stop the launcher.")
    if not args.no_browser:
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    try:
        server.serve_forever(poll_interval=0.3)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
