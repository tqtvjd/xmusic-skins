# XMusic Skins

XMusic 远程主题皮肤索引与资源包仓库。

## 目录结构

```text
xmusic-skins/
├── .github/workflows/
│   ├── validate-skins.yml   # Push / PR 自动校验 skins.json 与 packages/
│   └── publish-skin.yml     # 一键打包上传 Release，并可选开放到 skins.json
├── packages/
│   └── spring-2027/         # 春节主题源目录（manifest.json + assets/*.webp）
├── previews/
│   └── spring-2027-v7.webp  # 与 skins.json 同域的高速预览缩略图
├── scripts/
│   ├── validate_skins.py    # 索引与皮肤包完整性校验
│   └── package_skin.py      # 严格根目录 ZIP 打包与自动回填 sha256/sizeBytes
├── skins.json               # 客户端拉取的正式索引
└── skins-spring.template.json
```

## 运营与开闸流程（全自动，零手算）

1. **平时联调 / 预告**：
   - 将 `skins.json` 保持为仅默认主题，或复制 `skins-spring.template.json` 到 `skins.json` 展示「春节限定 + 倒计时」（此时 `status: "coming_soon"` 无法提前下载）。
   - 在 GitHub Actions 运行 **Publish Skin Package**（`skin_id: spring-2027`，**取消勾选** `publish_to_index`），即可提前把 `spring-2027-v7.zip` 自动打包上传到 Release，不影响线上列表。
2. **春节前一天正式开放**：
   - 在 GitHub Actions 运行 **Publish Skin Package**（`skin_id: spring-2027`，**勾选** `publish_to_index`），工作流会自动完成校验、打包上传 Release、回填 `sha256` / `sizeBytes` 并将 `skins.json` 切换为 `available` 后提交推送，全网客户端立即可下载。
