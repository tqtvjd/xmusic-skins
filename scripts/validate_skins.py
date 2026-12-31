#!/usr/bin/env python3
"""校验 XMusic 皮肤索引与本地主题包目录结构。"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,47}$")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
ASSET_RE = re.compile(r"^assets/[a-z0-9_-]+\.(webp|png)$")
RAW_PREFIX = "https://raw.githubusercontent.com/tqtvjd/xmusic-skins/main/"
MAX_ZIP_BYTES = 8 * 1024 * 1024
VALID_STATUSES = {"available", "coming_soon", "deprecated"}


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def validate_iso8601(raw: str, ctx: str) -> None:
    try:
        normalized = raw.strip().replace("Z", "+00:00")
        datetime.fromisoformat(normalized)
    except ValueError as exc:
        fail(f"{ctx} releaseAt 不是合法 ISO-8601 时间: {raw!r} ({exc})")


def validate_package_dir(skin_id: str) -> dict:
    pkg_dir = ROOT / "packages" / skin_id
    manifest_file = pkg_dir / "manifest.json"
    if not manifest_file.is_file():
        fail(f"packages/{skin_id}/manifest.json 不存在")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    if manifest.get("schemaVersion") != 1:
        fail(f"packages/{skin_id}/manifest.json schemaVersion 必须为 1")
    if manifest.get("id") != skin_id:
        fail(f"packages/{skin_id}/manifest.json id 不匹配: {manifest.get('id')!r}")
    version = manifest.get("version")
    if not isinstance(version, int) or version < 1:
        fail(f"packages/{skin_id}/manifest.json version 非法: {version!r}")

    assets = manifest.get("assets") or {}
    if not isinstance(assets, dict):
        fail(f"packages/{skin_id}/manifest.json assets 必须为对象")
    for slot, rel_path in assets.items():
        if not isinstance(rel_path, str) or not ASSET_RE.match(rel_path):
            fail(f"packages/{skin_id} 资产路径不合法: {slot} -> {rel_path!r}")
        target = pkg_dir / rel_path
        if not target.is_file():
            fail(f"packages/{skin_id} 缺少资产文件: {rel_path}")
    return manifest


def validate_index(index_path: Path, is_template: bool = False) -> None:
    if not index_path.is_file():
        fail(f"找不到索引文件: {index_path}")
    data = json.loads(index_path.read_text(encoding="utf-8"))
    if data.get("schemaVersion") != 1:
        fail(f"{index_path.name}: schemaVersion 必须为 1")
    skins = data.get("skins")
    if not isinstance(skins, list):
        fail(f"{index_path.name}: skins 必须为数组")

    seen_ids: set[str] = set()
    for item in skins:
        if not isinstance(item, dict):
            fail(f"{index_path.name}: skins 条目必须为对象")
        skin_id = item.get("id", "")
        if not ID_RE.match(skin_id):
            fail(f"{index_path.name}: 非法 id {skin_id!r}")
        if skin_id in seen_ids:
            fail(f"{index_path.name}: 重复 id {skin_id!r}")
        seen_ids.add(skin_id)

        if skin_id == "default":
            continue

        name = item.get("name", "")
        if not isinstance(name, str) or not name.strip():
            fail(f"{index_path.name} [{skin_id}]: name 不能为空")
        version = item.get("version")
        if not isinstance(version, int) or version < 1:
            fail(f"{index_path.name} [{skin_id}]: version 必须为正整数")

        status = str(item.get("status", "available")).strip().lower()
        if status not in VALID_STATUSES:
            fail(f"{index_path.name} [{skin_id}]: 非法 status {status!r}")

        release_at = item.get("releaseAt")
        if release_at:
            validate_iso8601(str(release_at), f"{index_path.name} [{skin_id}]")

        preview_url = item.get("previewUrl")
        if preview_url:
            if not str(preview_url).startswith("https://"):
                fail(f"{index_path.name} [{skin_id}]: previewUrl 必须为 HTTPS")
            if str(preview_url).startswith(RAW_PREFIX):
                rel = str(preview_url)[len(RAW_PREFIX):]
                if not (ROOT / rel).is_file():
                    fail(f"{index_path.name} [{skin_id}]: previewUrl 指向的文件不存在: {rel}")

        if status == "available" and not is_template:
            download_url = str(item.get("downloadUrl", ""))
            sha256 = str(item.get("sha256", ""))
            size_bytes = item.get("sizeBytes")
            if not download_url.startswith("https://"):
                fail(f"{index_path.name} [{skin_id}]: available 状态必须提供 HTTPS downloadUrl")
            if not SHA256_RE.match(sha256):
                fail(f"{index_path.name} [{skin_id}]: available 状态 sha256 格式非法")
            if not isinstance(size_bytes, int) or not (1 <= size_bytes <= MAX_ZIP_BYTES):
                fail(f"{index_path.name} [{skin_id}]: sizeBytes 越界: {size_bytes!r}")

        pkg_dir = ROOT / "packages" / skin_id
        if pkg_dir.is_dir():
            manifest = validate_package_dir(skin_id)
            if manifest["version"] != version:
                fail(
                    f"{index_path.name} [{skin_id}]: 索引 version={version} 与 "
                    f"packages/{skin_id}/manifest.json version={manifest['version']} 不一致"
                )


def main() -> None:
    validate_index(ROOT / "skins.json", is_template=False)
    template = ROOT / "skins-spring.template.json"
    if template.is_file():
        validate_index(template, is_template=True)
    packages_dir = ROOT / "packages"
    if packages_dir.is_dir():
        for child in sorted(packages_dir.iterdir()):
            if child.is_dir():
                validate_package_dir(child.name)
    print("validate_skins: 全部校验通过。")


if __name__ == "__main__":
    main()
