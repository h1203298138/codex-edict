---
name: sansheng-liubu
description: Use when Codex receives the exact 三省六部 commands `上朝`, `朕有旨：`, `着<部>办理：`, `启奏`, `有何进展`, `门下省复审`, `急递：停`, or `新朝伊始` and must govern work through local state, mandatory review, and controlled execution.
---

# 三省六部制

## 核心规则

只在用户消息精确匹配本 Skill 的口令或前缀时触发。普通消息不进入朝议，不主动套用角色流程。

这是 Codex 内的治理协议，不是第二个 Agent 运行时：不要启动 OpenClaw、Redis、MySQL、常驻进程或 Web Dashboard。使用 bundled `edict_state.py` 读写 `state/court.db`，并保留 JSON 快照。

**门下省是硬性关卡。** 任何实现、安装、外发、生产变更或权限变更，都必须先形成计划并得到门下省准奏；门下省封驳时冻结后续执行并退回中书省。

## 口令处理

1. `上朝`：运行 `init`，加载 `config/` 和现有账册，输出文字版当前状态。
2. `朕有旨：<任务>`：运行 `create`，然后依次执行太子分拣、中书规划、门下审核、尚书派发、六部工作和中书回奏。
3. `着<部>办理：<任务>`：创建带固定部门的任务。只跳过尚书自动选部，不跳过中书定界或门下审核。
4. `启奏` / `有何进展`：运行 `report`，汇报持久化账册中的状态、审批、证据、阻塞和下一步。
5. `门下省复审`：暂停待复审任务的后续流转，重新检查计划或结果；准奏才可进入尚书，封驳则回中书。
6. `急递：停`：针对当前任务运行 `pause`，保留恢复状态和现场证据。
7. `新朝伊始`：先运行 `report` 展示未结任务，明确请求确认；确认后才运行 `reset`，归档并重建空白活动账册。

## 标准流转

```text
Pending -> Taizi -> Zhongshu -> Menxia
                         |          |
                         |          +-- reject -> Zhongshu
                         +------------- approve -> Assigned -> Doing -> Review -> Done
```

太子只分拣，中书只规划，门下只审核，尚书只派发/汇总，六部只执行授权子任务。不要让一个角色同时批准并审查自己的改动。

## 状态 CLI

在项目根目录执行以下命令；运行 Python 前先设置 `$env:PYTHONUTF8 = '1'`。将 `<root>` 替换为 `E:\my_workspace\codex-edict`，将 `<task-id>` 和 `<request-id>` 替换为实际值：

```powershell
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> init
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> create --request-id <request-id> --title "<任务>"
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> create --request-id <request-id> --title "<任务>" --department "兵部"
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> report
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> transition <task-id> Taizi --actor "太子" --note "分拣完成"
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> review <task-id> --approved --note "准奏"
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> pause <task-id> --note "用户叫停"
python <root>\skills\sansheng-liubu\scripts\edict_state.py --root <root> resume <task-id> --note "用户恢复"
```

每次写入必须检查 JSON 输出和退出码；失败时不得报告已完成。详细角色边界见 `references/roles.md`，口令和状态契约见 `references/protocol.md`，回报格式见 `references/templates.md`。

## 安全边界

- 不展示或写入模型内部推理，只记录决策摘要和可验证证据。
- 删除、外发、依赖安装、生产变更、权限变更和付费操作必须在执行前请求用户确认。
- `新朝伊始` 默认归档，不删除历史；任何清空动作都要先确认。
- MySQL 和 Redis 仅是未来可选后端，不填写、不猜测、不索取连接凭据。

