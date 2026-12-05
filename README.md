# Repository caiwx86

## 仓库安装方式 1
1. Kodi-设置-插件-从 zip 安装，找到并安装repository.caiwx86-xxx.zip或repository.caiwx86.ghproxy-xxx.zip  

## 仓库安装方式 2
从 Release 下载插件仓库 zip 文件安装

## 仓库说明
- **repository.caiwx86**: 库中插件直接从 GitHub 原始链接下载
- **repository.caiwx86.ghproxy**: 库中插件从 gh-proxy.com 转发下载 (GitHub 访问不稳定的地区可以用这个)

## 插件安装
安装完仓库插件后，选择：
Kodi-设置-插件-从库安装-Kodi caiwx86 Addon Repository，即可浏览并安装所需插件。

## 本地上传插件包（zips/）
`zips/` 目录用于补充分发无法通过 `sources.txt` 自动生成的插件包（例如第三方插件仓库）。

- 将 zip 放到 `zips/`，推荐命名为 `<addon_id>-<version>.zip`；
- 运行 `python3 generate_repo.py`（或等待 GitHub Actions 自动更新）；
- 脚本会读取 zip 内的 `addon.xml`，自动在 `addons.xml` 中生成带
  `<path>zips/xxx.zip</path>` 的条目，CoreELEC / Kodi 即可从本仓库下载安装。

详见 [zips/README.md](zips/README.md)。

## 自动更新流程
- GitHub Actions 每小时运行一次（`.github/workflows/update_repo.yml`）；
- `update_repo.py` 用 `.update_state.json` 记录 Release / 分支 / ref 指纹，未变化时跳过下载；
- `generate_repo.py` 生成 `addons.xml`、`addons.xml.md5`、索引页和仓库 zip；
- 生成结果没有变化时不会产生提交，避免每小时空提交和二进制文件抖动。

## 注意事项

 - 仓库索引由 Actions 每小时更新；Kodi 客户端自身仍可能 24 小时才检查一次，可在仓库页手动触发更新。  
