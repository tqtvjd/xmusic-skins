#!/usr/bin/env python3
"""将 packages/<skin_id>/ 打包为严格根目录 ZIP，并可选更新 skins.json。"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IGNORED_NAMES = {".DS_Store", "Thumbs.db"}
MAX_ZIP_BYTES = 8 * 1024 * 1024


def package_skin(skin_id: str, out_dir: Path) -> tuple[Path, int, str, int]:
    pkg_dir = ROOT / "packages" / skin_id
    manifest_file = pkg_dir / "manifest.json"
    if not manifest_file.is_file():
        raise FileNotFoundError(f"找不到 {manifest_file}")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    version = int(manifest["version"])

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_name = f"{skin_id}-v{version}.zip"
    zip_path = out_dir / zip_name

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for file_path in sorted(pkg_dir.rglob("*")):
            if not file_path.is_file():
                continue
            if file_path.name in IGNORED_NAMES or "__MACOSX" in file_path.parts:
                continue
            arcname = file_path.relative_to(pkg_dir).as_posix()
            zf.write(file_path, arcname=arcname)

    size_bytes = zip_path.stat().st_size
    if size_bytes > MAX_ZIP_BYTES:
        raise ValueError(f"{zip_name} 大小 {size_bytes} 超过 8 MB 安全上限")

    sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    return zip_path, version, sha256, size_bytes


def update_skins_index(skin_id: str, version: int, sha256: str, size_bytes: int) -> None:
    index_path = ROOT / "skins.json"
    index_data = json.loads(index_path.read_text(encoding="utf-8"))
    template_path = ROOT / "skins-spring.template.json"
    template_entry = None
    if template_path.is_file():
        tpl = json.loads(template_path.read_text(encoding="utf-8"))
        template_entry = next((s for s in tpl.get("skins", []) if s.get("id") == skin_id), None)

    tag = f"{skin_id}-v{version}"
    download_url = f"https://github.com/tqtvjd/xmusic-skins/releases/download/{tag}/{skin_id}-v{version}.zip"
    preview_rel = f"previews/{skin_id}-v{version}.webp"
    preview_url = (
        f"https://raw.githubusercontent.com/tqtvjd/xmusic-skins/main/{preview_rel}"
        if (ROOT / preview_rel).is_file()
        else None
    )
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    skins = index_data.setdefault("skins", [])
    existing = next((s for s in skins if s.get("id") == skin_id), None)
    if existing is None:
        existing = dict(template_entry) if template_entry else {"id": skin_id, "name": skin_id}
        skins.append(existing)

    existing["version"] = version
    existing["status"] = "available"
    existing["downloadUrl"] = download_url
    existing["sha256"] = sha256
    existing["sizeBytes"] = size_bytes
    existing["updatedAt"] = now_iso
    if preview_url:
        existing["previewUrl"] = preview_url

    index_data["generatedAt"] = now_iso
    index_path.write_text(json.dumps(index_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="打包 XMusic 皮肤 ZIP")
    parser.add_argument("--skin-id", required=True, help="皮肤 ID（packages/<skin-id>）")
    parser.add_argument("--out-dir", default="dist", help="输出目录")
    parser.add_argument("--update-index", action="store_true", help="将 skins.json 对应条目更新为 available")
    args = parser.parse_args()

    zip_path, version, sha256, size_bytes = package_skin(args.skin_id, ROOT / args.out_dir)
    if args.update_index:
        update_skins_index(args.skin_id, version, sha256, size_bytes)

    print(f"ZIP={zip_path}")
    print(f"TAG={args.skin_id}-v{version}")
    print(f"VERSION={version}")
    print(f"SIZE_BYTES={size_bytes}")
    print(f"SHA256={sha256}")


if __name__ == "__main__":
    main()
