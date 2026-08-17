# 三省六部协议细则

## 触发优先级

先匹配精确命令，再匹配带内容的前缀；不完整或未知命令作为普通消息处理：

| 命令 | 解析结果 | 后续动作 |
| --- | --- | --- |
| `上朝` | `court_start` | 初始化账册并启用朝议 |
| `朕有旨：<内容>` | `create_task` | 建立普通任务 |
| `着<部>办理：<内容>` | `create_task` | 建立定向任务 |
| `启奏` / `有何进展` | `report` | 读取账册并回报 |
| `门下省复审` | `review` | 冻结并复核 |
| `急递：停` | `pause` | 保存恢复点并暂停 |
| `新朝伊始` | `reset` | 确认后归档复位 |

允许的定向部门只有礼部、户部、兵部、刑部、工部和吏部。

## 状态与门槛

九个主状态是：`Pending`、`Taizi`、`Zhongshu`、`Menxia`、`Assigned`、`Doing`、`Review`、`Done`、`Cancelled`。暂停不是第十个状态，而是保留 `resume_state` 的覆盖标记。

允许的主路径为：

```text
Pending -> Taizi -> Zhongshu -> Menxia -> Assigned -> Doing -> Review -> Done
```

门下封驳是 `Menxia -> Zhongshu`，必须增加审议轮次和封驳理由。除封驳外，不允许倒退或越级。定向办理只固定部门，不改变门下关卡。

## 持久化约定

- `state/court.db` 是事实来源；`court-state.json` 和 `task-ledger.json` 是快照。
- 状态改变、审批记录和审计事件必须同一事务提交。
- 请求 ID 幂等，重复的旨意不会重复建任务。
- `启奏` 只读取持久化数据，不凭当前上下文猜测状态。
- 复位先把任务、事件和审批导出到 `state/archive/`，然后清空活动账册。

