# 王芳 · 算法工程师简历

**目标岗位：** NLP / 大模型算法工程师  
**工作经验：** 3  
**所在城市：** 北京  
**联系邮箱：** [已脱敏]  
**个人主页：** [已脱敏]

---

## 教育背景

**清华大学** · 计算机科学与技术 · 硕士（推荐免试）  
2019.09 – 2022.06 | 研究方向：自然语言处理、知识图谱  
导师：[已脱敏] 教授

**西安交通大学** · 计算机科学与技术 · 本科  
2015.09 – 2019.06 | 专业第一，国家奖学金

---

## 工作经历

### 百度 · 高级算法工程师（2023.06 – 至今）

- 负责 ERNIE 4.0 在垂直领域（法律、医疗）的指令微调（SFT）与 RLHF 流程优化
- 设计并实现 DPO（Direct Preference Optimization）训练框架，相比 PPO 训练时间减少 40%
- 主导构建法律领域 Benchmark（1000 道多选题 + 500 道案例分析题），推动模型准确率从 61% 提升至 79%
- 参与 Retrieval-Augmented Generation 系统落地，检索召回率 @10 提升至 92%

### 旷视科技 · NLP 算法工程师（2022.07 – 2023.05）

- 面向工业质检场景开发多模态异常描述生成模型（CLIP + GPT-2），F1 分数 0.87
- 参与知识图谱补全项目，基于 TransE/RotatE 训练 KG Embedding，MRR 提升 12%
- 搭建数据标注平台（Label Studio），数据处理效率提升 5×

---

## 技术栈

| 类别 | 技能 |
|------|------|
| 框架 | PyTorch 2、Transformers、DeepSpeed |
| 训练优化 | LoRA / QLoRA、DPO、PPO、SFT |
| 向量检索 | Milvus、FAISS、Elasticsearch |
| MLOps | MLflow、Weights & Biases、Docker |
| 语言 | Python 3.11、CUDA C++（基础） |
| 数据处理 | Pandas、Polars、HuggingFace Datasets |

---

## 论文 & 研究

1. **《Efficient Domain Adaptation of Large Language Models via Task-Specific Prompt Tuning》**  
   · ACL 2022 Findings · 第一作者  
   · 提出 AdaptiPrompt 方法，在少样本场景下超越 Full Fine-tuning 2.3%

2. **《Knowledge Graph Enhanced Question Answering for Legal Documents》**  
   · EMNLP 2021 · 共同第一作者  
   · 法律 QA 数据集上 EM 得分 +8.4%

---

## 项目经历

### 法律大模型垂直落地 · 百度（2023.09 – 2024.03）

**背景：** 通用大模型在法律场景幻觉率高，无法作为商业产品直接使用  
**职责：** 算法负责人  
**方案：**
- 使用 1.2 万条律师-客户对话数据 + 5000 条判决书摘要进行 SFT
- 使用 DPO 替代 PPO 实现人类偏好对齐，训练稳定性显著提升
- 结合 RAG：检索法条数据库（Milvus），将幻觉率从 34% 降至 11%

**成果：** 集成于百度智能法律助手，月活用户 20 万+

---

## 开源 & 社区

- HuggingFace 账号有 3 个公开模型，下载量合计 50K+
- 知乎专栏「NLP 炼金术」· 关注者 8000+，主题包括 RLHF、RAG、KV Cache 优化

---

## 证书

- 清华大学优秀毕业论文奖
- NVIDIA DLI：Fundamentals of Deep Learning 认证
