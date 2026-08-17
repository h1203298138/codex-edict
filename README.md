# Codex Edict · 三省六部制 Skill

这是一个面向 Codex 的原生 Skill 包。它把用户明确输入的朝廷口令映射为三省六部治理流程，保留中书规划、门下审核、尚书派发和六部执行的分权，不启动第二个 Agent 运行时。

## 特性

- 只在精确口令或规定前缀出现时触发，普通对话不进入朝议。
- 门下省是执行前的硬性审核关卡；封驳会退回中书省修订。
- `着<部门>办理：<任务>` 只固定执行部门，不绕过中书定界和门下审核。
- 默认使用 Python 标准库 SQLite 持久化任务、审批和审计事件。
- 不需要 Redis、MySQL、OpenClaw、常驻进程或 Web Dashboard。
- `新朝伊始` 会先归档再复位，不静默删除历史。

## 支持口令

| 用途 | 口令 |
| --- | --- |
| 启动体系 | `上朝` |
| 下达任务 | `朕有旨：<任务内容>` |
| 指定部门 | `着<部门>办理：<任务>` |
| 查看状态 | `启奏` / `有何进展` |
| 强制重审 | `门下省复审` |
| 紧急叫停 | `急递：停` |
| 初始化/复位 | `新朝伊始` |

## 一键安装（Windows）

安装命令会把仓库中的 Skill 目录链接到当前用户的 Codex Skill 目录。它不会安装 Python 包、启动服务或访问数据库。

```powershell
git clone https://github.com/h1203298138/codex-edict.git
Set-Location .\codex-edict
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

默认安装到：

```text
C:\Users\<用户名>\.codex\skills\sansheng-liubu
```

如果设置了 `CODEX_HOME`，则安装到 `$env:CODEX_HOME\skills\sansheng-liubu`。也可以指定目标目录：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -DestinationRoot "C:\path\to\codex\skills"
```

安装器使用目录 Junction 指向克隆目录，因此更新仓库后 Skill 内容会同步可见。删除克隆目录会使 Junction 失效；删除目标 Junction 只会取消 Skill 发现，不会删除仓库源码。

## 使用与持久化

新建 Codex 任务后通常会自动发现全局个人 Skill。首次使用时输入 `上朝`，再输入 `朕有旨：<任务>`。

本地账册默认位于仓库的 `state\court.db`，可读快照位于 `state\court-state.json` 和 `state\task-ledger.json`。这些文件属于本机运行态，不应提交到公共仓库；仓库只保留空快照作为初始化契约。

若确实需要跨机器共享任务账册，后续可以显式实现 MySQL 适配；Redis 只适合通知和分布式锁。当前版本不会读取或要求任何连接信息，也不会在 SQLite 不可用时静默切换后端。

## 验证

在仓库根目录运行：

```powershell
$env:PYTHONUTF8 = '1'
python -m unittest discover -s .\tests -v
& .\tests\test_install.ps1
```

状态脚本示例：

```powershell
$env:PYTHONUTF8 = '1'
python .\skills\sansheng-liubu\scripts\edict_state.py --root (Get-Location) init
python .\skills\sansheng-liubu\scripts\edict_state.py --root (Get-Location) report
```

## 目录说明

- `AGENTS.md`：触发表与运行边界。
- `skills/sansheng-liubu/SKILL.md`：Codex Skill 入口。
- `skills/sansheng-liubu/references/`：协议、角色和回奏模板。
- `skills/sansheng-liubu/scripts/`：命令解析与 SQLite 状态机。
- `config/`：角色、路由、政策和持久化配置。
- `docs/`：设计文档和实施计划。
- `tests/`：协议、状态机、安装器和 Skill 契约测试。

## 许可证

当前仓库未声明开源许可证。发布前请根据维护者意愿补充许可证文件。
