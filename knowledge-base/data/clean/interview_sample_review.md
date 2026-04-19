# Interview Dataset — Human Review Sample
**Sample size:** 30  |  **Instructions:** Mark each record as ✅ (correct), ⚠️ (minor issues), or ❌ (reject)
---

## Record 1 — `3ebe6dd5828a`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
machine learning interview question
What is the meshgrid () method and the contourf () method? State some usesof both.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 2 — `94c7e74f6d13`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
software development interview question
Write a function to delete a node in a singly-linked list. You will not be given access to the head of the list instead, you will be given access to the node to be deleted directly. It is guaranteed that the node to be deleted is not a tail node in the list.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 3 — `60bbbf6a6d98`
| Field | Value |
|-------|-------|
| Company | Microsoft |
| Position | unknown |
| Source | hf_qa |
| Quality Score | 0.68 |
| Outcome | unknown |
| Turns | 10 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Depends on where you work in the company
You'll get great benefits and opportunities to grow your knowledge, access to hot speakers who come in to share their knowledge and experiences, and access to many forward thinkers whom you can tap.

There are many employee interest and advocacy groups to involve yourself. The main campus is beautiful.

I work in a great group that believes in the "growth mindset" that Satya Nadella supports and evangelizes.  Mistakes are opportunities to learn and grow. We are the new Microsoft.
There are many groups that function as "old Microsoft," and it's still cut throat. It all depends on your manager, that person's manager, and that person's manager. When you interview, ask about what each manager believes about the culture and how they contribute to the culture and working environment. Dig deep and talk to people outside your department about how other people view your potential group.

If it bothers you to work in a place where SOME people don't value the entire team's contributions, whether or not they're staff or vendors, then you may be bothered here.

You might work long hours and work doesn't stop coming.

Not all main campus buildings get the same care or offer the same facilities that the nicer buildings do.

Depending on your job, you may be stuck on campus, your closest cafeteria will be important. They use Sysco food if you care.

Microsoft may not look as good on your resume as it once did, but hold on. Satya Nadella 
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己

**[intro]** 👤 Candidate: 我是一名软件工程师，有多年行业经验，对微软的文化和技术生态很感兴趣

**[project_deep_dive]** 🎙 Interviewer: 你如何看待微软的成长型思维文化？

**[project_deep_dive]** 👤 Candidate: 我认为成长型思维是微软转型的关键，它鼓励从错误中学习，促进创新和团队协作

**[tech_qa]** 🎙 Interviewer: 微软有哪些员工福利和成长机会？

**[tech_qa]** 👤 Candidate: 微软提供优厚的福利、接触行业大咖的机会，以及许多员工兴趣和倡导团体，主园区环境也很优美

**[tech_qa]** 🎙 Interviewer: 在微软工作可能面临哪些挑战？

**[tech_qa]** 👤 Candidate: 有些团队仍保留旧微软的竞争文化，工作压力大、时间长，园区设施不均衡，且简历光环效应可能减弱

**[tech_qa]** 🎙 Interviewer: 面试时如何评估团队文化？

**[tech_qa]** 👤 Candidate: 建议深入询问经理对文化的看法，并跨部门了解潜在团队的评价，以确保文化匹配

---

## Record 4 — `0ef0682f61a5`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Great opportunity for some, close to nothing for others - A business in dire need of modernisation.
- Good employee benefits: Free Internet, Free TV, Free Telephone
- Good Graduate Salary: 31k+ with bonuses and stock options
- Good Training Opportunities and Certifications: Cisco CCNA and many others
- If you get into the right team and get the right type of work, it can be pretty rewarding.
- Non-technical staff in technical roles or making technical decisions with little understanding. 

- Poor Performance Management / Employee Grading (this decides salary and bonus). 

- Doesn't take software development seriously enough even though they are effectively a tech company. 

- Managers (and other senior staff) change roles frequently for promotions or new roles.  After they move, they are effectively no longer held accountable for the previous decisions they made or anything they worked on, even if it costs the business money. 

- Poor project management (hint: The Mythical Man Month was written in 1975, why are these mistakes still being made?)

- Hiring Graduates for numbers (as many staff are retiring every year) into roles which are not clear cut or well defined. I've seen some graduates with computer science or engineering degrees put into project manager roles. 

