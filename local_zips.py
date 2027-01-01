"""读取 zips/ 目录中本地上传的插件包。

仓库中的大部分插件由 update_repo.py 根据 sources.txt 自动从 GitHub 生成。
zips/ 目录用于补充分发无法通过 sources.txt 自动生成的插件包（例如第三方
插件仓库），脚本会自动把它们转换成 Kodi/CoreELEC 插件库可以读取的
addons.xml 条目：

* 从 zip 中读取 addon.xml，得到插件 id 与 version；
* 在 addon.xml 的 metadata 扩展中写入 <path>zips/文件名.zip</path>。
  Kodi 会以仓库的 datadir 为基准下载该 zip（Kodi 19/20/21/22 均支持）；
* 把 <assets> 里的图标等资源解压到 zips/<id>/，并把资源路径改写为
  <id>/资源名，避免多个本地插件包的 icon.png 互相覆盖。
"""

from __future__ import annotations

import re
import shutil
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import NamedTuple

LOCAL_ZIPS_DIR = "zips"

_METADATA_POINT = "xbmc.addon.metadata"
_ADDON_ID_PATTERN = re.compile(r"[a-z0-9._-]+")


class LocalAddon(NamedTuple):
    addon_id: str
    version: str
    filename: str
    xml: str


def _find_addon_xml(names: list[str]) -> str:
    """在 zip 条目中定位层级最浅的 addon.xml。"""
    candidates = [name for name in names if name.rstrip("/").endswith("addon.xml")]
    if not candidates:
        raise ValueError("压缩包内找不到 addon.xml")
    return min(candidates, key=lambda name: (name.count("/"), len(name)))


def _dir_prefix(path: str) -> str:
    """返回 path 所在目录前缀（含结尾斜杠），无目录时返回空串。"""
    return path.rsplit("/", 1)[0] + "/" if "/" in path else ""


def _clean_asset_path(value: str) -> str | None:
    """规范化 <assets> 中的相对路径；拒绝绝对路径和 ..，防止 zip 路径穿越。"""
    raw = value.strip().replace("\\", "/")
    if not raw or "://" in raw or raw.startswith("/"):
        return None
    parts = [part for part in raw.split("/") if part not in ("", ".")]
    if not parts or any(part == ".." for part in parts):
        return None
    return "/".join(parts)


def _extract_assets(
    archive: zipfile.ZipFile,
    names: list[str],
    prefix: str,
    metadata: ET.Element,
    addon_id: str,
    zips_dir: Path,
) -> None:
    """提取 addon.xml <assets> 中的资源，并改写为 zips/<id>/... 的相对路径。"""
    assets = metadata.find("assets")
    if assets is None:
        return

    for child in assets:
        if not child.text:
            continue
        asset_path = _clean_asset_path(child.text)
        if asset_path is None:
            continue

        archive_path = prefix + asset_path
        if archive_path not in names:
            continue

        target = zips_dir / addon_id / asset_path
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(archive_path) as source, target.open("wb") as destination:
                shutil.copyfileobj(source, destination)
        except Exception as error:  # noqa: BLE001 - 资源失败不应影响插件本身
            print(f"⚠️ 提取资源失败 {archive_path}：{error}")
            continue

        # assetBasePath 是 zip 所在目录（zips/），因此这里加上插件 id 子目录，
        # 让资源地址变成 zips/<id>/<asset>，多个插件包之间不会冲突。
        child.text = f"{addon_id}/{asset_path}"


def build_entry(zip_path: Path, zips_dir: Path) -> LocalAddon:
    """读取一个本地 zip，生成可直接写入 addons.xml 的 <addon> 条目。"""
    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
        addon_xml_path = _find_addon_xml(names)
        prefix = _dir_prefix(addon_xml_path)
        root = ET.fromstring(archive.read(addon_xml_path))
        if root.tag != "addon":
            raise ValueError(f"addon.xml 根节点不是 <addon>：{root.tag}")

        addon_id = root.attrib.get("id", "").strip()
        version = root.attrib.get("version", "").strip()
        if not addon_id or not version:
            raise ValueError("addon.xml 缺少 id 或 version")
        if not _ADDON_ID_PATTERN.fullmatch(addon_id):
            raise ValueError(f"不合法的插件 ID：{addon_id}")

        metadata = root.find(f"./extension[@point='{_METADATA_POINT}']")
        if metadata is None:
            metadata = ET.SubElement(root, "extension", {"point": _METADATA_POINT})

        # 覆盖 addon.xml 中已有的 <path>，指向本仓库 zips/ 下的实际文件。
        for old_path in metadata.findall("path"):
            metadata.remove(old_path)
        path_element = ET.Element("path")
        path_element.text = f"{zips_dir.name}/{zip_path.name}"
        metadata.insert(0, path_element)

        _extract_assets(archive, names, prefix, metadata, addon_id, zips_dir)

    ET.indent(root, space="    ")
    return LocalAddon(
        addon_id=addon_id,
        version=version,
        filename=zip_path.name,
        xml=ET.tostring(root, encoding="unicode"),
    )


def scan(zips_dir: str = LOCAL_ZIPS_DIR) -> list[LocalAddon]:
    """扫描 zips/ 下所有 zip，返回可写入 addons.xml 的条目。

    单个损坏的 zip 只打印警告并跳过，不影响其他插件包和整次仓库更新。
    """
    directory = Path(zips_dir)
    if not directory.is_dir():
        return []

    entries: list[LocalAddon] = []
    seen: set[tuple[str, str]] = set()

    for zip_path in sorted(directory.glob("*.zip")):
        try:
            entry = build_entry(zip_path, directory)
        except Exception as error:  # noqa: BLE001 - 单个坏包不应中断整个仓库更新
            print(f"⚠️ 跳过本地插件包 {zip_path}：{error}")
            continue

        key = (entry.addon_id, entry.version)
        if key in seen:
            print(
                f"⚠️ 本地插件包 {zip_path.name} 与已有条目 "
                f"{entry.addon_id} v{entry.version} 重复，已跳过"
            )
            continue
        seen.add(key)

        expected_name = f"{entry.addon_id}-{entry.version}.zip"
        if zip_path.name != expected_name:
            print(f"提示：建议把 {zip_path.name} 重命名为 {expected_name}")

        print(f"📦 已读取本地插件包：{zip_path} -> {entry.addon_id} v{entry.version}")
        entries.append(entry)

    return entries
