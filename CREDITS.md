# 致谢与来源

## 原始 mod（脸 / 头发资源）

- **名称**：露西亚替换曼迪（`change-lucia-to-mandy.zip`，约 4.3 GB）
- **作者**：**EdouardRichard**
  - GitHub：<https://github.com/EdouardRichard>
  - 发布方式：夸克网盘 / 百度网盘；下载链接写在作者 EDITH 与 EzTest 两个
    GitHub 项目 README 的顶部（作者原话：「这两个 github 项目跟 GTA 无关，
    厚颜无耻引个流」）。
  - 作者说明：理论上所有移植版都支持，当时只在 Darner 版本上测试过。
- 本仓库 **不包含** 该 mod 的任何文件，也不重新分发它的网盘内容。
  本仓库里的「曼迪」外观常量（头预设 `0xFA6697A9`、三个特征值、脸/眼纹理哈希）
  是在使用者自己的游戏副本上、基于已安装的该 mod 读取出来的，仅用于把同一
  改动工具化复现。

## 移植层

- **Larp** —— Xbox Series → Windows 的 D3D12 移植层，v1.2.2 用于本次验证。
  - <https://github.com/larpcity/larp>（原 `gamingwithhomie/larp`）
- **Leonida Continued / mandy** —— 另一套移植运行时，用于对照。
  - <https://github.com/ProjectLeonida/mandy>
- 本仓库的脚本不修改、不包含上述项目的代码或二进制。

## 游戏

- **Grand Theft Auto VI** © Rockstar Games。全部游戏资源、角色与名称归
  Rockstar Games 所有。本仓库不包含任何游戏文件。

## 工具与文档

- 脚本、格式分析与文档：**Yuanshen3**（<https://github.com/Yuanshen3>），
  在 Claude Code 协助下完成。
- 格式参考：`rpf9-explorer`（<https://github.com/breadbbbb/rpf9-explorer>）——
  仅作为 RPF9 结构的一般性参考，本仓库的解析代码为独立实现。

## 许可

本仓库的代码与文档以 MIT 许可发布（见 [LICENSE](LICENSE)）。该许可不适用于
游戏资源、原始 mod 资源或上述第三方项目。
