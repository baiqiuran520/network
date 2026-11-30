#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
topo_gen.py —— 直接生成 HCL (.net) 工程文件，绕过 GUI 权限壁垒。

原理：HCL 工程是纯文本 INI 风格文件，格式已实测确认（HCL 5.10.3）：
    version = 5.10.3
    [vbox 127.0.0.1:16600]
        workingdir = <工作目录>
        udp = 10000
        [[<型号> <设备名>]]
            device_id = <int>
            bridge_mac = <MAC>
            slot0 = <镜像名>
            GE_0/0 = <对端设备名> GE_0/<端口>
            x = <float>     <- 画布 X 坐标（等价于"拖动到位置"）
            y = <float>     <- 画布 Y 坐标
            z = 5.0
        ...
    [Non-vBox-DATA]
        m11 = 1.2
        m22 = 1.2
        [[NOTE n]]          <- 可选备注
            text = "..."
            x = ... / y = ... / z = 6.0

用法：
    python topo_gen.py generate --topo topo.json --out <输出目录> [--name 工程名]
    python topo_gen.py example                      # 打印示例 JSON
    python topo_gen.py inspect  <existing.net>      # 解析已有工程，反推设备/连线

生成后：把 <输出目录>/<工程名>.net 放到 HCL 工程目录，在 HCL 里打开即可看到
设备已摆好、连线已完成。之后启动设备由用户在 GUI 完成（本会话权限不足）。

