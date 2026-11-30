#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep Xshell console windows alive for the current interactive session.

This script is intended to be started as a background task. It launches the
Xshell Telnet sessions once and then stays resident so the GUI processes are
not reclaimed when an individual agent command finishes.
"""
import subprocess
import time

EXE = r"D:\1A1-工作文档\xmanager\Xshell.exe"
URLS = [
    (True, "telnet://127.0.0.1:30001"),
    (False, "telnet://127.0.0.1:30002"),
]
FLAGS = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP


def main():
    procs = []
    for newwin, url in URLS:
        args = [EXE]
        if newwin:
            args.append("-newwin")
        args += ["-url", url]
        procs.append(subprocess.Popen(args, creationflags=FLAGS))
    print("xshell_keepalive_started", [p.pid for p in procs], flush=True)
    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()
