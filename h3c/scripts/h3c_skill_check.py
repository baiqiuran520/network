# -*- coding: utf-8 -*-
"""h3c-skill 一键自检：静态校验 + verify.py judge() 单元测试。

用法（在任意目录执行均可，路径由脚本自身位置推导）：
    python scripts/h3c_skill_check.py

检查项：
    A 全部脚本语法编译
    B 全部 example JSON 合法
    C 文档引用路径存在（排除运行时生成文件 topo.json / lab_config.json）
    D 7 条极限准则 + 8 卷知识库齐全
    E 旧错误论调（SVI 假矛盾）已清除
    F 关键功能点落位（统一启动器 / undo 规则 / 知识库路由）
    G frontmatter 版本号存在
    H verify.py judge() 12 个单元测试（含 SVI 形态核对）
"""
import os
import re
import json
import glob
import sys
import py_compile

# 路径由脚本自身位置推导，不硬编码个人目录（通用化准则）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


# A. 全部脚本语法编译
py = sorted(glob.glob("scripts/*.py"))
fail = []
for f in py:
    try:
        py_compile.compile(f, doraise=True)
    except Exception as e:
        fail.append(os.path.basename(f) + ": " + str(e))
check("脚本编译 %d个" % len(py), not fail, "; ".join(fail))

# B. 全部 example JSON 合法
js = sorted(glob.glob("scripts/*.json"))
fail = []
for f in js:
    try:
        json.load(open(f, encoding="utf-8-sig"))
    except Exception as e:
        fail.append(os.path.basename(f) + ": " + str(e))
check("JSON合法 %d个" % len(js), not fail, "; ".join(fail))

# C. 文档引用路径（排除运行时生成文件）
RUNTIME = {"topo.json", "lab_config.json"}
fail = []
for doc in ["SKILL.md", "README.md"]:
    if not os.path.exists(doc):
        continue
    s = open(doc, encoding="utf-8").read()
    refs = sorted(set(re.findall(r"(?:references|scripts)/[A-Za-z0-9_\-.]+?\.(?:md|py|json)", s)))
    for r in refs:
        if os.path.basename(r) in RUNTIME:
            continue
        if not os.path.exists(r.replace("/", os.sep)):
            fail.append(doc + ":" + r)
check("文档引用路径", not fail, "; ".join(fail[:8]))

# D. 7 准则 + 8 分卷
s = open("references/05-极限准则与需求守护.md", encoding="utf-8").read()
n = len(re.findall(r"^##\s+准则\s*\d", s, re.M))
check("7条极限准则", n >= 7, "找到%d条" % n)
ks = glob.glob("references/knowledge/*.md")
check("8卷知识库", len(ks) == 8, "找到%d卷" % len(ks))

# E. 旧错误论调清除
bad = []
for f in glob.glob("references/*.md"):
    t = open(f, encoding="utf-8").read()
    if re.search(r"MSR 系列路由器.*一般没有|通常.*矛盾", t):
        bad.append(os.path.basename(f))
check("旧SVI矛盾论已清除", not bad, "; ".join(set(bad)))

