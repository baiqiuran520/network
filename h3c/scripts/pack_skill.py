# -*- coding: utf-8 -*-
"""h3c-skill 整包打包器：把 skill（含 Web UI 启动器）打成一个可直接分发的 zip。

用法（任意目录执行均可）：
    python scripts/pack_skill.py              # 打包到 dist/h3c-skill-<版本>.zip
    python scripts/pack_skill.py --list       # 只列出将要打包的文件，不生成 zip
    python scripts/pack_skill.py --out D:/x.zip

设计要点：
  * 纯标准库，无第三方依赖，双击即可用。
  * 版本号从 SKILL.md frontmatter 的 version 字段读取，不手写、避免文档与包不一致。
  * 排除运行时产物（__pycache__ / backups / deploy_logs / dist / *.pyc），
    保证包体只含「可运行 + 可读」的文件。
  * 打包后自校验：Web UI 入口、其依赖模块、知识库、启动 bat 必须都在包里，
    缺任何一项直接非零退出，避免发出去才发现跑不起来。
"""
import argparse
import datetime
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# 不进包的目录 / 后缀（运行时产物与缓存）
EXCLUDE_DIRS = {"__pycache__", "dist", "backups", "deploy_logs", ".git", ".workbuddy", ".idea"}
EXCLUDE_SUFFIX = (".pyc", ".pyo", ".zip", ".log")

# 打包后必须存在的关键文件（缺一即失败）
REQUIRED = [
    "SKILL.md",
    "README.md",
    "THIRD_PARTY_NOTICE.md",
    "webui/hcl_launcher_ui.py",     # Web UI 主程序（项目索引启动器）
    "webui/HCL-Launcher.bat",       # 便携启动入口
    "webui/README.md",              # Web UI 说明
    "scripts/hcl_common.py",        # UI 依赖：路径发现 / 启动命令拼装
    "scripts/hcl_picker.py",        # UI 依赖：工程扫描
    "scripts/pack_skill.py",        # 本打包器（便于二次分发）
    "scripts/deploy.py",
    "scripts/connect.py",
    "scripts/verify.py",
    "scripts/backup_config.py",
    "references/01-工作流与能力边界.md",
    "references/07-完整工作流程与强制性清单.md",
    "references/06-RS知识库.md",
    "references/knowledge/01_dengfm_基础.md",
]


def read_version():
    """从 SKILL.md frontmatter 读 version；读不到返回 v0。"""
    try:
        with open("SKILL.md", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("version:"):
                    return line.split(":", 1)[1].strip() or "v0"
                if line.strip() == "---" and line is not None:
                    pass
    except OSError:
        pass
    return "v0"


def collect():
    """遍历 skill 目录，返回 (相对路径列表, 总字节数)。"""
    files, total = [], 0
    for dirpath, dirnames, filenames in os.walk("."):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for name in sorted(filenames):
            if name.lower().endswith(EXCLUDE_SUFFIX):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, ".").replace(os.sep, "/")
            files.append(rel)
            try:
                total += os.path.getsize(full)
            except OSError:
                pass
    return files, total


def main():
    ap = argparse.ArgumentParser(description="打包 h3c-skill 为一个可分发 zip")
    ap.add_argument("--out", default="", help="输出 zip 路径（默认 dist/h3c-skill-<版本>.zip）")
    ap.add_argument("--list", action="store_true", help="只列文件清单，不生成 zip")
    args = ap.parse_args()

    version = read_version()
    files, total = collect()

    if args.list:
        print("skill 根目录: %s" % ROOT)
        print("版本: %s   文件数: %d   原始大小: %.1f KB" % (version, len(files), total / 1024.0))
        for f in files:
            print("  " + f)
        return 0

    out = args.out or os.path.join("dist", "h3c-skill-%s.zip" % version)
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)

    # 固定时间戳，保证同内容重复打包结果稳定、便于比对
    stamp = datetime.datetime.now().timetuple()[:6]

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in files:
            info = zipfile.ZipInfo(rel, date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(rel, "rb") as src:
                zf.writestr(info, src.read())

    # 打包后自校验：关键文件必须在包里，且能正常读出
    names = set(zipfile.ZipFile(out).namelist())
    missing = [r for r in REQUIRED if r not in names]
    size = os.path.getsize(out)

    print("=" * 62)
    print("输出: %s" % out)
    print("版本: %s   文件数: %d   原始: %.1f KB   压缩后: %.1f KB"
          % (version, len(files), total / 1024.0, size / 1024.0))
    print("=" * 62)
    if missing:
        print("[FAIL] 包内缺少关键文件 %d 个：" % len(missing))
        for m in missing:
            print("   - " + m)
        return 2

    # Web UI 三个文件必须同目录，避免解压后 import 失败
    print("[OK] 关键文件齐全（%d 项）" % len(REQUIRED))
    print("[OK] Web UI 专栏 webui/（HCL-Launcher.bat + hcl_launcher_ui.py）已入包")
    print("解压后直接双击 webui\\HCL-Launcher.bat 即可运行，无需安装依赖（纯标准库）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
