# 04 预测文件格式核对

2026-11-27，北京时间。Q1 04 的 3,703 行文件已具备内部验收、交接和源数据逐行对账条件。

- 英文题面第 4 页将 04 指定为由组委会评分的最终测试。官方数据 README 第 4 节列出 04 的原始六列和用途。两份资料都没有载明预测文件的单独上传入口和字段顺序。[题面](../2026%20APMCM%20Problem%20D/2026%20APMCM%20Problem%20D.pdf) · [官方数据 README](../2026%20APMCM%20Problem%20D/date/README_数据集说明.md)
- 已核对组委会公开的论文提交规范公告及参赛纪律与提交说明。公开要求覆盖论文、承诺书和支撑材料。当前公开材料未找到 D 题 04 的专用上传字段说明。[论文提交规范公告](https://m.saikr.com/contest/notice_detail/50844) · [参赛纪律与提交说明](https://m.saikr.com/contest/notice_detail/50843)
- 当前V2.2规范源文件`handoff/final/predictions/q1_holdout_predictions.csv`保留官方ID、行序和六个组成字段，另含`V_hat,pool,model_version,source_pool`，共3,703行。若登录后显示另有列要求，只能从该冻结源导出提交视图，不覆盖规范源文件。

## 队长人工核对清单（不自动登录）

- [ ] 官方04预测文件上传入口及截止状态；
- [ ] 平台要求的文件名与扩展名；
- [ ] 文件格式（CSV、XLSX或其他）；
- [ ] 是否要求表头；
- [ ] 必需字段顺序；
- [ ] 是否允许`pool/model_version/source_pool`等额外字段；
- [ ] 是否必须提交完整3,703行并保持官方ID原顺序；
- [ ] 字符编码（例如UTF-8或平台指定编码）；
- [ ] CSV分隔符（逗号、制表符或平台指定格式）；
- [ ] 最终实际上传文件的SHA-256；
- [ ] 平台成功回执编号或截图；
- [ ] 最终提交状态、操作者和北京时间。

当前状态：`UNVERIFIED / 待队长确认`。在获得平台证据前，不创建猜测性的`q1_holdout_submission.csv`，也不声称04已提交成功。如果平台格式不同于现有10列文件，只能从冻结源导出独立提交视图，不覆盖`handoff/final/predictions/q1_holdout_predictions.csv`。
