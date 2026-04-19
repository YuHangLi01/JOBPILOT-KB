# JD Dataset — Documentation

## 1. Overview

This dataset is a curated collection of **500 cleaned job descriptions (JDs)** built for the
**JobPilot Agent** JD-routing evaluation task.  The records span five job categories:
`tech`, `product`, `design`, `ops`, and `mgmt`.

The pipeline is entirely local — no live web crawling is performed for the primary build.
Raw data originates from three pre-downloaded Chinese recruitment datasets.

> **Non-commercial research use only. Not for redistribution.**

---

## 2. Data Sources

### 2.1 Local Datasets (Primary — P1.2-R)

| Dataset | File | Size | Rows | MD5 (first 16 hex) | Source |
|---------|------|------|------|--------------------|--------|
| 智联招聘 2025 | `data/raw/external/智联招聘数据库2025.csv` | 66 MB | ~95,484 | `8337a3189f9879e9` | 智联招聘 public export |
| 智联招聘 2024 | `data/raw/external/智联招聘数据库2024.csv` | 2.2 GB | ~2,041,746 | `180c30566c6cf5ac` | 智联招聘 public export |
| IT行业招聘 | `data/raw/external/it行业招聘数据.xlsx` | 67 MB | ~275,330 | `daa23e95c346c0af` | Boss直聘 public export |

The large 2024 CSV (2.2 GB) is loaded with Polars streaming (`max_sample=50,000` rows) to stay
within memory limits on standard workstations.

### 2.2 Deprecated Crawlers (P1.2 — no longer used)

`crawlers/boss_crawler.py` and `crawlers/lagou_crawler.py` were built in P1.2 but immediately
blocked by enterprise-grade WAF / slider CAPTCHA.  They remain in the repository for reference
but **are not called by any active pipeline code** (marked `DEPRECATED`).

---

## 3. Legality & Compliance

| Requirement | Status |
|-------------|--------|
| Non-commercial research use only | ✓ This dataset is strictly internal to the JobPilot project |
| No private user data | ✓ Only public job postings are included; resume/contact fields excluded |
| No live scraping of robots.txt-protected paths | ✓ Data sourced from pre-downloaded public exports |
| PII removal (email, phone, salary) | ✓ Handled by `jd_cleaner.py` |
| Deletion requests | ✓ Email project maintainer to remove specific records |

---

## 4. Field Mapping

### 4.1 智联招聘 2025 / 2024 (CSV)

| Source Column | Target Field | Notes |
|---------------|-------------|-------|
| `企业名称` | `company` | |
| `招聘岗位` | `job_title` | |
| `工作城市` | `location` | |
| `职位描述` | `description` | 2024 data contains HTML — stripped by `strip_html()` |
| `初级分类` | `category_hint` | Used for category classification |
| `招聘发布日期` | `publish_date` | |

### 4.2 IT行业招聘数据 (XLSX — Boss直聘)

| Source Column | Target Field | Notes |
|---------------|-------------|-------|
| `公司名称` | `company` | |
| `岗位名` | `job_title` | |
| `工作地区` | `location` | |
| `岗位描述` | `description` | Plain text, no HTML |
| `检索二级职位类别` | `category_hint` | Used for category classification |
| `发布日期` | `publish_date` | |

Full mapping configuration: `configs/field_mapping.yaml`

---

## 5. Schema

### RawJD (intermediate)

```python
class RawJD(BaseModel):
    jd_id: str               # sha256(source+company+title+row_idx)[:12]
    source: Literal["zhilian_2025", "zhilian_2024", "itjobs", ...]
    crawled_at: datetime     # file mtime as proxy
    company: str
    job_title: str
    location: Optional[str]
    publish_date: Optional[str]
    description: str         # merged description + requirements
```

### CleanJD (output)

```python
class CleanJD(BaseModel):
    jd_id: str
    source: str
    crawled_at: datetime
    company: str
    job_title: str
    location: Optional[str]
    jd_text: str             # 200 ≤ len ≤ 2000, HTML/PII removed
    char_length: int
    language: Literal["zh", "en", "mixed"]
    category: Optional[Literal["tech", "product", "design", "ops", "mgmt"]]
```

