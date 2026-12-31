# LibreTV 数据源使用说明

本仓库提供一套经过整理和校验、可直接导入 [LibreTV](https://github.com/LibreSpark/LibreTV) 的点播源与直播源配置。数据整理自公开开源项目，仅做格式转换和可用性校验，不托管、不制作任何视频内容。

## 文件清单

| 文件 | 内容 | 适用场景 |
| --- | --- | --- |
| `libretv-sources.json` | 推荐非成人点播源 23 个 + 直播源 25 个 | 最常用，直接作为订阅地址 |
| `libretv-sources-all.json` | 全部点播源 44 个（含成人源，已标记 `isAdult: true`）+ 非成人直播源 31 个 | 想一次导入全部源；默认成人过滤会跳过成人源 |
| `libretv-sources-adult.json` | 成人点播源 20 个 + 成人直播源 2 个 | 需要成人内容时单独使用 |
| `libretv-live.json` | 非成人直播源 31 个（纯直播订阅） | 只想要直播源 |
| `libretv-default-sources.json` | 推荐非成人点播源的 JSON 数组（23 个） | 用于 `DEFAULT_SOURCES` 环境变量 |
| `libretv-default-live-sources.json` | 推荐直播源的 JSON 数组（25 个） | 用于 `DEFAULT_LIVE_SOURCES` 环境变量 |

所有订阅文件都使用 LibreTV-SourceList JSON 格式（`version: 2`），同时包含 `sources` 与 `liveSources`。只写 `liveSources` 的 `libretv-live.json` 是纯直播订阅。

## 方式一：在 LibreTV 中填写订阅地址（推荐）

1. 把需要的 JSON 文件托管到任意可公开访问的 URL，例如 GitHub Raw、Gist、对象存储或静态托管。
2. 打开你的 LibreTV，进入 **设置 → 源管理 → 数据源订阅**。
3. 填入订阅地址并点击 **订阅**。点播源会自动勾选，直播源会自动启用。
4. 之后可以在订阅条目上点 **⟳** 手动同步，或设置自动刷新周期。

如果使用本仓库，推送到 GitHub 后订阅地址形如：

```text
https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-sources.json
```

把 `main` 替换成实际推送的分支名。例如当前工作区分支是 `Treasoni/hammerhead`，对应地址就是：

```text
https://raw.githubusercontent.com/Treasoni/libretv-config/Treasoni/hammerhead/libretv-sources.json
```

订阅由 LibreTV 服务端拉取，因此托管地址不需要配置 CORS；但地址必须直接返回 JSON，不能是 Base64 或压缩包装后的分享链接。

## 方式二：部署时用环境变量预置

适合自己部署、希望所有用户打开就能搜索的情况。把下面文件的内容作为环境变量值：

- `DEFAULT_SOURCES`：使用 `libretv-default-sources.json`（推荐非成人点播源，最多 50 个）
- `DEFAULT_LIVE_SOURCES`：使用 `libretv-default-live-sources.json`（推荐直播源）

例如在 `.env` 中写入单行 JSON：

```bash
DEFAULT_SOURCES='[{"name":"爱奇艺","url":"https://iqiyizyapi.com/api.php/provide/vod","detail":"https://iqiyizyapi.com","isAdult":false}]'
```

需要完整内容时，可以先把文件压缩成单行再复制：

```bash
python3 -c "import json; print(json.dumps(json.load(open('libretv-default-sources.json', encoding='utf-8')), ensure_ascii=False, separators=(',', ':')))"
python3 -c "import json; print(json.dumps(json.load(open('libretv-default-live-sources.json', encoding='utf-8')), ensure_ascii=False, separators=(',', ':')))"
```

也可以用 `DEFAULT_SUBSCRIPTIONS` 直接预置订阅链接，后续只需更新远端 JSON，无需重启容器：

```bash
DEFAULT_SUBSCRIPTIONS='["https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-sources.json"]'
```

## 成人内容说明

- `libretv-sources.json` 不包含成人源，适合直接分享。
- `libretv-sources-all.json` 包含成人源，但都标记了 `"isAdult": true`；LibreTV 默认开启“成人内容过滤”，导入时会跳过这些源。关闭过滤后才会参与搜索。
- `libretv-sources-adult.json` 是成人专用文件。LibreTV 的 `liveSources` 没有 `isAdult` 字段，所以成人直播源只放在这个文件里，名称为“初秋语 成人”“初秋语 成人直播”；不想看直播的可以在设置里单独停用。
- 所有源均来自第三方公开列表，请遵守你所在地区的法律法规，并自行判断内容合规性。

## 数据来源与整理规则

本次整理参考了 LibreTV Wiki 的数据源文档，并合并了以下公开项目：

- [LibreTV Wiki](https://libretv.is-an.org/wiki/Data-Sources.html)：订阅格式、字段限制与兼容规则
- [qist/tvbox](https://github.com/qist/tvbox)：TVBOX 配置中的 Apple CMS 点播源与 M3U 直播源
- [youhunwl/TVAPP](https://github.com/youhunwl/TVAPP)：TVBOX 接口列表与直播源列表
- [hafrey1/LunaTV-config](https://github.com/hafrey1/LunaTV-config)：LunaTV/MoonTV `api_site` 点播源
- [MajoSissi/animeko-source](https://github.com/MajoSissi/animeko-source)：Animeko 订阅源，全部是 `web-selector` 网页选择器格式，LibreTV 不支持直接导入，因此未纳入

整理时只保留 LibreTV 能直接使用的两类源：

- **点播源**：Apple CMS JSON 接口，支持 `{api}?ac=videolist&wd={关键词}` 搜索和 `{api}?ac=videolist&ids={vod_id}` 详情；TVBOX 的 Spider（`csp_*` / jar / js / py）、XML 接口和需要网页爬取的源会跳过。
- **直播源**：返回 `#EXTM3U` 的 M3U 列表；TXT 频道列表（`#genre#`）会跳过，`epg` 仅在可用时保留。

每个点播源都用搜索和详情接口验证过可返回播放地址，每个直播源都验证过返回 M3U；非 JSON、403/429/空结果、无播放地址、TLS 握手失败或页面不是播放流的源已排除。校验时间为 2026-12-31，源站后续可能变化。

## 常见问题

**Q：导入后为什么少了源？**
LibreTV 会按规则过滤：成人源在成人过滤开启时会被跳过；TVBOX 配置中的 Spider、XML、TXT 列表本来就不受支持；订阅文件最多导入 100 个点播源和 50 个直播源。用 `libretv-sources.json` 导入时正常会看到 23 个点播源和 25 个直播源。

**Q：某个源突然搜不到或播放失败？**
第三方源经常变更域名或临时失效。在设置里点该源的 **⚡ 测活**，或在首页搜索后看健康度徽章；LibreTV 会自动暂停连续失败的源，也可以手动停用或恢复。长期不可用的源需要更新远端订阅文件。

**Q：订阅文件能直接放 TVBOX 配置吗？**
LibreTV 的订阅地址也兼容 TVBOX 单仓配置，但本仓库已经转换成原生 LibreTV-SourceList 格式，导入结果更明确，不依赖 TVBOX 的 Spider 引擎。TVBOX 多仓配置（顶层是 `urls`）和 Base64 分享链接不支持直接作为订阅地址。

**Q：想继续整理新的数据源怎么办？**
本仓库提供可复用 skill：`skills/libretv-source-curation/`。可以告诉 Agent：

```text
用 libretv-source-curation 整理这些数据源：<链接或仓库地址>
```

整理后可用自带校验脚本检查生成的 JSON：

```bash
python3 skills/libretv-source-curation/scripts/validate_libretv_sources.py \
  libretv-sources.json libretv-sources-all.json \
  libretv-sources-adult.json libretv-live.json \
  libretv-default-sources.json libretv-default-live-sources.json
```

加上 `--probe` 可以重新联网测试点播搜索/详情和直播 M3U 可用性。探测失败可能是网络环境或源站临时问题，建议先查看具体报错再决定是否删除源。
