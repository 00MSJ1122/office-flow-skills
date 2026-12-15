<p align="center">
  <img src="assets/office-flow-banner.svg" alt="Office Flow Skills：会议、表格与流程的办公技能包" width="100%">
</p>

<p align="center">
  <a href="https://github.com/00MSJ1122/office-flow-skills/actions/workflows/checks.yml"><img src="https://github.com/00MSJ1122/office-flow-skills/actions/workflows/checks.yml/badge.svg" alt="Checks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6dcdb1?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-77bce8?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Runtime_dependencies-0-6dcdb1?style=flat-square" alt="辅助脚本无第三方运行依赖">
</p>

<p align="center"><b>给 AI 助手一套清楚的办公方法，把零散记录整理成有依据的交付。</b><br>Reusable agent skills for meeting actions, spreadsheet checks, and office SOPs.</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#三个办公-skill">选择 Skill</a> ·
  <a href="#看看实际结果">效果示例</a> ·
  <a href="#脚本与验证">脚本与验证</a> ·
  <a href="#来源与许可">来源与许可</a>
</p>

---

## 用在这些工作里

- **会后整理**：从讨论中提取真正达成的决策和承诺，标清负责人、原始截止表达及来源。
- **台账核对**：检查重复编号、空值、数值格式与公式，保留原始数据和需要业务确认的差异。
- **流程交接**：把零散说明写成 SOP，列清执行角色、操作分支、异常处理和完成条件。

每个 Skill 都围绕同一件事工作：**结论有来源，修改有依据，未知的地方明确留下。**

## 三个办公 Skill

| Skill | 适合什么任务 | 交付内容 |
|---|---|---|
| [office-meeting-actions](skills/office-meeting-actions/SKILL.md) | 会议纪要、聊天记录、跨部门任务交接 | 摘要、决策、待办表、待确认事项；每项可回指原文 |
| [office-sheet-audit](skills/office-sheet-audit/SKILL.md) | CSV 台账、Excel 汇总、数据清理前核对 | 异常位置、口径核对、修改依据；附只读 CSV 工具 |
| [office-sop-builder](skills/office-sop-builder/SKILL.md) | 报销、入职、审批、周报等流程整理 | 可审阅 SOP、分支与验收条件、资料缺口及走读记录 |

另附 [github-lowstar-scout](skills/github-lowstar-scout/SKILL.md)，用于继续寻找指定星标范围的 Skill。办公工作流无需运行它。

## 快速开始

### 1. 获取项目

~~~bash
git clone https://github.com/00MSJ1122/office-flow-skills.git
cd office-flow-skills
~~~

也可以从 GitHub 的 **Code → Download ZIP** 下载。

### 2. 让代理读取一个 Skill

无需先安装，在支持本地文件读取的代理中输入：

~~~text
请读取 skills/office-meeting-actions/SKILL.md，按其中的方法整理下面的会议记录。
~~~

将路径换成另外两个 Skill 即可处理表格或流程。

### 3. 在 Codex 中长期使用

把需要的完整 Skill 文件夹复制到项目的 .agents/skills/，或用户的 ~/.agents/skills/。保留每个文件夹中实际存在的 SKILL.md、references、assets、scripts 等配套文件。

<details>
<summary>Windows PowerShell：复制到用户 Skill 目录</summary>

在本仓库根目录执行。已有同名目录时先确认原内容；以下命令会停止覆盖。

~~~powershell
$skillsDir = Join-Path $env:USERPROFILE '.agents/skills'
New-Item -ItemType Directory -Path $skillsDir -Force | Out-Null
$names = 'office-meeting-actions', 'office-sheet-audit', 'office-sop-builder'
foreach ($name in $names) {
    $source = Join-Path 'skills' $name
    $target = Join-Path $skillsDir $name
    if (Test-Path -LiteralPath $target) { throw "目标目录已存在：$target" }
    Copy-Item -LiteralPath $source -Destination $target -Recurse
}
~~~

</details>

<details>
<summary>macOS / Linux：复制到用户 Skill 目录</summary>

~~~bash
mkdir -p ~/.agents/skills
for name in office-meeting-actions office-sheet-audit office-sop-builder; do
  if [ -e "$HOME/.agents/skills/$name" ]; then
    echo "目标目录已存在：$name" >&2
    exit 1
  fi
  cp -R "skills/$name" "$HOME/.agents/skills/$name"
done
~~~

</details>

