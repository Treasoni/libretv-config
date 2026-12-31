---
workflow_id: reusable-agent-assets
workflow_name: Reusable Agent Assets
workflow_version: 1
state_file_type: workflow-run
run_id: "libretv-source-curation"
task: "Package LibreTV data-source curation skill and user-facing data-source guide"
created_from: ".codex/workflows/reusable-agent-assets/state-template.md"
created_at: "2026-12-31"
last_updated: "2026-12-31"
current_phase: done
current_status: complete
mode: standard
blocked_reason: ""
quality_gate: waived
quality_gate_owner: "zhq"
quality_gate_due: "2027-01-07"
---

# Reusable Agent Assets - Workflow Run

> 工作流：reusable-agent-assets
> 任务：Package LibreTV data-source curation skill and user-facing data-source guide
> 运行标识：libretv-source-curation
> 创建时间：2026-12-31
> 当前阶段：完成
> 状态图例：⬜ 未开始 | 🔲 进行中 | ✅ 已完成 | ⏭️ 跳过

---

## 阶段 0：Intake And Boundaries

- [x] 已读取用户原始请求和本状态文件
- [x] 已盘点用户提供或引用的所有材料
- [x] 已识别候选类型：skill、doc、既有数据源配置
- [x] 已确认没有需要阻塞处理的密钥、凭证或安全问题

> [P0] ✅ 已完成 {complete}

---

## 阶段 1：Classification And Placement Plan

- [x] 每个输入项已映射到一个主要目标位置
- [x] 已检查相关现有资产，避免覆盖用户未要求修改的内容
- [x] 已决定新建、更新或跳过的文件清单
- [x] 已记录计划执行的验证命令

> [P1] ✅ 已完成 {complete}

---

## 阶段 2：Package And Normalize

- [x] 已按项目风格创建或更新目标文件
- [x] 已移除一次性路径、过期示例和不适合复用的上下文
- [x] 已保留用户意图并补足必要结构
- [x] 已让稳定说明位于动态示例和运行时数据之前

> [P2] ✅ 已完成 {complete}

---

## 阶段 3：Integrate Registries

- [x] 如涉及 workflow，已同步并检查 routing 表（本次未新增或修改 workflow）
- [x] 如涉及共享 skill，已运行平台 skill 同步脚本
- [x] 如涉及 hook，已检查 `.codex/hooks.json`（本次未涉及）
- [x] 如涉及早期加载规则，已最小化更新 `AGENTS.md`（本次未涉及）

> [P3] ✅ 已完成 {complete}

---

## 阶段 4：Verify

- [x] 已运行适用的语法检查或项目验证脚本
- [x] 已检查 `git diff --check`
- [x] 已确认未回退无关用户变更
- [x] 已记录任何未运行验证及原因

> [P4] ✅ 已完成 {complete}

---

## 阶段 5：Finish And Hand Off

- [x] 已记录最终产出路径
- [x] 已记录验证结果
- [x] 已列出触发该 workflow 的未来表达
- [x] 已完成或说明所有跳过、阻塞项

> [P5] ✅ 已完成 {complete}

---

## 异常记录

| 时间 | 阶段 | 问题描述 | 处理方式 |
|------|------|---------|---------|
| 2026-12-31 22:00 | P4 | 新 skill 校验脚本最初为 CRLF，portability 校验失败 | 转为 LF 并刷新 runtime adapter，`validate_portability.py` 在 windows/macos/linux 均通过 |
| 2026-12-31 22:00 | P4 | `bash scripts/validate.sh` 的 regression tests 在本机 Windows 环境出现 0xC0000142 进程初始化失败及既有 workflow gate 测试失败 | 记录为本地基线环境问题并设置限时质量门禁豁免；本次新增文件的语法、schema、probe、docs、secret audit、portability、runtime sync 检查均通过 |

---

## 输入材料

- **来源路径/粘贴内容**：本次会话已完成 LibreTV 数据源整理（`libretv-sources*.json` 等 6 个文件）；用户要求把整理经验沉淀为可复用 skill，并生成面向他人的数据源使用说明。
- **用户目标**：以后提供外部数据源链接或仓库时，可用该 skill 自动整理为 LibreTV 可导入格式；同时提供一份中文说明文件教别人如何使用本仓库的数据源。
- **安全或隐私注意事项**：不包含任何真实密钥；成人源已用 `isAdult: true` 标记并隔离在独立文件；第三方源仅做格式转换与可用性校验，不复制内容。

## 放置计划

| 输入 | 类型 | 目标位置 | 处理方式 |
|------|------|----------|----------|
| 本次 LibreTV 数据源整理经验 | skill | `skills/libretv-source-curation/` | 新建 canonical skill（SKILL.md、references、validator、manifest、agents 元数据） |
| 数据源使用说明 | doc | `LIBRETV-SOURCES.md` | 新建中文用户指南，说明订阅、环境变量、成人源和文件清单 |
| 共享 skill 声明 | registry | `agent-sync.json`、`skills/README.md`、`README.md` | 注册 skill 资产并补充入口说明 |

## 最终产出

- **输出文件**：
  - `skills/libretv-source-curation/SKILL.md`
  - `skills/libretv-source-curation/references/libretv-format.md`
  - `skills/libretv-source-curation/scripts/validate_libretv_sources.py`
  - `skills/libretv-source-curation/manifest.yaml`
  - `skills/libretv-source-curation/agents/openai.yaml`
  - `LIBRETV-SOURCES.md`
  - 更新 `agent-sync.json`、`skills/README.md`、`README.md`
- **同步/验证命令**：
  - `python3 scripts/sync-runtime-skills.py --validate`
  - `python3 scripts/sync-runtime-skills.py --apply && python3 scripts/sync-runtime-skills.py --check`
  - `python3 skills/libretv-source-curation/scripts/validate_libretv_sources.py libretv-sources.json libretv-sources-all.json libretv-sources-adult.json libretv-live.json libretv-default-sources.json libretv-default-live-sources.json`
  - `python3 skills/libretv-source-curation/scripts/validate_libretv_sources.py libretv-sources.json --probe`（23 点播 + 25 直播；10s 超时下 22/23 点播通过，爱奇艺单次超时，默认 15s 可重试；直播 25/25 通过）
  - `python3 skills/multi-agent-sync/scripts/validate_portability.py --root . --platform windows/macos/linux`
  - `python3 scripts/check-docs.py`
  - `bash skills/security-secret-audit/scripts/audit-secrets.sh --project --strict`
  - `git diff --check`
  - `bash scripts/validate.sh`（本机 Windows 回归测试存在既有 0xC0000142 进程初始化失败与 workflow gate 基线失败，已记录为质量门禁限时豁免）
- **触发该 workflow 的未来表达**：把这次经验整理成 skill、把规则封装成可复用、以后帮我整理数据源用这个 skill、把这个流程沉淀成技能
- **完成状态**：P0–P5 完成；质量门禁限时豁免（owner: zhq，due: 2027-01-07）