# F. 关键功能点落位
for name, f, kw in [
    ("create-picker在SKILL.md", "SKILL.md", "create-picker"),
    ("create-picker在02文档", "references/02-路径发现与快捷方式.md", "create-picker"),
    ("undo+^规则在04文档", "references/04-Telnet与配置下发.md", "undo"),
    ("06知识库路由在SKILL.md", "SKILL.md", "06-RS知识库"),
    ("历史问题对照表在SKILL.md", "SKILL.md", "历史问题与解决方案对照表"),
    ("铁律1按需求完成测试在SKILL.md", "SKILL.md", "铁律 1"),
    ("铁律2终端工具泛化在SKILL.md", "SKILL.md", "铁律 2"),
    ("铁律3需求冲突检测在SKILL.md", "SKILL.md", "铁律 3"),
    ("准则2新增第0步通读", "references/05-极限准则与需求守护.md", "第 0 步"),
    ("阶段0需求通读前置", "SKILL.md", "开工第一步：需求通读与冲突检测"),
    ("硬规则13排错留档在SKILL.md", "SKILL.md", "排错必须留档"),
    ("排错记录三要素在SKILL.md", "SKILL.md", "必须写清三件事"),
    ("模板含为什么错", "troubleshooting/_TEMPLATE.md", "为什么会错"),
    ("模板含怎么发现", "troubleshooting/_TEMPLATE.md", "怎么发现的"),
    ("模板含如何解决", "troubleshooting/_TEMPLATE.md", "如何解决的"),
    ("按需读取纪律在SKILL.md", "SKILL.md", "按需读取纪律"),
    ("排错模板存在", "troubleshooting/_TEMPLATE.md", None),
    ("加载后强制首句在SKILL.md", "SKILL.md", "加载 Skill 后的强制首句"),
    ("hcl_picker.py存在", "scripts/hcl_picker.py", None),
    ("网页UI启动器脚本存在", "webui/hcl_launcher_ui.py", "global_roots"),
    ("网页UI全局索引写入SKILL", "SKILL.md", "全局项目索引"),
    ("网页UI快发现要求", "SKILL.md", "全盘扫描（实测 40 秒超时）"),
    ("用户手工点web-ui硬规则4.1", "SKILL.md", "用户手工点 web-ui 启动"),
    ("启动后校验存活要求", "SKILL.md", "启动后必须校验存活"),
    ("启动失败如实报FAIL", "SKILL.md", "判定启动失败"),
    ("GUI窗口前提落位", "SKILL.md", "GUI 主窗口无法常驻"),
    ("HCL启动失败排错留档", "troubleshooting/HCL自动启动失败.md", "16500"),
    ("不重复询问硬规则12.1", "SKILL.md", "有默认规则的参数直接用默认"),
    ("阶段2手工点web-ui", "SKILL.md", "用户手工点 web-ui 启动模拟器"),
    ("launch子命令存在", "scripts/hcl_launch.py", "def cmd_launch"),
    # v2.3：完整工作流程文档 + 强制性分类
    ("07完整工作流程文档存在", "references/07-完整工作流程与强制性清单.md", "四类标签"),
    ("07含强制人工设备开机", "references/07-完整工作流程与强制性清单.md", "强制·人工"),
    ("07含需用户说明", "references/07-完整工作流程与强制性清单.md", "需用户说明"),
    ("07含强制总表", "references/07-完整工作流程与强制性清单.md", "强制性总表"),
    ("SKILL强制性总纲", "SKILL.md", "强制性总纲"),
    # v2.3：网页 UI 能力落位
    ("脚本索引含UI启动器", "SKILL.md", "hcl_launcher_ui.py"),
    ("UI端点sysinfo", "webui/hcl_launcher_ui.py", "/sysinfo"),
    ("UI搜索框", "webui/hcl_launcher_ui.py", "searchInput"),
    ("UI性能采集", "webui/hcl_launcher_ui.py", "get_sysinfo"),
    ("UI作者信息", "webui/hcl_launcher_ui.py", "白虬髯"),
    ("UI GET转发POST修复", "webui/hcl_launcher_ui.py", "do_POST"),
    ("02文档含UI端点表", "references/02-路径发现与快捷方式.md", "/sysinfo"),
    # v2.4：用户主线六步 + 手工点 web-ui + 终端自动打开 + 校验后备份
    ("六步主线在SKILL", "SKILL.md", "用户主线六步"),
    ("个性化命名在SKILL", "SKILL.md", "个性化命名"),
    ("终端自动打开在SKILL", "SKILL.md", "自动打开"),
    ("校验后备份在SKILL", "SKILL.md", "校验后备份"),
    ("backup_config脚本", "scripts/backup_config.py", "配置文件-"),
    ("04文档含备份命名", "references/04-Telnet与配置下发.md", "backup.cfg"),
    ("07含备份命名", "references/07-完整工作流程与强制性清单.md", "backup.cfg"),
    ("07含六步主线", "references/07-完整工作流程与强制性清单.md", "用户主线六步"),
    # v2.5：webui 专栏目录 + 便携启动器 + 整包分发
    ("webui目录说明", "webui/README.md", "项目索引"),
    ("webui便携启动器", "webui/HCL-Launcher.bat", "hcl_launcher_ui.py"),
    ("webui脚本自解析路径", "webui/hcl_launcher_ui.py", "SKILL_ROOT"),
    ("打包脚本存在", "scripts/pack_skill.py", "REQUIRED"),
    ("SKILL含打包说明", "SKILL.md", "整包分发"),
    ("README含打包说明", "README.md", "打包与分发"),
]:
    ok = os.path.exists(f) and (kw is None or kw in open(f, encoding="utf-8").read())
    check(name, ok)

# G. 版本号（用字符串方法，避开正则转义）
ver_lines = [l for l in open("SKILL.md", encoding="utf-8").read().splitlines()
             if l.startswith("version:")]
check("版本号", bool(ver_lines), ver_lines[0] if ver_lines else "NONE")

print("=" * 66)
for name, ok, d in results:
    print(("[PASS] " if ok else "[FAIL] ") + name + ("  -> " + d if d else ""))
print("=" * 66)
p = sum(1 for _, ok, _ in results if ok)
print("静态校验: %d/%d PASS" % (p, len(results)))

# H. verify.py judge() 单元测试
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import verify
cases = [
    ("无expect仅留档", "anything", {}, "INFO"),
    ("contains全命中", "Full", {"contains": ["Full"]}, "PASS"),
    ("contains缺失", "Down", {"contains": ["Full"]}, "FAIL"),
    ("any_of命中其一", "Full", {"any_of": ["Full", "Up"]}, "PASS"),
    ("any_of全不中", "Down", {"any_of": ["Full", "Up"]}, "FAIL"),
    ("regex命中", "192.168.1.1/24", {"regex": [r"192\.168\.1\.\d+/24"]}, "PASS"),
    ("regex未命中", "10.0.0.1", {"regex": [r"192\.168\.1\.\d+/24"]}, "FAIL"),
    ("forbid触发", "Down Full", {"forbid": ["Down"]}, "FAIL"),
    ("forbid未触发", "Full", {"forbid": ["Down"]}, "PASS"),
    ("形态核对-SVI应PASS", "interface Vlan-interface 10",
     {"contains": ["interface Vlan-interface"], "forbid": ["GigabitEthernet0/1.10"]}, "PASS"),
    ("形态核对-子接口应FAIL", "interface GigabitEthernet0/1.10",
     {"contains": ["interface Vlan-interface"]}, "FAIL"),
    ("正则语法错误", "x", {"regex": ["[invalid"]}, "FAIL"),
]
print()
print("=" * 66)
okc = 0
for name, text, exp, want in cases:
    got, _ = verify.judge(text, exp)
    good = got == want
    if good:
        okc += 1
    print(("[PASS] " if good else "[FAIL] ") + "%-22s expect=%-4s want=%s" % (name, got, want))
print("=" * 66)
print("judge()单元测试: %d/%d PASS" % (okc, len(cases)))

if p != len(results) or okc != len(cases):
    sys.exit(1)
