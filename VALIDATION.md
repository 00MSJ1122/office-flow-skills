# 验证记录

验证对象：3 个办公 Skill 与 1 个附带的低星搜索 Skill。
环境：Windows，Python 3.10；辅助脚本和测试无第三方运行依赖。格式校验使用 skill-creator 自带 quick_validate.py；其 PyYAML 依赖只安装在工作区 work/validation-deps，未打进交付包。

| 检查 | 实际结果 | 能证明的范围 |
|---|---|---|
| python -m unittest discover -s tests -v | 40 tests，全部通过 | 搜索器的 25 项行为与 CSV 工具的 15 项行为 |
| skill-creator/scripts/quick_validate.py 对四个 Skill 分别执行 | 4 个均为 Skill is valid! | 必需 frontmatter、名称、描述和未完成脚手架检查；不等于行为保证 |
| agents/openai.yaml 及本地 Markdown 链接 | 校验通过 | 名称一致、默认提示引用正确、UI 描述长度、相对目标存在 |
| 原始 Skill SHA-256 与许可证副本 | 校验通过 | 保存的原文与来源清单一致，许可证副本未丢失 |
| CSV 演示命令 | 完整扫描 8 条，输出 JSON 报告 | 找到重复键、空金额、非纯数值和公式样式；未修改源文件 |
| 真实 GitHub API 响应回放 | 6 个候选元数据筛选完成 | API 已取得的仓库信息经搜索器核心逻辑处理；不是 Python 网络链路测试 |
| 会议与 SOP 演示 | 按虚构资料手工走读 | 日期更新/冲突、试探性任务、审批边界等表达方式；没有独立代理评测或真人实操 |

## 重要覆盖

搜索器覆盖 49/50 星边界、0 星、上限参数、星标重新读取、归档、无 Skill、缺少或自定义许可、只有嵌套许可证、截断文件树、软链接、分支编码、部分失败、空结果、输出保护及重定向处理。

CSV 覆盖前导零、0 与空值、重复/复合主键、冲突不丢行、跨行引号字段、重复/空表头、歧义列、有限数值、公式样式与负数区分、扫描上限、显式编码、源文件覆盖保护、样本值省略及异常样本上限。

## 实际命令与记录

在本包根目录复跑标准库测试：

~~~text
python -m unittest discover -s tests -v
~~~

CSV 演示：

~~~text
python skills/office-sheet-audit/scripts/profile_csv.py examples/spreadsheet/input.csv --key 编号 --numeric 金额 --out example-rerun.json
~~~

逐项输出在 validation/ 目录；源数据和处理后的示例在 examples/。

## 未完成或不适用的验证

当前环境的 Python 直连 GitHub 端到端运行未完成，出现网络连接问题并到达本次子进程时间上限。实时元数据改由宿主 Node fetch 调用 GitHub REST API 取得，保存时间戳后回放给 inspect_repo；未记为 Python transport 通过，也未用历史搜索摘要替代实时星标。

没有对真实企业 Excel 文件做公式重算，没有执行报销、通知、审批或付款。Word/XLSX 生产质量由宿主可用工具及实际业务输入决定；本次没有额外生成办公文件作为已验收成品。
