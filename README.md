<div align="center">

# 🌐 网络实验自动化 Skill 仓库

### Network Lab Automation Skills

**一个仓库，多个项目；每个项目独立目录、独立版本、独立发布。**

<br>

[![License](https://img.shields.io/badge/License-署名--非商用-1e80ff?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.x-3776ab?style=for-the-badge&logo=python&logoColor=white)](.)
[![Zero Deps](https://img.shields.io/badge/零依赖-标准库-only-2ea44f?style=for-the-badge)](.)

</div>

---

## 🗂️ 项目导航 / Projects

| 项目 | 目录 | 厂商 / 协议 | 模拟器 | 版本 | 进入 |
| --- | --- | --- | --- | --- | --- |
| 锐捷数据通信实验 | [`ruijie/`](./ruijie/) | 锐捷 RGOS | GNS3 | v1.0 | [ruijie/README.md](./ruijie/README.md) |
| H3C 路由交换实验 | [`h3c/`](./h3c/) | H3C Comware V7 | HCL（H3C Cloud Lab） | v1.1 | [h3c/README.md](./h3c/README.md) |

> 各项目互不依赖，可整目录拷走单独使用；也可只下载对应 Release 的压缩包。
> 共同的边界只有一条：**设备开机一律人工**，工具只负责生成工程、连接终端、下发配置、验证与备份。

---

## 📁 仓库结构 / Structure

```text
network/
├── README.md              # 本页：项目导航
├── LICENSE                # 全仓库许可（署名-非商业性使用）
├── ruijie/                # 项目一：锐捷 RGOS（GNS3）
│   ├── README.md          #   项目说明与快速开始
│   ├── SKILL.md           #   Agent 主提示词
│   ├── references/        #   参考文档 + 知识索引
│   └── scripts/           #   拓扑构建 / 连接 / 下发 / 验证
└── h3c/                   # 项目二：H3C Comware V7（HCL）
    ├── README.md          #   项目说明与快速开始
    ├── SKILL.md           #   Agent 主提示词（工作流 + 铁律 + 强制性清单）
    ├── webui/             #   项目索引 Web UI + 便携启动器
    ├── scripts/           #   工程生成 / 端口发现 / 下发 / 验证 / 备份 / 打包
    ├── references/        #   工作流、准则、8 卷 RS 知识库
    └── troubleshooting/   #   实战排错留档
```

## 🏷️ 版本与发布 / Releases

同一个仓库可以发布多个项目：**每个项目用自己的 tag 前缀**，互不覆盖。

| 项目 | Tag | Release |
| --- | --- | --- |
| 锐捷数据通信 | `ruijie-v1.0` | [Releases](../../releases/tag/ruijie-v1.0) |
| H3C 路由交换 | `h3c-v1.1` | [Releases](../../releases/tag/h3c-v1.1) |

- 新增项目时：新建 `<项目>/` 目录 → 打 `<项目>-vX.Y` tag → 发对应 Release（可挂该项目的 zip 附件）
- 各项目的 `CHANGELOG.md`（如有）只记录自己的版本历史，互不干扰

## 🚀 取用方式 / Usage

```bash
# 只要某一个项目（推荐按需克隆）
git clone --depth 1 --filter=blob:none --sparse https://github.com/baiqiuran520/network
cd network && git sparse-checkout set h3c      # 或 ruijie
```

或者直接下载对应 Release 的压缩包，解压即用，无需安装第三方依赖。

## 📜 许可 / License

全仓库采用 **署名-非商业性使用** 许可，详见 [LICENSE](./LICENSE)。各项目目录内附带同名副本，单独拷走时许可随之生效。

---

<div align="center">

**Made with ❤️ by [白虬髯 (Bai Qiuran)](https://github.com/baiqiuran520)**

</div>