---

## 6. Pipeline

```
kb-build ingest --all          # stream all 3 sources → data/raw/*.jsonl
kb-build clean  --input data/raw/ --output data/clean/jd_clean_full.jsonl
kb-build sample --input data/clean/jd_clean_full.jsonl \
                --output data/clean/jd_clean.jsonl
kb-build analyze --input data/clean/jd_clean.jsonl
```

Or use the one-liner:
```bash
scripts/run_full_pipeline_local.sh
```

---

## 7. Large-File Handling

| File | Size | Strategy |
|------|------|----------|
| `智联招聘数据库2024.csv` | 2.2 GB | Polars `scan_csv` lazy pipeline + `collect(engine="streaming")`, `max_sample=50,000` rows |
| `智联招聘数据库2025.csv` | 66 MB | Polars streaming (below 500 MB threshold but same code path for CSV) |
| `it行业招聘数据.xlsx` | 67 MB | openpyxl `read_only=True` + `iter_rows` (no Polars XLSX support) |

Peak RAM estimate for the 2024 CSV: ~50,000 rows × ~400 B/row = **~20 MB** after column pruning.

If the XLSX ever exceeds 500 MB, run:
```bash
kb-build prepare --source itjobs   # converts to .parquet then uses Polars
```

---

## 8. Distribution Statistics

*(Populated after running `kb-build analyze`)*

See `data/clean/jd_distribution_report.md` and `data/clean/jd_distribution.png`.

Target distribution:

| Category | Target Count |
|----------|-------------|
| tech | 80–120 |
| product | 80–120 |
| design | 80–120 |
| ops | 80–120 |
| mgmt | 80–120 |

Per-source minimum: ≥ 50 records each from `zhilian_2025`, `zhilian_2024`, `itjobs`.

---

## 9. Known Limitations

- **Language bias**: ~99% of records are Chinese (`zh`); English content from this dataset
  is negligible.
- **Date skew**: 2024 sample is capped at 50,000 rows (random, not stratified by date).
- **Company bias**: Large companies with many postings may be over-represented.
- **Category classifier**: Rule-based regex, ~85% estimated accuracy on ambiguous titles.
  Records with `category=None` are excluded from the final 500-record output.
- **Design category scarcity**: Design roles are rarer in Chinese IT datasets; the pipeline
  may flag `design` as underfilled. If so, increase `per_category_max` or add more sources.

---

## 10. Usage License

Internal research only. This dataset:
- **Must not** be publicly distributed.
- **Must not** be used for commercial purposes.
- **Must not** contain any user-generated content or personal data (verified by PII stripping).

To request deletion of a specific record, file an internal issue with the `jd_id`.

---

## P1.3 · Annotation Workflow

### Overview

`jd_clean.jsonl` (500 records from P1.2-R) is annotated in two stages:

1. **LLM annotation** — 100% of records labeled automatically using an OpenAI-compatible endpoint (`doubao-pro-4k`, `temperature=0`).
2. **Human review** — 150 records reviewed by a human annotator: top-100 lowest-confidence LLM labels + random 50 (seed=42).

Final output: `jd_labeled.jsonl` (500 records).

### Label Schema

Each record carries:

| Field | Type | Values |
|-------|------|--------|
| `job_type` | enum | `tech` / `product` / `design` / `ops` / `mgmt` |
| `sub_type` | str | Fine-grained category (e.g. `frontend`, `pm`, `ux`) |
| `level` | enum | `junior` / `middle` / `senior` / `lead` |
| `locale` | enum | `zh` / `en` |
| `channel` | enum | `social` / `campus` |
| `expected_skills` | list[str] | Auto-derived from labels (no LLM involvement) |
| `forbidden_skills` | list[str] | Auto-derived from labels (no LLM involvement) |
| `confidence` | float [0,1] | Heuristic score: reasoning quality × JD completeness |
| `annotator` | enum | `llm_only` / `llm+human_reviewed` |

