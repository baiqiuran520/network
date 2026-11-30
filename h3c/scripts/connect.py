# -*- coding: utf-8 -*-
"""HCL 模拟器（Comware V7 设备）telnet 客户端：端口扫描 + 连接 + 唤醒/进系统视图。

子命令：
  scan   扫描主机开放的可 telnet 端口，返回 port -> banner(设备类型线索)
  shell  连上单台设备，进入系统视图，执行若干命令并打印

依赖：仅标准库（socket / re / time / argparse）。
host 与端口映射必须来自用户告知、scan 结果，或 lab_config.json，不内置真实环境地址。
"""
import socket
import time
import re
import argparse
import sys

DEFAULT_HOST = ""   # 必须显式指定 --host

# Comware 提示符特征：用户视图 <H3C> / 系统视图 [H3C] / 接口视图 [H3C-GigabitEthernet1/0/1]
RE_PROMPT = re.compile(r"(?:<[^>]+>|\[[^\]]+\])\s*$")


def _strip_ansi(b):
    return re.sub(rb"\x1b\[[0-9;?]*[a-zA-Z]", b"", b)


def _iac_reply(s, data):
    out = bytearray()
    i = 0
    while i + 2 < len(data):
        if data[i] == 255:
            cmd, opt = data[i + 1], data[i + 2]
            if cmd in (251, 252):
                out += bytes([255, 254, opt])
            elif cmd in (253, 254):
                out += bytes([255, 252, opt])
            i += 3
        else:
            i += 1
    if out:
        try:
            s.sendall(bytes(out))
        except Exception:
            pass


def _strip_iac(b):
    out = bytearray()
    i = 0
    while i < len(b):
        if b[i] == 255 and i + 1 < len(b):
            cmd = b[i + 1]
            if cmd == 250:
                j = i + 2
                while j + 1 < len(b) and not (b[j] == 255 and b[j + 1] == 240):
                    j += 1
                i = j + 2
            elif cmd == 255:
                out.append(255); i += 2
            else:
                i += 3 if cmd in (251, 252, 253, 254) else 2
        else:
            out.append(b[i]); i += 1
    return bytes(out)


class ComwareConsole:
    """单台 HCL 设备的 telnet 会话（Comware V7）。"""

    def __init__(self, host, port, timeout=2.5):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock = None
        self.banner = ""

    def open(self):
        s = socket.socket()
        s.settimeout(self.timeout)
        s.connect((self.host, self.port))
        self.sock = s
        self.banner = self._drain(1.0)
        # 首次启动的设备会停在自动配置向导，"多按回车 + Ctrl+C" 才能进入 CLI。
        # 先连续回车唤醒；若仍无提示符，发 Ctrl+C 中断向导再回车。
        for _ in range(6):
            if RE_PROMPT.search(self.banner.strip().splitlines()[-1] if self.banner.strip() else ""):
                break
            try:
                self.sock.sendall(b"\r")
            except Exception:
                break
            self.banner += self._drain(0.7)
        if not RE_PROMPT.search(self.banner.strip().splitlines()[-1] if self.banner.strip() else ""):
            try:
                self.sock.sendall(b"\x03")   # Ctrl+C 中断首次启动向导
                time.sleep(0.4)
                self.banner += self._drain(0.5)
                self.sock.sendall(b"\r")
                self.banner += self._drain(0.6)
            except Exception:
                pass
        return self

    def _drain(self, seconds):
        end = time.time() + seconds
        out = b""
        while time.time() < end:
            self.sock.settimeout(0.2)
            try:
                d = self.sock.recv(8192)
                if not d:
                    break
                out += d
                _iac_reply(self.sock, d)
            except socket.timeout:
                pass
            except Exception:
                break
        return _strip_ansi(_strip_iac(out)).decode("utf-8", errors="replace")

    def cmd(self, command, wait=1.0, max_wait=15, paging=True):
        try:
            self.sock.sendall(command.encode("utf-8") + b"\r")
        except Exception as e:
            return "SEND ERROR: %s" % e
        text = self._drain(wait)
        start = time.time()
        while time.time() - start < max_wait:
            if paging and re.search(r"--\s*More\s*--|<CR>|Press any key to continue", text, re.I):
                try:
                    self.sock.sendall(b" ")
                except Exception:
                    break
                text += self._drain(0.6)
                continue
            more = self._drain(0.7)
            if more:
                text += more
            else:
                break
        # 用最新回显刷新 banner，使 prompt_kind() 反映实时视图，避免
        # enter_system_view() 后仍误判为旧视图（实测接口视图残留场景）。
        for line in reversed(text.splitlines()):
            ls = line.strip()
            if RE_PROMPT.search(ls):
                self.banner = ls
                break
        return text

    def push(self, line, settle=0.35):
        try:
            self.sock.sendall(line.encode("utf-8") + b"\r")
        except Exception as e:
            return "SEND ERROR: %s" % e
        return self._drain(settle)

    def prompt_kind(self):
        """返回 user / system / interface / terminal / unknown，据提示符。"""
        last = self.banner.strip().splitlines()[-1].strip() if self.banner.strip() else ""
        if last.startswith("<"):
            return "user"
        if last.startswith("["):
            if "GigabitEthernet" in last or "Ethernet" in last or "Vlan-interface" in last or "Bagg" in last:
                return "interface"
            return "system"
        if re.search(r"[>#$]\s*$", last):
            return "terminal"
        return "unknown"

    def enter_system_view(self):
        """从任意 Comware 视图可靠进入系统视图；终端类型不进。返回最终提示符类型。

        实测发现设备重启/残留状态可能停在接口视图，此时直接下发系统级命令
        会报 Unrecognized。先 return 回到用户视图，再 system-view。
        """
        kind = self.prompt_kind()
        if kind in ("terminal", "unknown"):
            return kind
        if kind == "system":
            return "system"                              # 已在系统视图，无需切换
        if kind == "interface":
            self.cmd("return", wait=0.4, max_wait=2.0)   # 接口/协议视图 -> 用户视图
        # kind == "user"（或 return 后）：进入系统视图
        self.cmd("system-view", wait=0.6, max_wait=2.0)
        return "system"

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def scan_ports(host, start, end, timeout=0.4):
    """TCP 端口扫描，返回 [(port, banner)]，仅保留能连上且有 banner 的。"""
    found = []
    for port in range(start, end + 1):
        s = socket.socket()
        s.settimeout(timeout)
        try:
            s.connect((host, port))
            s.settimeout(0.6)
            buf = b""
            t = time.time() + 0.6
            while time.time() < t:
                try:
                    d = s.recv(4096)
                    if not d:
                        break
                    buf += d
                    _iac_reply(s, d)
                except socket.timeout:
                    break
                except Exception:
                    break
            banner = _strip_ansi(_strip_iac(buf)).decode("utf-8", "ignore").strip()
            found.append((port, banner))
        except Exception:
            pass
        finally:
            try:
                s.close()
            except Exception:
                pass
    return found