- Rife with focus on business processes instead of getting things done, politics, bureaucracy, over complication: I work a set number of hours on a set project, why do I need to fill in a time she
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 5 — `016c342308a0`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Fun interactions with co-workers and customers.
Fun work environment, especially in the evenings. The work environment was uptight when managers were around but in the evenings when only the front desk assistant manager is around things are more relaxed. 
They hire several time-part employees instead of hiring 1 or 2 full-time employees. This way they don't have to give benefits to most of their employees.
Management really didn't care about their front desk employees. Not a lot of training for new employees and basically no opportunity to move into more senior positions if you start out in the front desk.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 6 — `352952a16ca3`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
software development interview question
Implement Queue Data Structure using Array with all functions like pop, push, top, size, etc.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 7 — `b1fba397a318`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Prepare me for an interview on HTML
Describe the difference between a `cookie`, `sessionStorage` and `localStorage`.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 8 — `f9db63af3ace`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
I need programming interview questions
What is the benefit of component stack trace from error boundary?
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 9 — `bc67528e52f2`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Application development interview question
What features would you change/implement to an application to make it faster?
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 10 — `32041efd20d6`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Design a system to manage and process Internet of Things (IoT) data.
Focus on handling large-scale data influx, real-time processing, data storage, and analytics.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 11 — `ceac176c74f5`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
What is Infrastructure as Code (IaC) and its significance in DevOps?
IaC is the management of infrastructure (networks, virtual machines, load balancers, etc.) in a descriptive model, using code, which increases development and deployment speed.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 12 — `e57af8d313bf`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
software development interview question
Given an array of integers A and an integer B. Find the total number of subarrays having bitwise XOR of all elements equal to k.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 13 — `20cdd535c094`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
machine learning interview question
Name and define techniques used to find similarities in the recommendation system.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 14 — `7cea24b79346`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
software development interview question
You have been given a 2-D array 'mat' of size 'N x M' where 'N' and 'M' denote the number of rows and columns, respectively. The elements of each row are sorted in non-decreasing order. Moreover, the first element of a row is greater than the last element of the previous row (if it exists). You are given an integer ‘target’, and your task is to find if it exists in the given 'mat' or not.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 15 — `bd45334052c2`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 前端开发工程师 |
| Source | hf_qa |
| Quality Score | 0.60 |
| Outcome | unknown |
| Turns | 6 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Can you give me interview questions about Vue?
How can you write duplicate virtual nodes in a component?
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我是一名前端开发，主要使用 Vue.js 框架，有多个项目经验

**[tech_qa]** 🎙 Interviewer: Can you give me interview questions about Vue?

**[tech_qa]** 👤 Candidate: Sure, common Vue interview questions include: Vue 2 vs Vue 3 differences, reactivity system, lifecycle hooks, and component communication

**[project_deep_dive]** 🎙 Interviewer: How can you write duplicate virtual nodes in a component?

**[project_deep_dive]** 👤 Candidate: In Vue, you can use v-for directive to render duplicate virtual nodes, or manually create VNodes with render functions for more control

---

## Record 16 — `a47a2aed3da6`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Prepare me for an interview for a software engineering role
What is the difference between a parameter and an argument
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 17 — `2d5677066f9b`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Can you give me interview questions about JavaScript?
How do you write multi-line strings in template literals
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 18 — `88808db3f4b8`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | unknown |
| Source | hf_qa |
| Quality Score | 0.50 |
| Outcome | unknown |
| Turns | 10 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Short-lived job, resigned
You work with a large team, work with experienced people, and the salary was good. They promised an opportunity to reapply for promotions within the company. Fridays seemed relaxed, but too many meetings. Hiring younger employees, oldies are being laid off.
The HR team is invisible if you aren't a senior employee, even the exit process was hard to navigate.  Job wasn't what the company promised. People will try to dump work on you, resist it. Stand up for yourself. You'll need patience.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己

**[intro]** 👤 Candidate: 我有相关工作经验，熟悉团队协作和项目流程

**[project_deep_dive]** 🎙 Interviewer: 你之前的工作经历中，团队规模如何？

**[project_deep_dive]** 👤 Candidate: 我曾在大型团队工作，与经验丰富的同事合作，薪资不错

**[tech_qa]** 🎙 Interviewer: 公司文化方面有什么特点？

**[tech_qa]** 👤 Candidate: 周五比较轻松，但会议太多，公司在招聘年轻员工，老员工被裁

**[tech_qa]** 🎙 Interviewer: HR 支持怎么样？

