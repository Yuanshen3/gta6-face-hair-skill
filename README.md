# GTA VI 换脸 / 换头发 —— AI Skill 与工具包

把「GTA VI（Xbox 包，Larp / Leonida 移植层）角色外观补丁」的完整过程打包成一个
Claude Code Skill：解析 `packs.rpf` 里的 0DRP 外观目录、同尺寸替换 zlib 流、
换脸 / 换头发特征标签、带守卫写入与还原。

> 本仓库只包含脚本与文档，**不包含任何游戏文件、游戏资源或 mod 文件**。
> 你需要自己拥有游戏本体。原始换脸 mod 由他人制作，见 [CREDITS.md](CREDITS.md)。

## 这是什么

- **AI Skill**：`SKILL.md` 是 Claude Code 的技能入口。把整个仓库目录放进
  `~/.claude/skills/gta6-face-hair-skill/`（或项目的 `.claude/skills/`），
  Claude 就会在遇到 GTA VI 换脸/换头发任务时加载它，并按里面的流程操作。
- **独立工具**：`scripts/` 下的 Python 脚本不依赖 Claude，也可以手工运行。

## 已验证环境

| 项目 | 值 |
| --- | --- |
| 游戏 | GTA VI v1.0.2.1（Xbox Series 包） |
| 移植层 | Larp v1.2.2（Leonida Continued / mandy 运行时未做本补丁验证） |
| 系统 | Windows 11 x64 |
| 目标资源 | `Ped Local General Swim (F)` 外观目录，流偏移 `0xA0F010` |

不同游戏版本的流偏移会变；用 `scripts/find_streams.py` + `extract_stream.py`
重新定位，详见 [docs/FORMAT.md](docs/FORMAT.md)。

## 当前配置（2026-12-07）

当前安装的是 **「泳装 ped 原版脸 + 曼迪的头发/头部特征」**：

- 18 个头部预设的三个特征标签（`0x2138FD87` / `0xEFE31ADC` / `0xFCB53480`）
  改为曼迪的值（`0x635D14DB` / `0x19FF0220` / `0xE89DFD0F`）；
- 共 54 处编辑、216 字节；zopfli 压缩后 36,392 B，槽长 37,178 B，补 786 个零字节；
- 头部绘制、脸 albedo/normal、眼睛全部保持原版。

完整常量、备份路径与哈希见 [docs/CONFIG.md](docs/CONFIG.md)。

## 快速开始

```bash
# 1. 关闭游戏，确认没有 larp / leonida 进程
# 2. 备份 packs.rpf（4,798,213,264 B），之后不要覆盖它

# 3. 提取目录
python -I scripts/extract_stream.py --archive <packs.rpf> --offset 0xA0F010 --out swim.bin

# 4. 查看头部预设与特征值
python -I scripts/inspect_catalogue.py --catalogue swim.bin

# 5. 生成目标（只换头发特征）
python -I scripts/build_patch.py hair --catalogue swim.bin --out target.bin

# 6. 先干跑，再写入
python -I scripts/apply_stream.py --archive <packs.rpf> --backup <backup.rpf> \
    --offset 0xA0F010 --slot 37178 --target target.bin --vanilla swim.bin --dry-run

# 7. 启动游戏目视确认
```

## 还原

```bash
python -I scripts/restore_stream.py --archive <packs.rpf> --backup <backup.rpf> \
    --offset 0xA0F010 --slot 37178
```

另有整包还原和完全原版还原两种方式，见 [docs/RESTORE.md](docs/RESTORE.md)。

## 文档

- [SKILL.md](SKILL.md) — Claude Code 技能说明（英文）
- [docs/FORMAT.md](docs/FORMAT.md) — RPF9 流槽规则与 0DRP v122 目录格式
- [docs/CONFIG.md](docs/CONFIG.md) — 当前配置、常量、备份与哈希
- [docs/RESTORE.md](docs/RESTORE.md) — 三种还原方式
- [CREDITS.md](CREDITS.md) — 原作者、移植层与工具来源

## 致谢

- 原始换脸 mod「露西亚替换曼迪」作者：**EdouardRichard**
  （<https://github.com/EdouardRichard>），经夸克/百度网盘发布；
- 移植层：**Larp**（<https://github.com/larpcity/larp>）、
  **Leonida Continued**（<https://github.com/ProjectLeonida/mandy>）；
- 游戏与全部游戏资源：© Rockstar Games。

## 免责声明

仅供个人在自己的游戏副本上学习与研究使用。请勿分发游戏文件或他人 mod 资源。
本仓库不提供、也不协助获取游戏本体。