安装后，在 Codex 中使用 $ 加 Skill 名称调用；未发现新 Skill 时重新加载或新开会话。参见 [Codex 官方文档](https://learn.chatgpt.com/docs/build-skills)。其他支持 SKILL.md 的宿主可按自身目录规则加载；未逐一验证所有客户端。

## 直接复制这些提示词

**整理会议记录**

~~~text
用 $office-meeting-actions 整理下面的会议记录。
把建议与已承诺任务分开；列出负责人、原始截止、规范日期和来源。
有冲突就保留待确认，不补造负责人或日期。
~~~

**核对办公台账**

~~~text
用 $office-sheet-audit 核对这份台账，编号列作为文本保留。
先列出重复、空值、金额格式和公式问题，注明检查范围及业务口径。
需要我判断的差异单独列出，暂不删除记录。
~~~

**编写流程 SOP**

~~~text
用 $office-sop-builder 把下面的报销说明整理成 SOP 草稿。
每步写清角色、动作、预期结果和异常去向。
资料里没有的金额门槛、审批角色与处理时限，保留待确认。
~~~

## 看看实际结果

### 会议：明确更新，保留冲突

> 李雷：“报表导出我来做，12 月 17 日交付。”<br>
> 李雷：“更正，改到 12 月 18 日。”<br>
> 王芳：“测试稿周四交。” 赵敏：“我记得是周五。”双方未澄清。

| 交付物 | 负责人 | 截止处理 | 依据 |
|---|---|---|---|
| 报表导出 | 李雷 | 明确更新为 12 月 18 日 | 保留原承诺及更正两处来源 |
| 测试稿 | 王芳 | 周四 / 周五冲突，待确认 | 不仅凭最后一句覆盖前一句 |

[完整会议输入](examples/meeting/input.md) · [完整纪要结果](examples/meeting/result.md)

### 表格：先定位，再判断

演示 CSV 共 8 条记录。工具实际识别到：

| 检查项 | 结果 |
|---|---|
| 重复编号 | 1 处后续记录重复，金额不一致，需核对 |
| 空金额 | 1 个；数值 0 保留为有效值 |
| 非纯数值格式 | 2 个检查线索，包括千分位金额和公式样式文本 |
| 公式样式 | 1 个；仅报告位置，未执行 |

编号 001 保留前导零，正常负数没有被误报为公式样式。源 CSV 未被修改。

[表格输入](examples/spreadsheet/input.csv) · [实际 JSON 报告](examples/spreadsheet/report.json) · [结果解读](examples/spreadsheet/result.md)

### SOP：把规则边界写清楚

资料说“**超过 5000 元**需经理复核”，却没给出不超过 5000 元的审批链。SOP 保留 >5000 的规则，并把其余审批路径列为待确认；不会擅自改成 ≥5000。

[流程原始说明](examples/sop/input.md) · [SOP 草稿及走读记录](examples/sop/result.md)

以上业务材料均为虚构示例，会议与 SOP 为文档走读。

## 脚本与验证

两个辅助脚本需要 **Python 3.10+**，只使用标准库。在仓库根目录运行：

~~~bash
# 只读检查 CSV；列名按你的文件调整
python skills/office-sheet-audit/scripts/profile_csv.py examples/spreadsheet/input.csv --key 编号 --numeric 金额 --out csv-report.json

# 附带工具：寻找仓库星标严格少于 50 的 Skill
python skills/github-lowstar-scout/scripts/scout.py --repo SkillMedev/skills --max-stars 50 --format json --out candidates.json

# 运行行为测试
python -m unittest discover -s tests -v
~~~

CSV 支持显式编码、分隔符、复合主键和数值列。脚本不会覆盖已有报告，除非指定 --force；CSV 工具还会阻止把报告写回源文件。完整参数可查看各脚本的 --help。

**40 项本地行为测试通过**，覆盖前导零、空白与 0、重复键、跨行 CSV、数值格式、49/50 星边界、API 部分失败等。CI 运行相同测试，并检查 Skill 元数据、引用文件和来源哈希。

开发检查需要额外的 PyYAML，仅用于验证包结构：

~~~bash
python -m pip install -r requirements-dev.txt
python scripts/validate_package.py
~~~

[查看验证范围与限制](VALIDATION.md)

## 使用范围

- Skill 是可复用指令，文件读取和编辑由宿主工具完成。CSV 脚本不读取 XLSX；Excel 公式重算与 Word 排版需要相应工具。
- 表格整理遵循你指定的单位、主键与去重口径；业务规则不明确时先保留差异。
- 会议整理默认只生成记录；SOP 编写默认只生成文档。分派任务、发通知、审批或付款需要另行给出执行指令。
- 附带搜索器依赖 GitHub API。本次环境的 Python 直连端到端验证未完成；仓库快照通过另一网络通道获取后回放验证。办公 Skill 不依赖这条网络链路。

## 项目结构

~~~text
office-flow-skills/
├── skills/
│   ├── office-meeting-actions/  # 会议记录 → 有来源的行动项
│   ├── office-sheet-audit/      # 表格核对 + CSV 工具
│   ├── office-sop-builder/      # 流程说明 → SOP 草稿
│   └── github-lowstar-scout/    # 可选的低星 Skill 搜索器
├── examples/                   # 输入、结果与实际报告
├── tests/                      # 40 项行为测试
├── scripts/                    # 包结构验证
└── provenance/                 # 原文、许可证、固定提交与差异
~~~

## 来源与许可

本项目是在上游 MIT 许可下制作的独立衍生版本，保留原作者与许可证。三个办公 Skill 改自 [SkillMedev/skills](https://github.com/SkillMedev/skills)，附带搜索器改自 [xcl2005/github-skill-curator](https://github.com/xcl2005/github-skill-curator)。

| 当前 Skill | 上游 Skill |
|---|---|
| office-meeting-actions | meeting-notes-to-actions |
| office-sheet-audit | spreadsheet-model-builder |
| office-sop-builder | process-doc |
| github-lowstar-scout | github-skill-curator |

二改重点是中文办公场景、来源定位、日期/责任冲突、业务口径和验证状态；并新增只读 CSV 分析与严格低星筛选脚本。上游星标仅记录于历史筛选快照，不作为当前质量承诺。

[MIT 许可证](LICENSE) · [具体二改说明](SEARCH-AND-CHANGES.md) · [固定提交与原文哈希](provenance/sources.json)

欢迎通过 Issue 提供可复现的场景与预期结果。提交示例前请去掉真实个人信息、账号和公司内部数据。