**[tech_qa]** 👤 Candidate: HR 对非高级员工不透明，离职流程难处理

**[tech_qa]** 🎙 Interviewer: 工作内容符合预期吗？

**[tech_qa]** 👤 Candidate: 工作与公司承诺不符，同事会推卸工作，需要坚持自我和耐心

---

## Record 19 — `288646957f54`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
What are common interview questions for JavaScript?
Best way to detect `undefined` object property in JavaScript.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 20 — `38fbe44ead0c`
| Field | Value |
|-------|-------|
| Company | Microsoft |
| Position | Partner Architect |
| Source | hf_qa |
| Quality Score | 0.60 |
| Outcome | unknown |
| Turns | 10 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Partner Architect in Microsoft India
Best office environment
Best place to work - perks, benefits, culture
Less onsite changes to work or move to new  role outside region
Internal Politics
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的职业背景

**[intro]** 👤 Candidate: 我是一名架构师，有多年云服务和解决方案设计经验，目前在微软印度担任 Partner Architect

**[tech_qa]** 🎙 Interviewer: Best office environment

**[tech_qa]** 👤 Candidate: 微软印度办公室提供现代化的设施、协作空间和灵活的工作安排，营造了高效创新的环境

**[tech_qa]** 🎙 Interviewer: Best place to work - perks, benefits, culture

**[tech_qa]** 👤 Candidate: 作为最佳雇主，微软提供全面的福利包，包括健康保险、股票期权、学习津贴，以及包容和多元的文化

**[project_deep_dive]** 🎙 Interviewer: Less onsite changes to work or move to new role outside region

**[project_deep_dive]** 👤 Candidate: 在微软，跨区域角色调动机会较少，但内部有清晰的职业发展路径和内部转岗机制支持员工成长

**[tech_qa]** 🎙 Interviewer: Internal Politics

**[tech_qa]** 👤 Candidate: 像任何大公司一样，微软也存在一些内部政治，但整体文化强调透明和协作，减少了负面影响

---

## Record 21 — `2b8610864dc5`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
The days seem never-ending
Vacation time, onsite daycare, solid maternity leave
Low pay, bad schedules, management is all talk with little action or follow up
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 22 — `c14147819be2`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 数据分析师 |
| Source | hf_qa |
| Quality Score | 0.50 |
| Outcome | unknown |
| Turns | 4 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
data analysis interview question
What data analytics tools did you use on your most recent project, and why did you choose them?
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的背景

**[intro]** 👤 Candidate: 我是一名数据分析师，有电商和金融行业的数据分析经验，熟悉 SQL 和 Python

**[project_deep_dive]** 🎙 Interviewer: What data analytics tools did you use on your most recent project, and why did you choose them?

**[project_deep_dive]** 👤 Candidate: In my most recent project, I used Python with pandas for data cleaning, SQL for querying, and Tableau for visualization. I chose them because Python is flexible for scripting, SQL is efficient for large datasets, and Tableau provides interactive dashboards for stakeholders.

---

## Record 23 — `79036d19ddf3`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
software development interview question
The problem is to find the shortest distances between every pair of vertices in a given edge-weighted directed graph. The graph is represented as an adjacency matrix of size n*n. Matrix[i][j] denotes the weight of the edge from i to j. If Matrix[i][j]=-1, it means there is no edge from i to j.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 24 — `502fa34c2109`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | github_md |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
1.笔试：
选择填空 + 三道编程（其中一道肯定与机器学习相关，我那次是，写一个朴素贝叶斯，然后一个sql + leetcode那种题目，秋招也做了一次笔试，有一题是，计算auc）
2.一面：
不知道是不是因为实习，面的不难。而且就一面。自我介绍以后。就是介绍项目，聊细节，聊算法，很多为什么？有什么效果？全程没有问其他的算法问题，基本都是围绕项目展开。然后开始聊比赛，聊特征工程，全程30分钟，因为安排30分钟一批人。面我的是数据分析，他说他是部门leader，决定权在他，就一面，主要是做金融风控。
3.hr面
 面完三天之内给反馈，周五下午四点半的电话，hr小姐姐问了基本情况，给了口头offer，然后发了意向书，携程金融风控方向，机器学习岗位。
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---