def guess_kind(banner):
    b = banner or ""
    if "H3C" in b or "Comware" in b:
        return "Comware"
    if re.search(r"<[A-Za-z0-9_-]+>", b) or re.search(r"\[[A-Za-z0-9_-]+\]", b):
        return "Comware?"
    if re.search(r"[A-Za-z0-9_-]+>", b):
        return "terminal"
    return "unknown"


def main():
    ap = argparse.ArgumentParser(description="HCL 模拟器（Comware V7）telnet 工具")
    sub = ap.add_subparsers(dest="cmd")
    sp = sub.add_parser("scan", help="扫描开放端口")
    sp.add_argument("--host", required=True, help="HCL 所在主机 IP（必须显式指定）")
    # HCL 5.10 实测把设备 telnet 映射到 30001+；旧版本可能是 2000 段。
    sp.add_argument("--start", type=int, default=30001)
    sp.add_argument("--end", type=int, default=30030)
    sh = sub.add_parser("shell", help="连单台设备执行命令")
    sh.add_argument("--host", required=True)
    sh.add_argument("--port", type=int, required=True)
    sh.add_argument("--run", nargs="*", default=["display version"])
    sh.add_argument("--system-view", action="store_true", help="先进入系统视图再执行命令")
    args = ap.parse_args()

    if args.cmd == "scan":
        print("scanning %s %d-%d ..." % (args.host, args.start, args.end))
        for port, banner in scan_ports(args.host, args.start, args.end):
            head = banner.splitlines()[0] if banner else "(no banner)"
            print("  port %5d  kind=%-10s  %s" % (port, guess_kind(banner), head[:60]))
    elif args.cmd == "shell":
        try:
            c = ComwareConsole(args.host, args.port).open()
        except OSError as exc:
            print("无法连接 %s:%s（%s）。请确认设备已开机，并用 scan 确认端口。" %
                  (args.host, args.port, exc))
            return 3
        if args.system_view:
            c.enter_system_view()
        for r in args.run:
            print("### %s" % r)
            print(c.cmd(r, wait=1.2, max_wait=16))
        c.close()
    else:
        ap.print_help()


if __name__ == "__main__":
    sys.exit(main())