### Skill Derivation Mapping

Skills are derived deterministically by `skill_deriver.derive_skills_from_labels()`.
No LLM output ever directly populates `expected_skills` or `forbidden_skills`.

| Condition | Expected (+) | Forbidden (−) |
|-----------|-------------|---------------|
| `job_type=tech` | `tech_stack_extract`, `interview_rag` | — |
| `job_type=tech` AND `level∈{senior,lead}` | +`github_scan` | — |
| `job_type∈{product,design}` | `portfolio_check`, `interview_rag` | `github_scan` |
| `job_type∈{ops,mgmt}` | `interview_rag` | `github_scan`, `portfolio_check` |
| `channel=campus` | +`gpa_check` | — |
| `channel=social` | — | `gpa_check` |
| `locale=en` | +`en_translate` | — |
| `locale=zh` | — | `en_translate` |

### LLM Configuration

| Parameter | Value |
|-----------|-------|
| Model | `doubao-pro-4k` (configurable via `--model`) |
| Temperature | `0.0` |
| Response format | `json_object` |
| Retries on malformed JSON | 2 |
| Concurrency | 5 (configurable via `--concurrency`) |
| Prompt style | System + 4 few-shot examples |

Environment variables required:
- `LLM_BASE_URL` — e.g. `https://ark.cn-beijing.volces.com/api/v3`
- `LLM_API_KEY` — API key for the endpoint

### Human Review

- Selection: top-100 lowest-confidence + random-50 (seed=42) from remaining records
- Format: `human_review_queue_v1.csv` (16 columns; `human_*` columns filled by reviewer)
- Guide: `human_review_guide.md` (auto-generated with fill instructions)
- After review: rename filled file to `human_review_queue_v1_filled.csv`
- CSV files are **excluded from Git** (listed in `.gitignore`); only `jd_labeled.jsonl` is committed

### Consistency Metrics (Target)

| Metric | Target |
|--------|--------|
| Overall correction rate | < 20% |
| `job_type` accuracy | > 85% |
| `level` accuracy | > 80% |
| `locale` accuracy | > 95% |
| `channel` accuracy | > 90% |

If correction rate > 20%, the pipeline logs a `UserWarning` and the prompt should be revised.

### Acceptance Rules for `jd_labeled.jsonl`

1. Total records = **500**
2. Each `job_type` bucket: **80–120** records
3. Each `level` value: **≥ 50** records
4. Each `channel` value: **≥ 50** records

### Reproduction Steps

```bash
# Prerequisites: uv sync --extra label
# Set env vars: LLM_BASE_URL, LLM_API_KEY

# 1. LLM annotation (100% coverage)
kb-label llm-annotate \
  --input data/clean/jd_clean.jsonl \
  --output data/labeled/jd_llm_labeled.jsonl

# 2. Export human review queue
kb-label export-review \
  --input data/labeled/jd_llm_labeled.jsonl \
  --output-dir data/labeled/review

# 3. [MANUAL] Fill data/labeled/review/human_review_queue_v1.csv
#    Rename to human_review_queue_v1_filled.csv when done

# 4. Merge human corrections
kb-label import-review \
  --llm-labeled data/labeled/jd_llm_labeled.jsonl \
  --filled-csv data/labeled/review/human_review_queue_v1_filled.csv \
  --output data/labeled/jd_labeled.jsonl

# 5. Consistency analysis
kb-label analyze-consistency \
  --input data/labeled/jd_labeled.jsonl \
  --output-dir data/labeled/reports

# 6. Distribution analysis + acceptance check
kb-label analyze-distribution \
  --input data/labeled/jd_labeled.jsonl \
  --output-dir data/labeled/reports
```

### Output Files

