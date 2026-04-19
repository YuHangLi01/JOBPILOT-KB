# 人工复核指南

## 文件说明

- 本 CSV 共 150 条记录，包含置信度最低的 100 条 + 随机抽取 50 条。
- 每行对应一个 JD，LLM 的标注结果已预填在 `llm_*` 列。
- **请只修改 `human_*` 列**，不要修改 `jd_id`、`jd_text` 和 `llm_*` 列。
- 如果认为 LLM 标注正确，对应 `human_*` 列留空即可。
- 完成后将文件重命名为 `human_review_queue_v1_filled.csv` 并放回同目录。

## 列说明

| 列名 | 说明 |
|------|------|
| `jd_id` | JD 唯一标识符（不可修改） |
| `jd_text` | JD 正文（不可修改） |
| `llm_job_type` | LLM 标注的职位类型 |
| `llm_sub_type` | LLM 标注的细分类型 |
| `llm_level` | LLM 标注的经验层级 |
| `llm_locale` | LLM 标注的语言（zh/en） |
| `llm_channel` | LLM 标注的渠道（social/campus） |
| `llm_reasoning` | LLM 的判断依据（供参考） |
| `llm_confidence` | LLM 置信度分数（0-1，越低越需要复核） |
| `human_job_type` | 人工修正的职位类型（留空=同意LLM） |
| `human_sub_type` | 人工修正的细分类型（留空=同意LLM） |
| `human_level` | 人工修正的经验层级（留空=同意LLM） |
| `human_locale` | 人工修正的语言（留空=同意LLM） |
| `human_channel` | 人工修正的渠道（留空=同意LLM） |
| `human_reasoning` | 修正依据说明（可选） |
| `human_notes` | 其他备注（可选） |

## 枚举值

| 字段 | 合法值 |
|------|--------|
| `job_type` | tech / product / design / ops / mgmt |
| `level` | junior / middle / senior / lead |
| `locale` | zh / en |
| `channel` | social / campus |

## sub_type 参考

- **tech**: frontend / backend / fullstack / algorithm / data / mobile / test / devops / security / embedded / other
- **product**: pm / growth / data_product / other
- **design**: ui / ux / visual / interaction / other
- **ops**: content / growth / bd / marketing / hr / finance / other
- **mgmt**: tech_lead / product_lead / executive / other
