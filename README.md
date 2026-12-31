# LibreTV 数据源

本仓库提供可直接导入 [LibreTV](https://github.com/LibreSpark/LibreTV) 的点播源与直播源配置。数据整理自公开开源项目，仅做格式转换和可用性校验，不托管、不制作任何视频内容。

## 文件清单

| 文件 | 内容 | 适用场景 |
| --- | --- | --- |
| `libretv-sources.json` | 推荐非成人点播源 23 个 + 直播源 25 个 | 最常用，直接作为订阅地址 |
| `libretv-sources-all.json` | 全部点播源 44 个（含成人源，已标记 `isAdult: true`）+ 非成人直播源 31 个 | 想一次导入全部源；默认成人过滤会跳过成人源 |
| `libretv-sources-adult.json` | 成人点播源 20 个 + 成人直播源 2 个 | 需要成人内容时单独使用 |
| `libretv-live.json` | 非成人直播源 31 个（纯直播订阅） | 只想要直播源 |
| `libretv-default-sources.json` | 推荐非成人点播源的 JSON 数组（23 个） | 用于 `DEFAULT_SOURCES` 环境变量 |
| `libretv-default-live-sources.json` | 推荐直播源的 JSON 数组（25 个） | 用于 `DEFAULT_LIVE_SOURCES` 环境变量 |
| `libretv-settings.json` | 推荐非成人点播源 23 个 + 直播源 25 个的整机配置文件 | 直接在「配置导入导出 → 导入配置」上传 |
| `libretv-settings-all.json` | 全部点播源 44 个（含成人标记）+ 直播源 31 个的整机配置文件 | 直接在「配置导入导出 → 导入配置」上传 |
| `libretv-settings-adult.json` | 成人点播源 20 个 + 成人直播源 2 个的整机配置文件 | 成人专用整机配置，导入后关闭成人过滤 |

所有订阅文件都使用 LibreTV-SourceList JSON 格式（`version: 2`），同时包含 `sources` 与 `liveSources`。只写 `liveSources` 的 `libretv-live.json` 是纯直播订阅。`libretv-settings*.json` 则是 LibreTV 的整机备份格式（顶层名称为 `LibreTV-Settings`），只能用于「配置导入导出 → 导入配置」。

## 方式一：在 LibreTV 中填写订阅地址（推荐）

1. 打开你的 LibreTV，进入 **设置 → 源管理 → 数据源订阅**。
2. 填入下面任意一个订阅地址并点击 **订阅**：

```text
https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-sources.json
```

其他可选地址：

```text
https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-sources-all.json
https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-live.json
https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-sources-adult.json
```

3. 订阅后，点播源会自动勾选，直播源会自动启用。
4. 之后可以在订阅条目上点 **⟳** 手动同步，或设置自动刷新周期。

订阅由 LibreTV 服务端拉取，因此不需要配置 CORS；但地址必须直接返回 JSON，不能是 Base64 或压缩包装后的分享链接。订阅地址必须公网可访问。

### 国内网络与 GitHub 加速

`raw.githubusercontent.com` 在国内经常超时或无法访问。能不能直接订阅，取决于部署 LibreTV 的服务器/容器所在网络：

- **海外部署**：优先直接使用上面的 GitHub Raw 地址。
- **国内服务器**：优先使用 jsDelivr 镜像（已验证返回 JSON）：

```text
https://cdn.jsdelivr.net/gh/Treasoni/libretv-config@main/libretv-sources.json
```

- 如果 jsDelivr 也不可达，可以使用 GitHub 加速前缀。格式是「加速前缀 + 完整 Raw 地址」，以下地址已验证可用：

```text
https://gh-proxy.com/https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-sources.json
https://ghproxy.net/https://raw.githubusercontent.com/Treasoni/libretv-config/main/libretv-sources.json
```

- 以下前缀测试时出现 TLS 握手失败/不可达，暂不建议作为首选：`https://github.moeyy.xyz/`、`https://mirror.ghproxy.com/`。

把地址末尾的 `libretv-sources.json` 换成 `libretv-sources-all.json`、`libretv-live.json` 或 `libretv-sources-adult.json`，即可订阅其他文件。

注意：LibreTV 是**服务端拉取订阅**，要在部署 LibreTV 的服务器/容器里测试，不是只看浏览器能否打开。`curl -L <地址>` 返回以 `{"name":...` 开头的 JSON 才可用；如果返回 HTML、403、超时，或导入时报「格式不正确」，通常是加速地址返回了错误页或被限流，换一个地址即可。第三方加速服务可能限流或变更，长期使用建议优先 jsDelivr 或自行托管。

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

## 方式三：导入整机配置文件（本地文件，无需托管）

如果你不想把 JSON 托管到公网，可以直接导入整机配置文件：

1. 打开 LibreTV，进入 **设置 → 数据 → 配置导入导出 → 导入配置**。
2. 选择 `libretv-settings.json`（推荐）或 `libretv-settings-all.json`。
3. 确认覆盖后页面会自动刷新，点播源、直播源和偏好设置会一次性导入。

注意：`libretv-settings*.json` 是整机配置文件，会覆盖当前设备上的配置；`libretv-sources*.json`、`libretv-default-*.json` 是数据源列表，不能从这个入口导入，上传时会报「不是 LibreTV 的配置文件」或「配置文件格式不正确」。

## 成人内容说明

- `libretv-sources.json` 不包含成人源，适合直接分享。
- `libretv-sources-all.json` 包含成人源，但都标记了 `"isAdult": true`；LibreTV 默认开启“成人内容过滤”，导入时会跳过这些源。关闭过滤后才会参与搜索。
- `libretv-sources-adult.json` 是成人专用文件。LibreTV 的 `liveSources` 没有 `isAdult` 字段，所以成人直播源只放在这个文件里，名称为“初秋语 成人”“初秋语 成人直播”；不想看直播的可以在设置里单独停用。
- 所有源均来自第三方公开列表，请遵守你所在地区的法律法规，并自行判断内容合规性。

## 常见问题

**Q：导入后为什么少了源？**
LibreTV 会按规则过滤：成人源在成人过滤开启时会被跳过；TVBOX 配置中的 Spider、XML、TXT 列表本来就不受支持；订阅文件最多导入 100 个点播源和 50 个直播源。用 `libretv-sources.json` 导入时正常会看到 23 个点播源和 25 个直播源。

**Q：某个源突然搜不到或播放失败？**
第三方源经常变更域名或临时失效。在设置里点该源的 **⚡ 测活**，或在首页搜索后看健康度徽章；LibreTV 会自动暂停连续失败的源，也可以手动停用或恢复。长期不可用的源需要更新远端订阅文件。

**Q：订阅文件能直接放 TVBOX 配置吗？**
LibreTV 的订阅地址也兼容 TVBOX 单仓配置，但本仓库已经转换成原生 LibreTV-SourceList 格式，导入结果更明确，不依赖 TVBOX 的 Spider 引擎。TVBOX 多仓配置（顶层是 `urls`）和 Base64 分享链接不支持直接作为订阅地址。

**Q：为什么导入 `libretv-sources.json` 时报「不是 LibreTV 的配置文件」？**
「配置导入导出 → 导入配置」只接受 `libretv-settings*.json` 这种整机备份文件。`libretv-sources.json` 是数据源订阅文件，应填到「设置 → 源管理 → 数据源订阅」的 URL 输入框里；不想托管 URL 时，改用 `libretv-settings.json` 通过「导入配置」上传。

## 数据来源

主要影视源来自以下两个 GitHub 项目，已固定在 `upstreams.json` 中（包含分支、当前快照 commit 和具体文件路径）：

| 项目 | 主要角色 | 贡献情况 |
| --- | --- | --- |
| [hafrey1/LunaTV-config](https://github.com/hafrey1/LunaTV-config) | **点播主源** | 推荐点播源 21/23，全量点播源 40/44，成人点播源 18/20 |
| [youhunwl/TVAPP](https://github.com/youhunwl/TVAPP) | **直播主源** | 推荐直播源 21/25，全量直播源 27/31；另补充 1 个点播源（分享爬虫） |
| [qist/tvbox](https://github.com/qist/tvbox) | 补充源 | 提供星光4K、森林资源、魔法资源、4 个独有直播源与 2 个成人直播源；其余条目与上面两个项目有重叠 |
| [MajoSissi/animeko-source](https://github.com/MajoSissi/animeko-source) | 不兼容 | 全部是 `web-selector` 网页选择器格式，LibreTV 不支持直接导入，未纳入 |

参考文档：[LibreTV Wiki](https://libretv.is-an.org/wiki/Data-Sources.html)。

以后更新数据源时，直接从 `upstreams.json` 中固定的仓库和文件路径拉取最新版本，再用 `skills/libretv-source-curation/` 的整理和校验流程重新生成 `libretv-sources*.json` 与 `libretv-settings*.json`。`pinned_commit` 是本次整理的快照基线，更新时以各仓库默认分支最新提交为准。

整理时只保留 LibreTV 能直接使用的两类源：

- **点播源**：Apple CMS JSON 接口，支持 `{api}?ac=videolist&wd={关键词}` 搜索和 `{api}?ac=videolist&ids={vod_id}` 详情；TVBOX 的 Spider（`csp_*` / jar / js / py）、XML 接口和需要网页爬取的源会跳过。
- **直播源**：返回 `#EXTM3U` 的 M3U 列表；TXT 频道列表（`#genre#`）会跳过，`epg` 仅在可用时保留。

每个点播源都用搜索和详情接口验证过可返回播放地址，每个直播源都验证过返回 M3U；非 JSON、403/429/空结果、无播放地址、TLS 握手失败或页面不是播放流的源已排除。校验时间为 2026-12-31，源站后续可能变化。
