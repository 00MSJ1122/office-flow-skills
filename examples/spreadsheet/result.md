# 表格示例核对结果

实际命令：

~~~text
python skills/office-sheet-audit/scripts/profile_csv.py examples/spreadsheet/input.csv --key 编号 --numeric 金额 --out examples/spreadsheet/report.json
~~~

实际扫描 8 条数据，未修改输入文件。

| 检查 | 结果与解释 |
|---|---|
| 编号 | 逻辑记录 4 与 3 的编号相同、金额不同；报告冲突，不自动删行 |
| 空值 | 金额列有 1 个空值；0 不是空值 |
| 数值格式 | 逻辑记录 6 的带千分位金额、记录 8 的公式样式文本不符合当前 Decimal 纯数值规则；前者需要业务确认转换，后者需要确认原意 |
| 公式样式 | 逻辑记录 8 的金额以 = 开头；工具未执行它 |
| 编号文本 | 001 的前导零未被转换；负数 -12.5 没有被误报为公式样式 |
| 跨行字段 | 记录 9 的说明跨物理行，仍按一条 CSV 记录解析 |

本次没有进行金额合计、Excel 公式重算、业务去重或数据修复。报告中的每类 samples 只给位置，不复制原始字段值。