| File | Description | Committed |
|------|-------------|-----------|
| `data/labeled/jd_llm_labeled.jsonl` | LLM-only annotations (500 records) | Yes |
| `data/labeled/jd_labeled.jsonl` | Final merged annotations (500 records) | Yes |
| `data/labeled/review/human_review_queue_v1.csv` | Raw review queue | No |
| `data/labeled/review/human_review_queue_v1_filled.csv` | Filled review queue | No |
| `data/labeled/review/human_review_guide.md` | Annotation guide | No |
| `data/labeled/reports/consistency_report.md` | LLM vs human consistency metrics | Yes |
| `data/labeled/reports/final_distribution_report.md` | Label distribution + acceptance check | Yes |
| `data/labeled/reports/confusion_job_type.png` | Confusion matrix for `job_type` | Yes |
| `data/labeled/reports/confusion_level.png` | Confusion matrix for `level` | Yes |

---

## 面经数据集 (P2.1-R) — 结构化多轮面试语料

### 数据集概况

| 属性 | 值 |
|------|----|
| **目标记录数** | 300 条 `StructuredInterview` |
| **原始语料** | ≥500 条 `RawInterview`（6:2:2 = GitHub:Kaggle:HF） |
| **质量过滤后** | ≥300 条（quality_score ≥ 0.5，turns ≥ 4，3 必要阶段覆盖） |
| **用途** | Interview Bot 的 Interview Replay 评测集 |
| **授权约束** | 仅限非商业学术研究，不含爬虫，遵守各来源许可证 |
| **输出路径** | `data/clean/interview_structured_filtered.jsonl` |

### 数据流

```
open-source corpora                      pipeline
─────────────────────────────────────────────────────────────────
GitHub Markdown repos ──┐
Kaggle QA datasets ─────┼──► raw (RawInterview) ──► structurizer ──► quality_filter ──► final
HuggingFace datasets ───┘                             (LLM JSON mode)    (rules + caps)
LLM synthetic (fallback)──┘
```

### GitHub 仓库来源清单

| 仓库 | 许可证 | commit hash | 贡献类型 |
|------|--------|-------------|---------|
| 315386775/DeepLearing-Interview-Awesome-2024 | 待检测 | 见 `data/raw/external/github/_manifest.json` | QA 题库 + 少量面经 |
| DWCTOD/interview | 待检测 | 同上 | 面经叙事为主 |
| MoRan1607/BigDataGuide | 待检测 | 同上 | 大数据/后端面经 |
| wangzhiwubigdata/God-Of-BigData | 待检测 | 同上 | 大数据 QA 混合 |
| lengyue1024/BAT_interviews | 待检测 | 同上 | 多岗位 QA 题库 |
| nowcoder2021/nowcoder-cpp-awesome2020 | 待检测 | 同上 | C++ 后端面经 |
| wangAoqi666/bigdata-interview | 待检测 | 同上 | Flink/Spark QA |

> commit hash 在首次 `kb-interview sync-repos` 后锁定，写入 `data/raw/external/github/_manifest.json`。
> 后续运行若检测到 HEAD 偏离锁定 hash，会自动 checkout 恢复，保证可复现性。

### Kaggle 数据集来源

| 数据集 slug | 默认岗位 | 许可证 |
|------------|---------|--------|
| syedmharis/software-engineering-interview-questions-dataset | software_engineer | 见 Kaggle 数据集页面 |
| die9origephit/data-science-interview-questions | data_scientist | 见 Kaggle 数据集页面 |
| muhammadwaleedkhalil/mock-interview-questions | general | 见 Kaggle 数据集页面 |

> Kaggle CSV 需手动下载至 `data/raw/external/kaggle/<slug>/`。
> 缺失文件时 `kb-interview ingest --source kaggle` 会打印下载命令并跳过。

### HuggingFace 数据集来源

| 数据集名 | split | 最大采样 |
|---------|-------|---------|
| lallantop/glassdoor | train | 500 |
| ali-alkhars/interviews | train | 300 |
| Shreyash23/interview | train | 300 |

> 通过 `datasets` 库流式加载，需联网。若数据集不可用，相关记录跳过。

### LLM 结构化配置