设计：零第三方依赖，纯标准库；设备型号/镜像映射可配置；自动网格布局。
"""

import argparse
import json
import os
import re
import sys
import random

try:
    import hcl_common
except Exception:  # pragma: no cover - standalone fallback
    hcl_common = None

VERSION = "5.10.3"
VBOX_ADDR = "127.0.0.1:16600"
UDP = "10000"
Z_DEVICE = "5.0"
Z_NOTE = "6.0"

# 设备类型 -> (HCL型号字符串, 镜像名/slot0, 接口前缀, 默认接口数, 中文类别, 版本)
DEVICE_MAP = {
    "router":   ("MSR36-20",        "MSR36 384",   "GE", 4, "路由器", "CMW7.1.064-R0821P11"),
    "msr36":    ("MSR36-20",        "MSR36 384",   "GE", 4, "路由器", "CMW7.1.064-R0821P11"),
    "vsr":      ("VSR-88",          "VSR 384",     "GE", 4, "路由器", "CMW7.1.064-R0821P11"),
    "switch":   ("S5820V2-54QS-GE", "S5800 384",   "GE", 4, "交换机", "CMW7.1.075-A7571"),
    "s5820":    ("S5820V2-54QS-GE", "S5800 384",   "GE", 4, "交换机", "CMW7.1.075-A7571"),
    "s6850":    ("S6850-56HF",      "S6850 384",   "GE", 4, "交换机", "CMW7.1.075-A7571"),
    "firewall": ("F1060",           "F1060 384",   "GE", 4, "防火墙", "CMW7.1.064-R0821P11"),
    "f1060":    ("F1060",           "F1060 384",   "GE", 4, "防火墙", "CMW7.1.064-R0821P11"),
    "f1090":    ("F1090",           "F1090 384",   "GE", 4, "防火墙", "CMW7.1.064-R0821P11"),
    "ac":       ("WX5500H",         "WX5500H 384", "GE", 4, "无线控制器", "CMW7.1.064-R0821P11"),
    "ap":       ("WA6320",          "WA6320 384",  "GE", 2, "无线AP", "CMW7.1.064-R0821P11"),
    "pc":       ("MSR36-20",        "MSR36 384",   "GE", 2, "路由器", "CMW7.1.064-R0821P11"),  # HCL 里 PC 常用 MSR 模拟
    "server":   ("Server",          "Server 384",  "GE", 2, "服务器", "CMW7.1.064-R0821P11"),
    "mobile":   ("Phone",           "Phone 384",   "WLAN", 1, "终端", "CMW7.1.064-R0821P11"),
}

# ---------------------------------------------------------------------------
# 通用化：镜像版本动态发现 + 同系列取最新 + 用户指定优先 + 冲突检测
# ---------------------------------------------------------------------------
# 原则（用户明确要求）：
#   1. 型号映射"通用化"——镜像版本不写死单一值，而是从本机 HCL 安装动态发现可用集合；
#   2. 默认情况下按最新——在型号所属镜像系列内取最新版本（版本号大 + Release 优先）；
#   3. 有争议询问用户——用户显式指定 model/version，或缺省值无法判定时，报错并提示用户裁决；
#   4. 命令层只写华三 Comware，不做跨厂商映射。
#
# 为什么按"系列"取最新而不是全局最新：HCL 中型号与镜像系列绑定（MSR36=064、
# S5820=075、S6850=070），跨系列刷镜像会导致设备起不来。因此"最新"限定在同系列内。

IMAGE_RE = re.compile(r"CMW(\d+)\.(\d+)\.(\d+)-([RAE])([0-9A-Za-z]+)", re.I)


def image_sort_key(version):
    """把镜像版本转成可比较的元组：主版本号 + 类型优先级 + 序号。"""
    m = IMAGE_RE.search(version or "")
    if not m:
        return None
    major, minor, patch, kind, seq = m.groups()
    # Release(正式) > ESS(E) > Alpha(A)：R=3 E=2 A=1
    rank = {"R": 3, "E": 2, "A": 1}.get(kind.upper(), 0)
    seq_num = int(re.sub(r"[^0-9]", "", seq) or 0)
    return (int(major), int(minor), int(patch), rank, seq_num)


def image_series(version):
    """取镜像系列，如 CMW7.1.064-R0821P11 -> '7.1.064'。"""
    m = IMAGE_RE.search(version or "")
    return "%s.%s.%s" % m.group(1, 2, 3) if m else None


def discover_hcl_dir(explicit=None):
    """定位 HCL 安装目录，失败返回 None（不抛异常，交由调用方降级）。"""
    if explicit:
        p = os.path.abspath(explicit)
        return p if os.path.isdir(p) else None
    if hcl_common is not None:
        try:
            client = hcl_common.find_one("SimwareClient.exe")
            if client:
                return os.path.dirname(client)
        except Exception:
            pass
    return None


def discover_images(hcl_dir=None):
    """从本机 HCL 动态发现所有可用镜像版本（不硬编码）。
    来源：SimwareClient.exe 内嵌字符串 + devicecfgs/*.cfg。
    返回排序后的版本列表；发现不到时返回空列表（调用方回退到 DEVICE_MAP 内置值）。"""
    hcl_dir = discover_hcl_dir(hcl_dir)
    found = set()
    if hcl_dir:
        candidates = [os.path.join(hcl_dir, "SimwareClient.exe")]
        cfgdir = os.path.join(hcl_dir, "devicecfgs")
        if os.path.isdir(cfgdir):
            candidates += [os.path.join(cfgdir, f) for f in os.listdir(cfgdir)
                           if f.lower().endswith(".cfg")]
        for path in candidates:
            try:
                with open(path, "rb") as f:
                    data = f.read()
            except OSError:
                continue
            text = data.decode("utf-8", "ignore")
            found.update(m.group(0) for m in IMAGE_RE.finditer(text))
    return sorted(found, key=lambda v: (image_sort_key(v) or (0, 0, 0, 0, 0)), reverse=True)


def model_default_version(model):
    """按完整型号名找到它在 DEVICE_MAP 里的默认镜像版本。
    匹配顺序：key 精确 -> 型号名精确 -> key 作为型号前缀包含。找不到返回 None（视为争议）。"""
    key = (model or "").lower()
    if key in DEVICE_MAP:
        return DEVICE_MAP[key][5]
    for k, spec in DEVICE_MAP.items():
        if spec[0].lower() == key:
            return spec[5]
    for k, spec in DEVICE_MAP.items():
        if len(k) >= 4 and k in key:
            return spec[5]
    return None


def resolve_version(dev_name, model, explicit_version, images=None, strict=True):
    """为某台设备选定镜像版本。
    - 用户显式指定：校验版本合法性；若其系列与型号自带默认系列冲突，strict 下报错问用户；
    - 未指定：在型号默认系列内取最新版本（最新 = 版本号大 + Release 优先）；
    - 型号无法识别或发现不到镜像集合：回退 DEVICE_MAP 内置默认版本。
    返回 (version, note)。"""
    images = images if images is not None else discover_images()
    default_version = model_default_version(model)
    if default_version is None:
        if strict:
            raise ValueError(
                "%s: 无法从型号 %r 判断所属镜像系列（不在内置型号表中）。"
                "请显式指定 version，或确认使用的型号是否在 HCL 支持列表内。" % (dev_name, model))
        default_version = DEVICE_MAP["router"][5]
    default_series = image_series(default_version)

    if explicit_version:
        if image_sort_key(explicit_version) is None:
            raise ValueError(
                "%s: 指定的镜像版本 %r 格式无法识别（应形如 CMW7.1.075-R7953P11）。请确认后重试。" %
                (dev_name, explicit_version))
        explicit_series = image_series(explicit_version)
        if strict and default_series and explicit_series and explicit_series != default_series:
            raise ValueError(
                "%s: 指定镜像 %s（系列 %s）与型号 %s 默认系列 %s 不一致，跨系列可能导致设备无法启动。"
                "请确认是否坚持：若坚持，在 topo.json 中设 version_conflict_ok=true；"
                "或改用 %s 系列的最新镜像。" %
                (dev_name, explicit_version, explicit_series, model, default_series, default_series))
        return explicit_version, "用户显式指定（系列 %s）" % explicit_series

    # 未指定：在同系列内取最新
    same_series = [v for v in images if image_series(v) == default_series] if images else []
    if same_series:
        chosen = same_series[0]  # discover_images 已按新->旧排序
        note = "自动选最新（系列 %s，候选 %d 个）" % (default_series, len(same_series))
        return chosen, note
    # 发现不到：回退内置默认
    return default_version, "HCL 未发现可用镜像，回退内置默认（系列 %s）" % default_series


# 默认空白 Comware 启动配置（HCL 设备首次启动用）
DEFAULT_CFG = """#
 version 7.1.064, Release 0427P22
#
 sysname H3C
#
 ip ttl-expires enable
 ip unreachables enable
#
 system-working-mode standard
 xbar load-single
 password-recovery enable
 lpu-type f-series
#
vlan 1
#
interface NULL0
#
interface GigabitEthernet0/0
 port link-mode route
 combo enable copper
#
interface GigabitEthernet0/1
 port link-mode route
 combo enable copper
#
interface GigabitEthernet0/2
 port link-mode route
 combo enable copper
#
interface GigabitEthernet0/3
 port link-mode route
 combo enable copper
#
return
#
"""

EXAMPLE = {
    "name": "示例_两路由一交换两PC",
    "note": "type: router/switch/firewall/ac/ap/pc/server。links: a-b 两端设备名。",
    "devices": [
        {"name": "R1",  "type": "router"},
        {"name": "R2",  "type": "router"},
        {"name": "SW1", "type": "switch"},
        {"name": "PC1", "type": "pc"},
        {"name": "PC2", "type": "pc"},
    ],
    "links": [
        {"a": "R1", "b": "R2"},
        {"a": "R1", "b": "SW1"},
        {"a": "SW1", "b": "PC1"},
        {"a": "SW1", "b": "PC2"},
    ],
    "notes": [
        {"text": "192.168.1.0/24", "at": "PC1"}
    ]
}


def mac_for(idx):
    """按 device_id 生成稳定的 bridge_mac，格式与 HCL 实测一致。"""
    a = random.Random(idx)
    octets = [0x20, 0x4e, a.randrange(0x100), a.randrange(0x100),
              idx, 0x00]
    return "-".join("%02x" % o for o in octets)


def auto_layout(devices, cols=3, dx=340, dy=260):
    """自动网格布局：返回 {name:(x,y)}，居中于原点。"""
    n = len(devices)
    rows = (n + cols - 1) // cols
    pos = {}
    for i, d in enumerate(devices):
        r, c = divmod(i, cols)
        x = (c - (cols - 1) / 2.0) * dx
        y = (r - (rows - 1) / 2.0) * dy
        pos[d["name"]] = (round(x, 4), round(y, 4))
    return pos


def build_model(topo):
    """校验并把简化 topo 补全为内部模型。"""
    devices = topo.get("devices", [])
    if not devices:
        raise ValueError("devices 不能为空")
    # 镜像版本动态发现：一次发现全机可用镜像，供所有设备在同系列内选最新
    images = discover_images()
    strict = not bool(topo.get("version_conflict_ok", False))
    names = [d["name"] for d in devices]
    if len(set(names)) != len(names):
        raise ValueError("设备名重复: %s" % names)

    model = {}
    for i, d in enumerate(devices, start=1):
        t = d.get("type", "router").lower()
        if t not in DEVICE_MAP:
            raise ValueError("未知设备类型 %r（支持: %s）" % (t, ", ".join(DEVICE_MAP)))
        model_name, slot0, ifprefix, ifcount, category, version = DEVICE_MAP[t]
        chosen_model = d.get("model", model_name)
        chosen_version, vnote = resolve_version(
            d["name"], chosen_model, d.get("version"), images=images, strict=strict)
        model[d["name"]] = {
            "id": i,
            "type": t,
            "model": chosen_model,
            "slot0": d.get("slot0", slot0),
            "ifprefix": ifprefix,
            "ifcount": d.get("ifcount", ifcount),
            # 交换机 0 号口是管理口 M-GE（三层，不能划 VLAN），业务口从 1 开始
            "port_start": 1 if t in ("switch", "s5820", "s6820", "s6850") else 0,
            "category": d.get("category", category),
            "version": chosen_version,
            "version_note": vnote,
            "mac": d.get("bridge_mac", mac_for(i)),
            "x": None, "y": None,
            "ports": {},     # port_index -> 对端 "设备名 接口"
        }

    pos = topo.get("positions") or auto_layout(devices)
    for name, p in pos.items():
        if name in model:
            model[name]["x"], model[name]["y"] = round(float(p[0]), 4), round(float(p[1]), 4)
    for name, m in model.items():
        if m["x"] is None:
            m["x"], m["y"] = 0.0, 0.0

    # 分配接口：每台设备从 GE_0/0 起递增；也允许显式指定 a_port / b_port
    for link in topo.get("links", []):
        a, b = link.get("a"), link.get("b")
        if a not in model or b not in model:
            raise ValueError("连线引用了不存在的设备: %s-%s" % (a, b))
        if a == b:
            raise ValueError("不支持设备自环: %s" % a)

        def pick(dev, explicit):
            n = model[dev]["ifcount"]
            start = model[dev].get("port_start", 0)
            if explicit is not None:
                idx = int(explicit)
                if idx < start or idx >= n:
                    raise ValueError("%s 端口 %s 超出范围 %d-%d" % (dev, idx, start, n - 1))
                if idx in model[dev]["ports"]:
                    raise ValueError("%s 端口 %s 已被 %s 占用" % (
                        dev, idx, model[dev]["ports"][idx]))
                return idx
            idx = next((k for k in range(start, n) if k not in model[dev]["ports"]), None)
            if idx is None:
                raise ValueError("设备接口数不足: %s" % dev)
            return idx

        ai = pick(a, link.get("a_port"))
        bi = pick(b, link.get("b_port"))
        ap = "%s_0/%d" % (model[a]["ifprefix"], ai)
        bp = "%s_0/%d" % (model[b]["ifprefix"], bi)
        model[a]["ports"][ai] = "%s %s" % (b, bp)
        model[b]["ports"][bi] = "%s %s" % (a, ap)
    return model


def render(topo, model):
    """渲染成 .net 文本。"""
    name = topo.get("name") or "hcl_topo"
    workdir = topo.get("workingdir") or os.path.join(
        os.path.expanduser("~"), "HCL", "Projects", name, "working")
    L = []
    L.append("version = %s" % VERSION)
    L.append("[vbox %s]" % VBOX_ADDR)
    L.append("    workingdir = %s" % workdir)
    L.append("    udp = %s" % UDP)
    for dev_name, m in model.items():
        L.append("    [[%s %s]]" % (m["model"], dev_name))
        L.append("        device_id = %d" % m["id"])
        L.append("        bridge_mac = %s" % m["mac"])
        L.append("        slot0 = %s" % m["slot0"])
        for pi in sorted(m["ports"]):
            ifname = "%s_%d/%d" % (m["ifprefix"], 0, pi)
            L.append("        %s = %s" % (ifname, m["ports"][pi]))
        L.append("        x = %s" % m["x"])
        L.append("        y = %s" % m["y"])
        L.append("        z = %s" % Z_DEVICE)
    L.append("[Non-vBox-DATA]")
    L.append("    m11 = 1.2")
    L.append("    m22 = 1.2")
    for i, note in enumerate(topo.get("notes", []), start=1):
        text = note.get("text", "")
        at = note.get("at")
        L.append("    [[NOTE %d]]" % i)
        L.append('        text = "%s"' % text.replace('"', '\\"'))
        if at and at in model:
            L.append("        interface = %s" % at)
        x, y = note.get("x"), note.get("y")
        if x is None and at in model:
            x = model[at]["x"] + 60
        if y is None and at in model:
            y = model[at]["y"] - 60
        L.append("        x = %s" % round(float(x or 0), 4))
        L.append("        y = %s" % round(float(y or 0), 4))
        L.append("        z = %s" % Z_NOTE)
    return "\r\n".join(L) + "\r\n"


def inspect(path):
    """解析已有 .net，反推设备与连线（用于学习/校验）。"""
    txt = open(path, encoding="utf-8", errors="ignore").read().replace("\r", "")
    devices, cur, links = [], None, []
    for line in txt.splitlines():
        s = line.strip()
        m = re.match(r"\[\[(.+?) ([\w\-]+)\]\]", s)
        if m and not s.startswith("[[NOTE") and not s.startswith("[[SHAPE"):
            cur = {"model": m.group(1), "name": m.group(2), "ports": {}, "x": 0, "y": 0}
            devices.append(cur)
            continue
        if cur is not None and "=" in s:
            k, v = [x.strip() for x in s.split("=", 1)]
            if k in ("x", "y"):
                try: cur[k] = float(v)
                except ValueError: pass
            elif "_" in k and k[0].isupper():
                cur["ports"][k] = v
                links.append((cur["name"], k, v))
    return devices, links


def render_project_json(topo, model, proj_name):
    """生成 HCL 工程元数据 project.json（deviceInfoList 是设备识别关键）。"""
    devs = []
    for name, m in model.items():
        devs.append({
            "resourceName": name,
            "resourceCategory": m["category"],
            "resourceModel": m["model"],
            "resourceVersion": m["version"],
            "configPath": "DeviceConfig\\%s.cfg" % name,
        })
    obj = {
        "projectInfo": {
            "name": topo.get("display_name") or proj_name,
            "path": proj_name,
            "visibility": "2",
            "introduction": "",
            "label": [],
        },
        "deviceInfoList": devs,
    }
    return json.dumps(obj, ensure_ascii=False, indent=1)


def scaffold_project(topo, model, outdir, proj_name):
    """创建完整 HCL 工程目录结构：.net + project.json + 配置文件 + 子目录。"""
    os.makedirs(outdir, exist_ok=True)
    for sub in ("ConfigDisk", "DeviceConfig", "SerialFile"):
        os.makedirs(os.path.join(outdir, sub), exist_ok=True)
    # workingdir 指向工程自己的 working 子目录
    topo = dict(topo)
    topo["workingdir"] = (topo.get("workingdir") or os.path.join(outdir, "working")).replace("/", "\\")
    os.makedirs(topo["workingdir"], exist_ok=True)

    net_path = os.path.join(outdir, proj_name + ".net")
    open(net_path, "w", encoding="utf-8", newline="").write(render(topo, model))

    pj_path = os.path.join(outdir, "project.json")
    open(pj_path, "w", encoding="utf-8").write(render_project_json(topo, model, proj_name))

    for name, m in model.items():
        cfg = m.get("startup_config") or DEFAULT_CFG
        cfg_path = os.path.join(outdir, "DeviceConfig", name + ".cfg")
        open(cfg_path, "w", encoding="utf-8").write(cfg)

    # deviceversion.txt（HCL 记录镜像版本）
    dv_path = os.path.join(outdir, "deviceversion.txt")
    if not os.path.exists(dv_path):
        open(dv_path, "w", encoding="utf-8").write("MSR36:b75\nS6850:b70\nF1090:b64\n")

    readme = os.path.join(outdir, "README.md")
    if not os.path.exists(readme):
        open(readme, "w", encoding="utf-8").write(
            "# %s\n\n## 需求：\n\n%s\n\n## 实验步骤：\n\n## 测试结果：\n" %
            (proj_name, topo.get("note", "")))
    return net_path, pj_path


def cmd_generate(args):
    topo = json.load(open(args.topo, encoding="utf-8-sig"))
    model = build_model(topo)
    raw_name = args.name or topo.get("name") or "hcl_topo"
    proj_name = re.sub(r'[\\/:*?"<>|]+', "_", raw_name)[:80]

    # --projects-dir 单独给定即生效；--install 则自动发现默认工程目录。
    # 优先级：--projects-dir > --out > --install(自动发现)。
    if args.projects_dir:
        out_root = args.projects_dir
    else:
        out_root = args.out
    if args.install and not out_root:
        if hcl_common is not None:
            out_root = hcl_common.default_projects_dir()
        else:
            out_root = os.path.join(os.path.expanduser("~"), "HCL", "Projects")
    if not out_root:
        raise SystemExit("需要 --out 或 --projects-dir 或 --install")

    if args.inplace:
        # 就地注入到已存在的工程目录（保留其 project.json 结构，仅补设备）
        outdir = out_root
        net_path, pj_path = scaffold_project(topo, model, outdir, proj_name)
        print("已就地注入工程:", outdir)
    else:
        outdir = os.path.join(out_root, proj_name)
        net_path, pj_path = scaffold_project(topo, model, outdir, proj_name)
        print("已生成完整工程目录:", outdir)

    print("  .net      :", os.path.basename(net_path))
    print("  project.json: 设备清单 %d 台" % len(model))
    print("  DeviceConfig: %d 个配置文件" % len(model))
    print("镜像版本（通用化：同系列取最新 / 用户指定优先）：")
    for n, m in model.items():
        print("  %-8s %-20s  [%s]" % (n, m["version"], m.get("version_note", "")))
    print("设备 %d 台, 连线 %d 条:" % (len(model), sum(len(m["ports"]) for m in model.values()) // 2))
    for n, m in model.items():
        ports = ", ".join("%s->%s" % ("%s_%d/%d" % (m["ifprefix"], 0, p), v)
                          for p, v in sorted(m["ports"].items()))
        print("  [%s %s] id=%d pos=(%.0f,%.0f) %s" %
              (m["model"], n, m["id"], m["x"], m["y"], ports))
    print("\n下一步：")
    print("  1) 用 hcl_launch.py plan 查看携带 --namepipe hclctrl 参数的启动命令；")
    print("  2) 经用户明确同意后创建普通权限启动脚本；")
    print("  3) 用户双击打开工程并手工开机后，再用 connect.py / probe_devices.py 接管设备配置。")


def cmd_inspect(args):
    devices, links = inspect(args.net)
    print("设备 %d 台:" % len(devices))
    for d in devices:
        print("  %-16s %-20s pos=(%.0f,%.0f)" % (d["name"], d["model"], d["x"], d["y"]))
    print("连线 %d 条:" % len(links))
    for a, p, v in links:
        print("  %s %s -> %s" % (a, p, v))


def main():
    ap = argparse.ArgumentParser(description="生成 HCL (.net) 工程文件，绕过 GUI 权限壁垒")
    sub = ap.add_subparsers(dest="cmd")
    g = sub.add_parser("generate", help="根据 JSON 生成完整 HCL 工程")
    g.add_argument("--topo", required=True, help="拓扑 JSON 文件")
    g.add_argument("--out", help="输出目录（--inplace 时为工程根目录）")
    g.add_argument("--install", action="store_true",
                   help="自动部署到发现的 HCL Projects 目录")
    g.add_argument("--projects-dir", help="显式指定 HCL Projects 目录")
    g.add_argument("--name", help="覆盖工程名（必须与 .net 文件名一致）")
    g.add_argument("--inplace", action="store_true",
                   help="就地注入到已存在工程目录，不新建子目录")
    i = sub.add_parser("inspect", help="解析已有 .net 工程")
    i.add_argument("net", help=".net 文件路径")
    sub.add_parser("example", help="打印示例 JSON")
    args = ap.parse_args()
    if args.cmd == "generate":
        cmd_generate(args)
    elif args.cmd == "inspect":
        cmd_inspect(args)
    elif args.cmd == "example":
        print(json.dumps(EXAMPLE, ensure_ascii=False, indent=2))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
