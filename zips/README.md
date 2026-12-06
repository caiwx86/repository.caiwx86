# zips/：本地上传插件包

这个目录用于存放无法通过 `sources.txt` 自动生成的插件包，例如第三方插件仓库、手工修改版等。
仓库更新脚本会自动读取这里的 zip，并把插件信息写入根目录的 `addons.xml` / `addons.xml.md5`，
Kodi / CoreELEC 安装本仓库后即可在插件列表里看到并下载安装。

## 使用方式

1. 把插件 zip 直接放到 `zips/` 目录（不要建子目录）；
2. 运行 `python3 generate_repo.py`，或等待 GitHub Actions 自动更新；
3. 脚本会读取 zip 内的 `addon.xml`，自动生成带
   `<path>zips/文件名.zip</path>` 的索引条目；
4. 更新 `addons.xml`、`addons.xml.md5` 和 `zips/index.html` 后提交即可。

## 上传要求

- zip 内必须包含 `addon.xml`，根节点需要 `id` 和 `version` 属性；
- 推荐文件名：`<addon_id>-<version>.zip`，例如 `repository.juku-1.0.1.zip`；
- 脚本会从 zip 的 `<assets>` 中提取图标等资源到 `zips/<addon_id>/`，
  并自动改写资源路径，避免多个插件包的 `icon.png` 互相覆盖；
- 单个损坏的 zip 只会被跳过并打印警告，不影响其他插件和整次更新。

## 当前插件

| 文件 | 插件 ID | 版本 | 说明 |
| --- | --- | --- | --- |
| `repository.juku-1.0.1.zip` | `repository.juku` | 1.0.1 | 巨库插件源（第三方仓库） |

> 注意：`zips/` 中由第三方提供的插件包未经审核，安装前请自行确认来源可信。