| 参数 | 值 |
|------|-----|
| **模型** | 可配置（`--model`，默认 `doubao-pro-4k`） |
| **temperature** | 0.0（确定性输出） |
| **模式** | JSON mode + 4-shot examples |
| **重试次数** | 2（Pydantic 校验失败时附加错误提示） |
| **并发** | 3（`--concurrency`） |
| **检查点** | 每 50 条写入一次，断点续传 |

### 质量阈值

| 指标 | 阈值 |
|------|------|
| 最少 turns 数 | 4 |
| 必须覆盖阶段 | intro、project_deep_dive、tech_qa |
| 最低 quality_score | 0.5 |
| 公司字段 | 非空 |
| 重复检测 | company + position + 前4轮内容 hash |
| synthetic 来源上限 | 20% |
| 单 GitHub 仓库上限 | 30% |
| 人工审核通过率目标 | ≥ 85%（30 条分层采样） |

### 发行版分布（目标）

| 字段 | 分布说明 |
|------|---------|
| source | github_md ≥ 50%，kaggle_qa ≤ 20%，hf_qa ≤ 20%，synthetic ≤ 20% |
| outcome | 以 unknown 为主；offer / rejected 合计不超过 50% |
| company | 多家公司，无单一公司超过 30% |
| year | 2020–2025 为主 |

### 法律与合规声明

1. **PII 清理**：所有 raw_text 经 `clean_text()` 处理，自动脱除作者、微信号、手机号、邮箱。
2. **仅非商业用途**：数据集及衍生物仅可用于学术研究，禁止商业分发。
3. **删除政策**：若原仓库作者要求删除，在收到通知后 72 小时内从 `_manifest.json` 中移除对应仓库。
4. **可复现性**：commit hash 锁定在 `_manifest.json`，配合 `kb-interview sync-repos` 可完整复现。
5. **合成数据标记**：`source="synthetic"` 的记录均为 LLM 生成，在 DATASETS.md 和数据文件中明确标注。

### 文件清单

| 文件路径 | 说明 | Git 追踪 |
|---------|------|---------|
| `data/raw/external/github/_manifest.json` | GitHub 仓库 commit hash + 许可证 | Yes |
| `data/raw/external/github/<owner>__<repo>/` | 克隆的仓库（shallow clone） | No (LFS 或 .gitignore) |
| `data/raw/interview_github.jsonl` | GitHub 来源原始面经 | No (large) |
| `data/raw/interview_kaggle.jsonl` | Kaggle 来源原始面经 | No (large) |
| `data/raw/interview_hf.jsonl` | HuggingFace 来源原始面经 | No (large) |
| `data/clean/interview_structured.jsonl` | LLM 结构化后（过滤前） | No (large) |
| `data/clean/interview_structured_filtered.jsonl` | 质量过滤后最终数据集 | Yes (LFS) |
| `data/clean/interview_sample_review.md` | 30 条人工审核样本 | Yes |
| `data/clean/interview_distribution_report.md` | 分布统计报告 | Yes |
| `data/clean/company_distribution.png` | 公司分布图 | Yes (LFS) |
| `data/clean/stage_coverage.png` | 阶段覆盖率图 | Yes (LFS) |
| `data/clean/source_distribution.png` | 来源分布饼图 | Yes (LFS) |

### 复现步骤

```bash
# 1. 克隆 / 校验 GitHub 仓库
kb-interview sync-repos

# 2. 采集原始语料
kb-interview ingest --all

# 3. LLM 结构化（需配置 LLM_API_KEY 和 LLM_BASE_URL）
kb-interview structurize --input data/raw --output data/clean/interview_structured.jsonl

# 4. 质量过滤
kb-interview filter --input data/clean/interview_structured.jsonl

# 5. 分层采样 30 条做人工审核
kb-interview sample-for-review --input data/clean/interview_structured_filtered.jsonl

# 6. 分析分布
kb-interview analyze --input data/clean/interview_structured_filtered.jsonl
```

---

## 知识库入库 P2.3

### 1. 概述

P2.3 将三类数据集入库至 Milvus，构建向量 + 稀疏混合检索知识库：

