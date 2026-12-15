# 筛选与二改对照

核验时间（UTC）：2026-12-15T11:44:24.585Z。约束为仓库星标严格少于 50，0–49 星有效。

先通过网页搜索发现仓库，再使用 GitHub REST API 读取实时仓库元数据、默认分支提交和完整文件树。已核验的 6 个库如下；这是有界候选清单，不声称穷尽 GitHub。

| 仓库 | 星标 | 许可证初筛 | 选取情况 |
|---|---:|---|---|
| [SkillMedev/skills](https://github.com/SkillMedev/skills) | 30 | MIT | 选取会议、表格、SOP 三个办公 Skill |
| [xcl2005/github-skill-curator](https://github.com/xcl2005/github-skill-curator) | 1 | MIT | 选取搜索流程，作为附带工具 |
| [aka-kika/akakika-skills](https://github.com/aka-kika/akakika-skills) | 12 | MIT | 主要是开发、设计与项目维护；本次办公交付未采用 |
| [chann/skills](https://github.com/chann/skills) | 0 | MIT | 偏开发工作流，本次未采用 |
| [ctxr-dev/skill-code-review](https://github.com/ctxr-dev/skill-code-review) | 1 | MIT | 偏代码审查，本次未采用 |
| [skillmds/SkillMD](https://github.com/skillmds/SkillMD) | 43 | MIT | 偏 Skill 工具链，本次未采用 |

另见 googs1025/code-review-skill：核验时 1 星，但元数据未识别许可证，因此未用于二改；README 的 MIT 表述未被直接当作完整许可核验。

低星只决定范围。办公版选择同一目录的三个具体 Skill，是因为它们直接对应用户指定的文档、表格、流程，且可完整检查原文与根 MIT 许可证。本次未复制该仓库第三方资源；选中路径附近未出现另外的许可证文件。备选仓库仅做元数据初筛，不声称已审计其全部内容。

## 固定来源

| 二改版 | 上游具体文件 | 仓库星标 | 固定提交前缀 |
|---|---|---:|---|
| github-lowstar-scout | [xcl2005/github-skill-curator/SKILL.md](https://github.com/xcl2005/github-skill-curator/blob/ea14d13c8225c9e56d5545e7aa622be8a97b3cb7/SKILL.md) | 1 | ea14d13c8225 |
| office-meeting-actions | [SkillMedev/skills/skills/meeting-notes-to-actions/SKILL.md](https://github.com/SkillMedev/skills/blob/97a13607d669157a4a16d5ba79b77f208319f7b9/skills/meeting-notes-to-actions/SKILL.md) | 30 | 97a13607d669 |
| office-sheet-audit | [SkillMedev/skills/skills/spreadsheet-model-builder/SKILL.md](https://github.com/SkillMedev/skills/blob/97a13607d669157a4a16d5ba79b77f208319f7b9/skills/spreadsheet-model-builder/SKILL.md) | 30 | 97a13607d669 |
| office-sop-builder | [SkillMedev/skills/skills/process-doc/SKILL.md](https://github.com/SkillMedev/skills/blob/97a13607d669157a4a16d5ba79b77f208319f7b9/skills/process-doc/SKILL.md) | 30 | 97a13607d669 |

完整 SHA 和原文 SHA-256 见 provenance/sources.json；原始文本与 SKILL.patch 在各 provenance 子目录。

## 实质变化

### github-lowstar-scout

- 把高星偏好的广泛 Skill 治理改为严格少于上限的候选筛选。
- 新增无第三方依赖脚本；二次核验星标、固定提交、识别截断树并保存部分结果。
- 取消自动安装、跨任务路由和大而全的生命周期管理。

### office-meeting-actions

- 将“we should”等试探性表达从已确认待办中分离。
- 添加原始来源编号、日期双列、明确更新与冲突区分、多人责任及取消任务处理。
- 不再默认推断 Not started，也不强制摘要句数；附中文示例与 CSV 列模板。

### office-sheet-audit

- 把固定五表和绝对禁用规则改为与复杂度、单位和业务口径相匹配的表格核对流程。
- 保留前导零、区分空白与 0、冲突去重先报告；公式结构常量与业务假设分别判断。
- 新增只读 CSV 分析脚本、中文异常示例和实际重算状态说明。

### office-sop-builder

- 用户要求 SOP 时直接交付草稿，不因固定频次门槛或 5–15 步限制拒绝。
- 金额、审批、联系人等只写有来源事实，未知项显式保留；明确异常、重复与完成条件。
- 区分草稿、文档走读和真人实操，附报销审批边界示例和可复用模板。

## 验证边界

GitHub 候选快照的网络采集使用宿主 Node fetch，随后用 scout.inspect_repo 回放真实 API 响应核验。Python 直连链路未完成，未记为通过。扫描器的 eligible_for_review 仅表示元数据初筛通过；不意味着所有 Skill 内容已读、已测试或无风险。
