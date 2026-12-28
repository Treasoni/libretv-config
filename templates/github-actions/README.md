# 项目的 GitHub Actions CI

将 `.github/workflows/atk-ci.yml` 和 `.ai/ci/` 一起提交。默认分支收到推送，或有人创建、重新打开 PR、向 PR 推送新提交时，工作流会在 Ubuntu 上运行通用检查。工作流进入默认分支后，还可以从 GitHub 的 Actions 页面手动运行。普通开发分支在创建 PR 前推送时，检查可能显示为跳过。

## 查看检查结果

- **Agent 配置**。工作流在临时检出中运行 `sync` 和 `check`，并检查 Git 变动。如果漏交了路由表等生成文件，在本地运行 `python3 .ai/agent.py sync`，核对 `git status`，只提交项目需要的改动。
- **安全扫描**。平衡模式使用 `--project`。疑似凭证或扫描异常会让检查失败，其他风险只警告。报告列出文件位置和规则，不显示匹配的内容。CI 不自动修改仓库。
- **项目检查**。默认跳过。仅修改 `.ai/verification.json` 不会开启项目检查。通用配置检查仍会核对清单格式。按平台配置的命令必须包含 `linux` 或 `default`。

## 启用项目检查

在项目根目录操作。若已有 `.github/actions/atk-project-setup/action.yml`，项目检查已启用，提交工作流前请先审阅该文件和检查清单。首次启用时选择一个示例，按项目的目录、工具版本和依赖管理方式调整。

| 示例 | 环境准备 | 执行的检查 |
| --- | --- | --- |
| [Python](examples/python/action.yml) | 使用工作流提供的 Python 3.12。若根目录有 `requirements.txt` 则安装其中的依赖 | [用 unittest 发现 tests 目录下的测试](examples/python/verification.json) |
| [Node.js](examples/nodejs/action.yml) | 使用 Node.js 24，按根目录的 `package-lock.json` 运行 `npm ci` | [运行 package.json 定义的 npm test](examples/nodejs/verification.json) |
| [Go](examples/go/action.yml) | 按根目录的 `go.mod` 选择 Go 版本并下载依赖 | [运行 go test ./...](examples/go/verification.json) |

1. 将所选示例中 `verification.json` 的检查项合并到 `.ai/verification.json` 的 `checks` 数组。保留现有检查，每项名称必须唯一。启用后，清单中的所有命令都会在 CI 中执行。
2. 在可信的本地环境准备好依赖，再运行 `python3 .ai/agent.py verify`。首次克隆先运行 `python3 .ai/agent.py sync`。
3. 把同一示例的 `action.yml` 复制到 `.github/actions/atk-project-setup/action.yml`。如该文件已存在，请先审阅并合并必要步骤。只在这个组合 Action 中准备环境，工作流随后会调用 `verify`。
4. 将项目的 `action.yml` 和更新后的 `.ai/verification.json` 一起提交。检查清单为空、依赖安装失败或任一检查失败，都会使已启用的项目检查失败。

项目维护自己的环境准备步骤和检查清单。请勿把凭证写入命令或日志。要停用项目检查，可从上述启用路径移走组合 Action 并提交变更，本地仍可使用 `verify`。CI 不生成本机开发或发布工作流的验收记录。