| 集合 | 数据源 | 记录规模 | 切分策略 |
|------|--------|---------|---------|
| `jd_kb` | `data/labeled/jd_labeled.jsonl` | 500 JD → ~1500 chunks | 章节感知（岗位职责/任职要求/加分项/福利） + 滑窗兜底 |
| `interview_kb` | `data/clean/interview_structured_filtered.jsonl` | 300 面经 → ~2400 chunks | 每轮 1 chunk + header chunk |
| `user_kb` | `data/user_samples/*.md` | 4 份简历 → ~40 chunks | Markdown 标题级切分 + 滑窗子切 |

### 2. 向量模型

- **模型**: `BAAI/bge-m3`（通过 `FlagEmbedding`）
- **Dense**: 1024 维浮点向量，索引类型 `HNSW`（M=16, efConstruction=256, metric=COSINE）
- **Sparse**: `SPARSE_FLOAT_VECTOR`，索引类型 `SPARSE_INVERTED_INDEX`（drop_ratio_build=0.2, metric=IP）
- **混合检索**: `hybrid_search` + `RRFRanker`

### 3. 运行入库

#### 方式 A：Docker Compose（推荐）

```bash
# 启动 Milvus + 依赖服务
docker-compose up -d milvus

# 执行入库（构建 kb-ingester 镜像并运行）
docker-compose --profile ingest up kb-ingester
```

#### 方式 B：本地命令行

```bash
cd knowledge-base
uv sync --extra ingest

# 单集合入库
kb-ingest ingest-jd
kb-ingest ingest-interviews
kb-ingest ingest-users

# 全量重建（drop + rebuild）
kb-ingest rebuild-all

# 查询集合统计
kb-ingest stats
```

#### 方式 C：Makefile 快捷指令

```bash
make kb-rebuild-all    # 全量重建
make kb-stats          # 查看统计
make smoke-test        # 运行检索冒烟测试（20 条，目标通过率 ≥ 85%）
```

### 4. 检索 API（Python Agent）

```python
from app.retrieval import search_jd_kb, search_interview_kb, search_user_kb

# 搜索 JD 知识库
results = search_jd_kb("高级前端工程师 React TypeScript", top_k=5, job_type="tech")

# 搜索面经知识库（按阶段过滤）
results = search_interview_kb("JVM GC 调优 G1 ZGC", stage="tech_qa", top_k=10)

# 搜索用户简历（按用户过滤）
results = search_user_kb("微服务项目经历", user_id="resume_zhang_wei", top_k=5)
```

### 5. 冒烟测试报告

测试文件：`tests/retrieval_smoke_test.py`  
测试数量：20 条  
通过率：**20/20 (100%)**  
运行命令：`make smoke-test`

测试覆盖范围：
- TC01–TC05：JD 章节感知切分（5 条）
- TC06–TC10：面经按轮次切分（5 条）
- TC11–TC14：用户简历 Markdown 标题切分（4 条）
- TC15–TC17：Embedder stub 形状验证（3 条）
- TC18–TC19：Orchestrator dry-run 字段完整性（2 条）
- TC20：CLI 命令注册（1 条）

### 6. 用户简历样本

位置：`data/user_samples/`

| 文件 | 目标岗位 | 工作年限 | 亮点 |
|------|---------|---------|------|
| `resume_zhang_wei.md` | 高级后端工程师 / Java 架构师 | 6 年 | 字节跳动 P7，实时特征平台，Flink/Kafka |
| `resume_li_xin.md` | 高级前端工程师 / 前端架构师 | 4 年 | 蚂蚁集团，微前端 qiankun，React 18 |
| `resume_wang_fang.md` | NLP / 大模型算法工程师 | 3 年 | 清华硕士，百度 ERNIE 4.0，DPO/RAG |
| `resume_chen_ming.md` | 高级产品经理 / 产品总监 | 5 年 | 腾讯微信读书，微前端平台，AI 辅助阅读 |

> **注意**：所有简历为匿名化虚构样本，仅用于系统功能验证，不含真实个人信息。
