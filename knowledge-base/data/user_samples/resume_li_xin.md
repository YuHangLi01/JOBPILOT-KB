# 李欣 · 前端工程师简历

**目标岗位：** 高级前端工程师 / 前端架构师  
**工作经验：** 4  
**所在城市：** 上海  
**联系邮箱：** [已脱敏]

---

## 教育背景

**同济大学** · 软件工程 · 本科  
2016.09 – 2020.06 | CET-6 571

---

## 工作经历

### 蚂蚁集团 · 高级前端工程师（2022.07 – 至今）

- 负责蚂蚁财富 Web 端核心交易链路，日 PV 约 1000 万，维护 React 17 → React 18 平滑迁移方案
- 主导微前端架构改造（基于 qiankun），将 10 个业务子应用解耦上线，发布周期从 2 周缩短至 3 天
- 与设计系统团队协作，封装 Design Token 方案，主题切换支持 100+ 主题变量零代码修改
- 优化关键路径渲染：First Contentful Paint 从 3.2s 降至 1.4s，Lighthouse 评分 90+
- 实现 E2E 测试体系（Playwright），关键链路覆盖率从 0 到 80%，线上缺陷率下降 35%

### 网易 · 前端工程师（2020.07 – 2022.06）

- 开发网易云音乐 Web 版播放器核心模块，使用 Web Audio API 实现均衡器与音效处理
- 搭建 BFF 层（Node.js + Koa），API 接口聚合降低前端与后端耦合度
- 封装公司级 UI 组件库（Vue 3 + TypeScript），文档站点通过 VitePress 自动生成

---

## 技术栈

| 类别 | 技能 |
|------|------|
| 框架 | React 18、Vue 3、Next.js |
| 语言 | TypeScript、JavaScript ES2022 |
| 工程化 | Webpack 5、Vite、Rollup |
| 微前端 | qiankun、Module Federation |
| 测试 | Jest、Testing Library、Playwright |
| 样式 | Tailwind CSS、CSS Modules、styled-components |
| Node.js | Koa、Express、Nest.js |
| 可视化 | ECharts、D3.js、Three.js |

---

## 项目经历

### 财富投资微前端平台 · 蚂蚁集团（2023.03 – 2023.11）

**背景：** 多支付宝业务线共用同一前端 Repo，发布冲突频繁、构建时间超 20 分钟  
**职责：** 前端 Owner  
**方案：**
- 基于 qiankun 将各业务线拆分为独立子应用，主应用只负责路由和沙箱注册
- 各子应用独立 CI/CD，构建时间降至平均 4 分钟
- 设计跨应用状态共享方案（基于 EventBus + LocalStorage 快照）

**成果：** 发布频率提升 3×，跨团队依赖冲突清零

### 云音乐 Web 播放器 · 网易（2021.01 – 2022.06）

**背景：** 旧播放器使用 Flash，在现代浏览器下不可用  
**方案：**
- Web Audio API + AudioWorklet 实现 5 段均衡器
- 使用 HLS.js 支持高码率流媒体自适应  
- Service Worker 缓存近期播放曲目，离线可用

---

## 开源贡献

- **ant-design** · 修复 DatePicker 在时区偏移场景下的显示错误（Issue #39201）
- 个人开源项目 `react-virtual-scroll-pro`：支持动态高度的虚拟滚动组件，周下载量 3000+

---

## 证书 & 荣誉

- 蚂蚁集团 2023 年度 "优秀员工" 奖项
- Google UX Design Professional Certificate