## Record 25 — `745f225de604`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | github_md |
| Quality Score | 0.78 |
| Outcome | rejected |
| Turns | 24 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
一面：
1、 自我介绍
2、 你使用过的优化器有哪些，简单介绍一下
3、 类案推荐项目结果怎么样，如何评测的？
4、 一篇文书里面多个案件的情况是如何处理的？
5、 长文本的问题是如何解决的？
6、 有什么要问我的吗？
一面比较简单
二面：
1、 聊项目
2、 你在项目中属于什么角色？
3、 遇到不会的问题一般怎么解决？
4、 师兄对你帮助大吗？
5、 合肥和北京你想去哪里？
6、 对薪资有什么要求？
7、 凉凉
```

### Structured Turns
**[intro]** 🎙 Interviewer: 先做个自我介绍吧

**[intro]** 👤 Candidate: 我是算法工程师，主要做 NLP 和推荐系统，有类案推荐项目经验

**[tech_qa]** 🎙 Interviewer: 你使用过的优化器有哪些，简单介绍一下

**[tech_qa]** 👤 Candidate: 常用 SGD、Adam、RMSprop。SGD 简单但收敛慢，Adam 自适应学习率，RMSprop 适合非平稳目标

**[project_deep_dive]** 🎙 Interviewer: 类案推荐项目结果怎么样，如何评测的？

**[project_deep_dive]** 👤 Candidate: 项目准确率 85%，评测用了 Precision@K、Recall@K 和 NDCG 指标

**[project_deep_dive]** 🎙 Interviewer: 一篇文书里面多个案件的情况是如何处理的？

**[project_deep_dive]** 👤 Candidate: 用文本分割技术，按案件边界切分，再分别做特征提取和推荐

**[project_deep_dive]** 🎙 Interviewer: 长文本的问题是如何解决的？

**[project_deep_dive]** 👤 Candidate: 采用层次化模型，先分段编码，再聚合，或者用 Transformer 的滑动窗口

**[reverse]** 🎙 Interviewer: 有什么要问我的吗？

**[reverse]** 👤 Candidate: 团队目前的技术栈和未来规划是什么？

**[project_deep_dive]** 🎙 Interviewer: 聊一下你的项目

**[project_deep_dive]** 👤 Candidate: 我主导了类案推荐系统的设计和实现，从数据清洗到模型部署

**[project_deep_dive]** 🎙 Interviewer: 你在项目中属于什么角色？

**[project_deep_dive]** 👤 Candidate: 我是核心开发，负责算法选型和工程落地

**[tech_qa]** 🎙 Interviewer: 遇到不会的问题一般怎么解决？

**[tech_qa]** 👤 Candidate: 先查文档和论文，再和同事讨论，必要时做实验验证

**[tech_qa]** 🎙 Interviewer: 师兄对你帮助大吗？

**[tech_qa]** 👤 Candidate: 帮助很大，尤其在项目初期提供了很多架构建议

**[tech_qa]** 🎙 Interviewer: 合肥和北京你想去哪里？

**[tech_qa]** 👤 Candidate: 我倾向于北京，因为技术氛围更浓，机会更多

**[tech_qa]** 🎙 Interviewer: 对薪资有什么要求？

**[tech_qa]** 👤 Candidate: 期望薪资在行业平均水平以上，具体可以面议

---

## Record 26 — `612877810cc3`
| Field | Value |
|-------|-------|
| Company | 搜狗 |
| Position | 算法工程师 |
| Source | github_md |
| Quality Score | 0.88 |
| Outcome | unknown |
| Turns | 30 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
1.lr为什么用sigmoid函数作为概率函数。我：lr是基于伯努利分布为假设的，伯努利分布的指数形式就是sigmoid函数，而且sigmoid函数可以将数据压缩到0-1内，以便表示概率。
2.介绍下word2vec，说说word2vec和fasttext的区别。我：balabalabala，说的貌似还行，面试官点头
3.印象深刻的推导：
推导下word2vec里面的一个模型CBOW吧。后悔没看，哭了，我说不会。
那推导下SVM吧。这个我会，推出来了，但是到对偶条件这里，面试官问为什么能用对偶条件，我没答上来，还是太菜。
那再推下lr吧。这次顺利的推了出来，面试官问的问题也回答了上来。顺利通过了。
4.算法题：求最长回文子串，没错，和前面快手一面问的笔试题一样，答上了。
5.概率题，严格来说，这道题不是我遇见的，是我同学面搜狗的时候被问到的，我觉得很有意思，而且我们都不知道答案，请大佬解答：
一共54张扑克牌，我抽了几张牌（大于2张），有两种场景：
1.我说我有小王；
2.我说我有大王；
这两种情况，哪种有双王的概率更高？

这题我是一脸懵逼的，求各位大佬解答！
2.搜狗二面：
1.xgb的loss函数的推导（mse以及非mse形式），以及求解推导。
推出来了；
2.求最大连续子列和，要求时间空间复杂度最小。
很简单；
3.xgb是如何实现并行的。
保存预排序的block，用进程间的通信并行寻找最优分裂点。
4.lgb的直方图优化算法说说。
随便说了说，面试官也没深问。
5.讲比赛，讲项目。
balabalabal总之二面持续了差不多一小时
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己

**[intro]** 👤 Candidate: 我是算法工程师，有机器学习和 NLP 项目经验，熟悉 XGBoost、Word2Vec 等模型

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你的项目或比赛经历

**[project_deep_dive]** 👤 Candidate: 我参与过文本分类和推荐系统比赛，主要用 XGBoost 和深度学习模型，在特征工程和模型调优上有经验

**[tech_qa]** 🎙 Interviewer: 逻辑回归为什么用 sigmoid 函数作为概率函数？

**[tech_qa]** 👤 Candidate: LR 基于伯努利分布假设，其指数形式就是 sigmoid 函数，而且 sigmoid 可以将数据压缩到 0-1 内表示概率

**[tech_qa]** 🎙 Interviewer: 介绍下 Word2Vec，说说 Word2Vec 和 FastText 的区别

**[tech_qa]** 👤 Candidate: Word2Vec 通过 CBOW 或 Skip-gram 学习词向量，FastText 引入子词信息，能处理未登录词，训练更快

**[tech_qa]** 🎙 Interviewer: 推导一下 Word2Vec 的 CBOW 模型

**[tech_qa]** 👤 Candidate: 这个我不会

**[tech_qa]** 🎙 Interviewer: 那推导一下 SVM 吧

**[tech_qa]** 👤 Candidate: SVM 通过最大化间隔推导出优化问题，使用拉格朗日乘子法得到对偶形式

**[tech_qa]** 🎙 Interviewer: 为什么能用对偶条件？

**[tech_qa]** 👤 Candidate: 这个我没答上来

**[tech_qa]** 🎙 Interviewer: 再推导一下逻辑回归

**[tech_qa]** 👤 Candidate: 从伯努利分布推导出似然函数，取对数后最大化，得到梯度下降更新公式

**[scenario]** 🎙 Interviewer: 算法题：求最长回文子串

**[scenario]** 👤 Candidate: 可以用中心扩展法或动态规划，时间复杂度 O(n^2)，空间 O(1) 或 O(n^2)

**[scenario]** 🎙 Interviewer: 概率题：54 张扑克牌，抽几张牌（大于 2 张），有两种场景：1. 我说我有小王；2. 我说我有大王；哪种情况有双王的概率更高？

**[scenario]** 👤 Candidate: 这个我不确定

**[tech_qa]** 🎙 Interviewer: XGBoost 的 loss 函数推导（MSE 和非 MSE 形式），以及求解推导

**[tech_qa]** 👤 Candidate: 从泰勒展开推导损失函数，MSE 时二阶导为常数，非 MSE 时用二阶近似，通过贪心算法寻找最优分裂点

**[scenario]** 🎙 Interviewer: 求最大连续子列和，要求时间空间复杂度最小

**[scenario]** 👤 Candidate: 用 Kadane 算法，时间复杂度 O(n)，空间 O(1)

**[tech_qa]** 🎙 Interviewer: XGBoost 如何实现并行？

**[tech_qa]** 👤 Candidate: 保存预排序的 block，用进程间通信并行寻找最优分裂点

**[tech_qa]** 🎙 Interviewer: LightGBM 的直方图优化算法说说

**[tech_qa]** 👤 Candidate: 将连续特征分桶成直方图，减少计算量，支持并行和缓存优化

**[project_deep_dive]** 🎙 Interviewer: 详细讲讲你的比赛和项目

**[project_deep_dive]** 👤 Candidate: 在文本分类比赛中，我用了 XGBoost 和 BERT 融合，通过特征交叉和调参提升了准确率

---

## Record 27 — `e16134f1810a`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | github_md |
| Quality Score | 0.88 |
| Outcome | unknown |
| Turns | 40 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
[author_redacted]
来源：https://www.nowcoder.com/discuss/239826
声明：本文仅用于学习交流，非商业用途，如有侵权请联系删除～
**一面 40min**
梯度下降为什么可以用当前点的梯度作为参数的最优更新方向？
 知道二阶优化算法吗？牛顿法的原理？
 说说AdaGrad，momentum动量，有什么作用？
 LSTM反向传播怎么进行的？为什么能减少梯度消失？
 有n个样本，分别有不同的权重，如何按照这个权重自己构造一种抽样？
 n很大的时候如何改进？
 有一个游戏地图，可以上下左右走，有障碍物，如何找到起始点和终点的最短距离？
 如果地图很大，有什么改进方法？
**二面 1h**
项目逐个问，关注细节，你的角色，如何团队协作，有什么收获等等。扣得很细
推一下LSTM公式
 LSTM如何减少梯度消失梯度爆炸？
 CNN和BP神经网络反向传播，w和b的更新公式是否一样？
 样本不平衡如何解决？
 L1正则化和L2正则化区别？为什么L1能产生稀疏性？
 easy-ensemble是什么？
 给你offer的话能来实习吗？（当然可以，b站就在学校边上。当时听到这个一度以为很有希望😂😂）
 下面和我介绍了下他们团队的方向。
**三面 40min**
介绍一个最熟悉的项目，问了很多细节
 算法题：给一个二叉树，判断是否是二叉搜索树
 未来2-3年的目标
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己

**[intro]** 👤 Candidate: 我是计算机专业学生，有机器学习和深度学习项目经验，熟悉常见算法和框架

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你最熟悉的项目

**[project_deep_dive]** 👤 Candidate: 我做过一个基于 LSTM 的时间序列预测项目，负责模型设计和调优

**[tech_qa]** 🎙 Interviewer: 梯度下降为什么可以用当前点的梯度作为参数的最优更新方向？

**[tech_qa]** 👤 Candidate: 梯度方向是函数在该点局部上升最快的方向，取负梯度就是下降最快的方向

**[tech_qa]** 🎙 Interviewer: 知道二阶优化算法吗？牛顿法的原理？

**[tech_qa]** 👤 Candidate: 牛顿法利用二阶导数（Hessian 矩阵）来加速收敛，通过二次近似找到极值点

**[tech_qa]** 🎙 Interviewer: 说说 AdaGrad 和 momentum 动量，有什么作用？

**[tech_qa]** 👤 Candidate: AdaGrad 自适应调整学习率，适合稀疏数据；momentum 引入历史梯度方向，减少震荡

**[tech_qa]** 🎙 Interviewer: LSTM 反向传播怎么进行的？为什么能减少梯度消失？

**[tech_qa]** 👤 Candidate: LSTM 通过门控机制（遗忘门、输入门、输出门）控制信息流，梯度可以沿时间步长距离传播，减少消失

**[tech_qa]** 🎙 Interviewer: 有 n 个样本，分别有不同的权重，如何按照这个权重自己构造一种抽样？

**[tech_qa]** 👤 Candidate: 可以用轮盘赌算法，根据权重计算累积分布，然后随机抽样

**[tech_qa]** 🎙 Interviewer: n 很大的时候如何改进？

**[tech_qa]** 👤 Candidate: 可以用别名采样（Alias Method），将复杂度从 O(n) 降到 O(1)

**[scenario]** 🎙 Interviewer: 有一个游戏地图，可以上下左右走，有障碍物，如何找到起始点和终点的最短距离？

**[scenario]** 👤 Candidate: 用 BFS 遍历网格，标记已访问节点，遇到障碍跳过，找到终点时返回步数

**[scenario]** 🎙 Interviewer: 如果地图很大，有什么改进方法？

**[scenario]** 👤 Candidate: 可以用 A* 算法，结合启发式函数（如曼哈顿距离）来加速搜索

**[tech_qa]** 🎙 Interviewer: 推一下 LSTM 公式

**[tech_qa]** 👤 Candidate: LSTM 公式包括遗忘门 f_t = σ(W_f·[h_{t-1}, x_t] + b_f)，输入门 i_t = σ(W_i·[h_{t-1}, x_t] + b_i)，输出门 o_t = σ(W_o·[h_{t-1}, x_t] + b_o)，细胞状态更新 C_t = f_t * C_{t-1} + i_t * tanh(W_c·[h_{t-1}, x_t] + b_c)，隐藏状态 h_t = o_t * tanh(C_t)

**[tech_qa]** 🎙 Interviewer: LSTM 如何减少梯度消失和梯度爆炸？

**[tech_qa]** 👤 Candidate: 通过门控机制控制梯度流，遗忘门可以保留长期依赖，减少梯度消失；梯度裁剪可以防止爆炸

**[tech_qa]** 🎙 Interviewer: CNN 和 BP 神经网络反向传播，w 和 b 的更新公式是否一样？

**[tech_qa]** 👤 Candidate: 原理一样，都是梯度下降，但 CNN 有卷积核和池化操作，梯度计算涉及局部连接和参数共享

**[tech_qa]** 🎙 Interviewer: 样本不平衡如何解决？

**[tech_qa]** 👤 Candidate: 可以用过采样（如 SMOTE）、欠采样、调整类别权重、使用 F1 等指标评估

**[tech_qa]** 🎙 Interviewer: L1 正则化和 L2 正则化区别？为什么 L1 能产生稀疏性？

**[tech_qa]** 👤 Candidate: L1 是绝对值惩罚，L2 是平方惩罚。L1 在零点不可导，优化时容易将参数推到零，产生稀疏解

**[tech_qa]** 🎙 Interviewer: easy-ensemble 是什么？

**[tech_qa]** 👤 Candidate: easy-ensemble 是一种处理不平衡数据的方法，通过欠采样多数类生成多个平衡子集，训练多个分类器后集成

**[reverse]** 🎙 Interviewer: 给你 offer 的话能来实习吗？

**[reverse]** 👤 Candidate: 当然可以，公司就在学校边上，很方便

**[closing]** 🎙 Interviewer: 介绍一下我们团队的方向

**[closing]** 👤 Candidate: 好的，谢谢介绍

**[scenario]** 🎙 Interviewer: 算法题：给一个二叉树，判断是否是二叉搜索树

**[scenario]** 👤 Candidate: 可以用中序遍历，检查序列是否严格递增；或者递归检查每个节点是否在合法范围内

**[reverse]** 🎙 Interviewer: 未来 2-3 年的目标是什么？

**[reverse]** 👤 Candidate: 希望深入某个领域，比如强化学习或大模型，并积累工业级项目经验

---

## Record 28 — `62c51aa12f3c`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | github_md |
| Quality Score | 0.88 |
| Outcome | unknown |
| Turns | 24 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
1、算法题
大数乘法
2、项目相关
3、其他（我之前主要做医疗相关的内容）
医疗和普通数据有什么区别：
​	1、数据少
​	2、数据有些比较大                如何解决数据少的问题？ 数据增强，减小模型
​	3、卷积操作的计算量
​	4、inception里如何减少计算量
​	5、反卷积的操作
​	6、是否了解传统视觉方法
​	7、光流法是否了解
​	8、iou如何计算
​	9、mIoU如何计算
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要做医疗相关的计算机视觉和深度学习，熟悉卷积网络和传统视觉方法

**[scenario]** 🎙 Interviewer: 我们来一道算法题：实现大数乘法

**[scenario]** 👤 Candidate: 我会用模拟竖式乘法，处理进位，时间复杂度 O(n*m)，空间 O(n+m)

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你医疗相关的项目

**[project_deep_dive]** 👤 Candidate: 我做过医疗影像分析，比如肿瘤检测和分割任务

**[tech_qa]** 🎙 Interviewer: 医疗数据和普通数据有什么区别？

**[tech_qa]** 👤 Candidate: 医疗数据通常样本少、数据量大（如高分辨率影像）、标注成本高

**[tech_qa]** 🎙 Interviewer: 如何解决数据少的问题？

**[tech_qa]** 👤 Candidate: 可以用数据增强、迁移学习、小样本学习，或者减小模型复杂度

**[tech_qa]** 🎙 Interviewer: 卷积操作的计算量怎么分析？

**[tech_qa]** 👤 Candidate: 计算量主要来自乘加操作，公式是输出尺寸 * 卷积核尺寸 * 输入通道 * 输出通道

**[tech_qa]** 🎙 Interviewer: Inception 里如何减少计算量？

**[tech_qa]** 👤 Candidate: 使用 1x1 卷积降维，并行不同尺寸卷积核，以及深度可分离卷积

**[tech_qa]** 🎙 Interviewer: 反卷积的操作是什么？

**[tech_qa]** 👤 Candidate: 反卷积也叫转置卷积，通过插值和卷积实现上采样，常用于分割和生成任务

**[tech_qa]** 🎙 Interviewer: 是否了解传统视觉方法？

**[tech_qa]** 👤 Candidate: 了解，比如 SIFT、HOG 特征提取，SVM 分类器，在深度学习前广泛应用

**[tech_qa]** 🎙 Interviewer: 光流法是否了解？

**[tech_qa]** 👤 Candidate: 光流法估计像素在连续帧间的运动，常用 Lucas-Kanade 或 Horn-Schunck 方法

**[tech_qa]** 🎙 Interviewer: IoU 如何计算？

**[tech_qa]** 👤 Candidate: IoU = 交集面积 / 并集面积，用于评估检测框或分割掩码的重叠度

**[tech_qa]** 🎙 Interviewer: mIoU 如何计算？

**[tech_qa]** 👤 Candidate: mIoU 是各类别 IoU 的平均值，常用于语义分割的评估指标

---

## Record 29 — `c965ac019164`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | github_md |
| Quality Score | 0.50 |
| Outcome | offer |
| Turns | 8 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
到今天秋招的互联网也是基本结束了，有些公司不敢投（比如字节，阿里），有些公司不想投（比如拼多多），出去这些不敢的和不想基本把能叫上名的公司投了一遍，笔试也没少做，但是面试的少之又少，CV算法真的太恐怖了今年。很庆幸自己能顺利上岸。总结自己的秋招路程，大大小小的面试搞了10几家，也在面试中学了不少东西，但是更多的是意识到了有很多很多不足，CPP，深度学习，图像理解，论文量，Linux甚至是Python这些都有着多多少少问题，接下来三个月说长不长说短不短，准备安心投入到科研里，多复现一些Object Detection的论文，系统的学习Python，熟练一个框架，尽量去公司能早一点下班，2333。
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己

**[intro]** 👤 Candidate: 我是计算机视觉方向的应届生，主要研究目标检测，有相关项目经验

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你简历上的目标检测项目

**[project_deep_dive]** 👤 Candidate: 我复现过 YOLO 和 Faster R-CNN，在 COCO 数据集上做过实验，优化了 anchor 设计和后处理

**[tech_qa]** 🎙 Interviewer: 深度学习中的过拟合问题如何解决？

**[tech_qa]** 👤 Candidate: 可以用 Dropout、数据增强、正则化、早停等方法

**[tech_qa]** 🎙 Interviewer: Python 中的 GIL 是什么，对多线程有什么影响？

**[tech_qa]** 👤 Candidate: GIL 是全局解释器锁，它限制同一时间只有一个线程执行 Python 字节码，影响 CPU 密集型多线程性能

---

## Record 30 — `cbc8cbbbf9fb`
| Field | Value |
|-------|-------|
| Company | unknown |
| Position | 算法工程师 |
| Source | hf_qa |
| Quality Score | 0.72 |
| Outcome | unknown |
| Turns | 12 |

**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_

### Raw Text
```
Great people, very supporting and considerate.  Lots of opportunties for growth and contribution.
Excellent opportunities for onsite experience on interesting projects.  Opportunity to work on an international level.  Supportive management.  Good training programme. Multi award winning company.
limited design experience for those taking their year out from site- but this is understandable considering the nature of the company.
```

### Structured Turns
**[intro]** 🎙 Interviewer: 请先简单介绍一下你自己和你的技术背景

**[intro]** 👤 Candidate: 我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构

**[project_deep_dive]** 🎙 Interviewer: 介绍一下你用 Transformer 做过的项目

**[project_deep_dive]** 👤 Candidate: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91

**[tech_qa]** 🎙 Interviewer: 什么是梯度消失问题？如何缓解？

**[tech_qa]** 👤 Candidate: 梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解

**[tech_qa]** 🎙 Interviewer: BatchNorm 和 LayerNorm 有什么区别？

**[tech_qa]** 👤 Candidate: BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN

**[tech_qa]** 🎙 Interviewer: Transformer 中 Multi-Head Attention 的作用是什么？

**[tech_qa]** 👤 Candidate: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性

**[tech_qa]** 🎙 Interviewer: 过拟合的原因是什么，如何解决？

**[tech_qa]** 👤 Candidate: 原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停

---
