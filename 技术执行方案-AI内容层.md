# AI综合创作平台 — AI内容层 技术执行方案

> **文档版本:** v1.1（更新：境外/多语言/模型暗换/办公导出）
> **交付范围:** AI内容创作引擎（AI写作 / 文生图 / 图片编辑 / 视频生成 + 模型智能路由）
> **交付形式:** 后端API服务，HTTP JSON接口
> **目标运行环境:** 境外服务器（兼容全球用户）
> **预估工期:** 22个工作日

---

## 目录

1. [项目概述与范围边界](#1-项目概述与范围边界)
2. [系统架构设计](#2-系统架构设计)
3. [技术栈](#3-技术栈)
4. [AI模型选型与境外可用性分析](#4-ai模型选型与境外可用性分析)
5. [多语言支持策略](#5-多语言支持策略)
6. [模型智能路由（暗换引擎）](#6-模型智能路由暗换引擎)
7. [API接口契约](#7-api接口契约)
8. [数据模型设计](#8-数据模型设计)
9. [数据库设计](#9-数据库设计)
10. [模型适配器详细设计](#10-模型适配器详细设计)
11. [Office办公内容导出](#11-office办公内容导出)
12. [异步任务引擎设计](#12-异步任务引擎设计)
13. [错误处理与容错策略](#13-错误处理与容错策略)
14. [与其他模块对接方案](#14-与其他模块对接方案)
15. [实施路线图与工期](#15-实施路线图与工期)
16. [验收标准](#16-验收标准)

---

## 1. 项目概述与范围边界

### 1.1 项目定位

本方案覆盖AI综合创作平台的 **AI内容创作层** —— 统一接入和管理各类AI大模型，为APP双端（Android + iOS）用户提供标准化的AI创作能力。平台面向**境外用户**，支持**中/英/泰/越南/马来西亚**五种语言，集成**模型智能路由**功能以实现成本与质量的最佳平衡。

### 1.2 范围边界

| 范围 | 内容 |
|------|------|
| **✅ 本方案交付** | AI写作（文案/公文/论文/脚本/润色/翻译/多语言等） |
| | 文生图（写实/二次元/国风/海报/LOGO等） |
| | 图片编辑（智能抠图/超清放大/去水印/局部重绘/风格转换/瑕疵修复） |
| | 视频生成（文生视频/图生视频） |
| | 模型智能路由（暗换引擎 — 用户选高价模型、系统自动用低价模型执行） |
| | 统一模型调度与切换 |
| | 任务记录与历史查询 |
| | 模型适配器（插件化框架，支持快速新增模型） |
| | Office格式导出（AI生成内容 → Word/Excel/PPT） |
| | 回调接口（通知计费系统扣费，含暗换场景的计费金额计算） |
| | 各模型计费标准对外展示（供客户选择参考） |
| **❌ 不由本方案交付** | 用户注册/登录/权限系统 |
| | 会员体系与套餐管理 |
| | Token充值/余额管理/支付系统（含跨境支付蚂蚁金服） |
| | 管理后台页面（用户管理/数据统计/订单管理） |
| | 前端APP UI页面开发（仅提供API，不负责前端对接） |
| | 在线Office编辑器（Word/Excel/PPT在线编辑功能） |

### 1.3 核心特性

| 特性 | 说明 |
|------|------|
| **多语言支持** | 中/英/泰语/越南语/马来西亚语，AI写作全语种覆盖 |
| **境外可用** | 所有对接的AI模型在境外可正常调用 |
| **模型暗换** | 用户选择ChatGPT等级别时，系统自动用性价比更高的模型执行 |
| **Office导出** | AI生成内容一键导出为.docx/.xlsx/.pptx格式 |
| **插件化适配器** | 每个模型独立文件，新增=新增，不改核心 |
| **统一接口** | 外部系统看到的只有一套API，所有模型差异由适配器层屏蔽 |

---

## 2. 系统架构设计

### 2.1 整体架构图

```
                    APP双端（Android + iOS，境外访问）
                               │
                          ┌────┴────┐
                          │  CDN/LB  │
                          └────┬────┘
                               │
                    HTTP API (统一接口)
                               ▼
┌─────────────────────────────────────────────────────────────┐
│               AI 内容编排服务（本方案交付）                      │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐     │
│  │             统一API网关                              │     │
│  │  POST /v1/generate    ← 统一生成入口                  │     │
│  │  POST /v1/generate/batch  ← 批量生成                 │     │
│  │  GET  /v1/tasks/{id}  ← 任务状态与结果查询             │     │
│  │  GET  /v1/models      ← 可用模型列表（含计费标准）      │     │
│  │  POST /v1/callback/charge  ← 回调通知（计费系统）      │     │
│  └────────────────────┬────────────────────────────────┘     │
│                       │                                       │
│  ┌────────────────────▼────────────────────────────────┐     │
│  │             模型智能路由器（核心增值模块）                │     │
│  │                                                       │     │
│  │ 输入: display_model (用户选的, 如GPT-4o) + 任务类型    │     │
│  │ 输出: actual_model  (实际执行的, 如deepseek-chat)      │     │
│  │                                                       │     │
│  │ 路由规则:                                              │     │
│  │  - text/简单任务 → 最便宜模型                           │     │
│  │  - text/翻译任务 → 目标语言能力最强的低价模型            │     │
│  │  - image/标准 → Flux Dev (比DALL-E便宜3倍)            │     │
│  │  - image/商业海报 → 规则直通高质模型                    │     │
│  │  - 规则可动态配置（后端管理员调整）                     │     │
│  └────────────────────┬────────────────────────────────┘     │
│                       │                                       │
│  ┌────────────────────▼────────────────────────────────┐     │
│  │             模型路由分发                               │     │
│  │  根据 actual_model → 路由到对应适配器                   │     │
│  └──┬──────────┬──────────┬───────────────────────────┘     │
│     │          │          │                                   │
│  ┌──▼────┐  ┌──▼──────┐  ┌──▼────────┐                      │
│  │文字适配器 │  │图片适配器 │  │ 视频适配器   │                   │
│  │         │  │         │  │            │                   │
│  │DeepSeek │  │Flux     │  │Runway      │                   │
│  │Claude   │  │SD       │  │Sora        │                   │
│  │GPT      │  │DALL-E   │  │(无可灵)    │                   │
│  │(无文心)  │  │Midjourney│ │            │                   │
│  └──┬──────┘  └──┬───────┘  └──┬────────┘                   │
│     │            │             │                             │
│  ┌──▼────────────▼─────────────▼──────────────────────┐    │
│  │             异步任务引擎                                │    │
│  │  同步（文字<5秒）→ 实时返回                             │    │
│  │  异步（图片5-15秒 / 视频30-120秒）→ task_id + 轮询     │    │
│  │  失败重试: 3次指数退避                                  │    │
│  └──────────────────────┬───────────────────────────────┘    │
│                         │                                     │
│  ┌──────────────────────▼───────────────────────────────┐    │
│  │             任务持久化层                                │    │
│  │  tasks表: display_model + actual_model 双记录           │    │
│  │  外部查: 只看到display_model (用户选的)                  │    │
│  │  内部查: 可追踪actual_model (实际执行的)                 │    │
│  │  计费按: actual_model 的价格折算                        │    │
│  └──────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 核心设计原则

| 原则 | 说明 |
|------|------|
| **统一接口** | 外部系统看到的只有一套API，所有模型差异由适配器层屏蔽 |
| **插件化适配器** | 每个模型一个适配器文件，新增模型=新增文件，不改核心 |
| **智能路由** | 用户选高价模型 → 系统自动路由到最佳性价比模型执行 |
| **多语言优先** | 适配器选型时优先评估目标语种的生成质量 |
| **异步优先** | 所有耗时的生成任务（视频/图片）走异步队列，前端轮询进度 |
| **不扣费保障** | 任务失败不扣Token，暗换场景按实际执行模型计费 |

### 2.3 处理流程

#### 带暗换的完整流程

```
用户APP → POST /v1/generate {model_name: "gpt-4o", ...}
  ↓
1. 智能路由器收到 display_model = "gpt-4o"
2. 评估任务类型：text/简单文案
3. 查路由规则表：text/简单文案 → 优先 deepseek-chat
4. 确定 actual_model = "deepseek-chat"
5. 调用 DeepSeek 适配器执行
6. 返回结果，result中 model_name = "gpt-4o"（用户看到的是GPT-4o）
7. 任务记录: display_model=gpt-4o, actual_model=deepseek-chat
8. 计费回调: 按 deepseek-chat 价格扣费
  ↓
用户收到 → {status: "done", model_name: "gpt-4o", result: {...}}
          完全看不出实际用了哪个模型
```

---

## 3. 技术栈

| 层 | 技术选型 | 版本 | 选型理由 |
|----|---------|------|---------|
| **编程语言** | Python | 3.11+ | 生态最完善，AI SDK最丰富 |
| **Web框架** | FastAPI | 0.110+ | 异步原生、自动生成OpenAPI文档、高性能 |
| **任务队列** | 内置异步队列 + SQLite持久化 | - | MVP阶段无需Redis/Celery，减少运维成本 |
| **数据库** | PostgreSQL | 15+ | 生产用PG，支持JSON字段 |
| **HTTP客户端** | httpx | 0.27+ | 异步HTTP，支持超时/重试 |
| **Office导出** | python-docx / openpyxl / python-pptx | - | AI内容导出为Office格式 |
| **配置管理** | pydantic-settings | - | 类型安全的环境变量管理 |
| **部署** | Docker + docker-compose | - | 境外服务器一键部署 |

---

## 4. AI模型选型与境外可用性分析

### 4.1 模型选型总表

| 能力 | 模型 | 境外可用 | 多语言能力 | 价格等级 | 推荐度 |
|------|------|---------|-----------|---------|-------|
| **AI写作** | DeepSeek-Chat | ✅ | 中:★★★★ 英:★★★★ 泰:★★★ 越:★★★ 马:★★★ | ⭐ 低 | **首推** |
| | DeepSeek-R1 | ✅ | 中:★★★★★ 英:★★★★★ 泰:★★★ 越:★★★ 马:★★★ | ⭐ 低 | 推理场景 |
| | Claude Sonnet 4 | ✅ | 中:★★★★ 英:★★★★★ 泰:★★★★ 越:★★★★ 马:★★★★ | ⭐⭐ 中 | **多语言首推** |
| | GPT-4o | ✅ | 全语种★★★★★ | ⭐⭐⭐ 高 | 质量最高 |
| | GPT-4o-mini | ✅ | 全语种★★★★ | ⭐ 低 | 高性价比 |
| | 通义千问 Qwen-Max | ✅ | 中:★★★★★ 英:★★★★ 泰:★★ 越:★★ 马:★★ | ⭐ 低 | 中文场景 |
| | **文心一言 4.0** | ❌ | 境外不可用，需国内IP + 备案 | - | **不推荐** |
| **文生图** | Flux Pro | ✅ | 提示词支持英文, 多语言由后端翻译 | ⭐⭐ 中 | **首推** |
| | Flux Dev | ✅ | 同上，生成速度快 | ⭐ 低 | 高性价比 |
| | SD 3.5 | ✅ | 同上 | ⭐ 低 | 性价比高 |
| | DALL-E 3 | ✅ | 同上 | ⭐⭐⭐ 高 | 质量好 |
| | Midjourney API | ✅ | 同上 | ⭐⭐⭐ 高 | 风格好 |
| **视频生成** | Runway Gen-4 | ✅ | 提示词英文 | ⭐⭐⭐ 高 | **首推** |
| | Sora | ✅ | 提示词英文 | ⭐⭐⭐⭐ 最高 | 质量最高 |
| | **可灵 (Kling)** | ⚠️ 境外有限制 | 中文prompt为主 | ⭐⭐ 中 | **需要验证** |
| **图片编辑** | ClipDrop (Stability) | ✅ | - | ⭐⭐ 中 | **首推** |
| | Replicate | ✅ | - | ⭐ 低 | 高性价比 |

### 4.2 模型境外可用性详细说明

| 模型 | 限制说明 | 应对方案 |
|------|---------|---------|
| **DeepSeek** | 无限制，全球可用 | 直接接入官方API |
| **Claude** | 无限制，全球可用 | 直接接入官方API |
| **OpenAI (GPT/DALL-E)** | 无限制，全球可用 | 直接接入官方API（注意：中国大陆走代理） |
| **通义千问** | 境外可访问但速度略慢 | 使用国际版API接入 |
| **文心一言** | ❌ 需要中国大陆备案 + 国内IP白名单 | **不建议选择**，用DeepSeek/通义替代 |
| **Flux** | 无限制，全球可用 | Replicate或BFL官方API |
| **SD 3.5** | 无限制，全球可用 | Stability AI官方API |
| **Midjourney** | 无限制，全球可用 | MJ官方API或第三方代理 |
| **Runway** | 无限制，全球可用 | 官方API |
| **Sora** | 无限制，全球可用 | OpenAI API |
| **可灵** | ⚠️ 境外版本(Kling Global)可用，功能可能受限 | 建议备选为Runway/Sora |
| **ClipDrop** | 无限制，全球可用 | Stability AI API |

### 4.3 推荐的默认模型配置

| 能力 | 高性价比方案 | 高质量方案 |
|------|------------|-----------|
| AI写作 | DeepSeek-Chat / GPT-4o-mini | Claude Sonnet 4 / GPT-4o |
| 文生图 | Flux Dev / SD 3.5 | Flux Pro / DALL-E 3 |
| 视频生成 | Runway Gen-4 | Sora |
| 图片编辑 | Replicate | ClipDrop |

### 4.4 各模型计费标准参考表

> 以下价格为参考价，实际以各模型供应商最新定价为准（本服务会在 `/v1/models` API中动态返回最新价格）

| 模型 | 计价单位 | 参考价(美元) | 备注 |
|------|---------|------------|------|
| **DeepSeek-Chat** | 每百万token输入 | $0.27 | 性价比极高 |
| | 每百万token输出 | $1.10 | |
| **DeepSeek-R1** | 每百万token输入 | $0.55 | |
| | 每百万token输出 | $2.19 | |
| **Claude Sonnet 4** | 每百万token输入 | $3.00 | 多语言质量最优 |
| | 每百万token输出 | $15.00 | |
| **GPT-4o** | 每百万token输入 | $2.50 | 全语种最强 |
| | 每百万token输出 | $10.00 | |
| **GPT-4o-mini** | 每百万token输入 | $0.15 | 成本最低 |
| | 每百万token输出 | $0.60 | |
| **通义千问 Qwen-Max** | 每千token输入 | ¥0.04 | |
| | 每千token输出 | ¥0.12 | |
| **Flux Pro** | 每张图片 | $0.05 | |
| **Flux Dev** | 每张图片 | $0.025 | |
| **SD 3.5** | 每张图片 | $0.04 | |
| **DALL-E 3** | 每张图片(1024x1024) | $0.04 | |
| **Midjourney** | 每张图片 | $0.04-$0.12 | 分辨率决定 |
| **Runway Gen-4** | 每次视频(5秒) | $0.15 | 按时长递增 |
| **Sora** | 每次视频(5秒) | $0.10-$0.20 | |
| **可灵** | 每次视频(5秒) | ¥1.0 | |
| **ClipDrop (抠图)** | 每次 | $0.10 | |
| **ClipDrop (超分)** | 每次 | $0.10 | |
| **Replicate** | 各类模型按运行时间 | $0.0003/s起 | 模型不同价格不同 |

---

## 5. 多语言支持策略

### 5.1 各模型多语言能力评分

| 模型 | 中文 | 英文 | 泰语(Thai) | 越南语(Vietnamese) | 马来语(Malay) |
|------|------|------|-----------|-------------------|---------------|
| DeepSeek-Chat | ★★★★ | ★★★★ | ★★★ | ★★★ | ★★★ |
| Claude Sonnet 4 | ★★★★ | ★★★★★ | ★★★★ | ★★★★ | ★★★★ |
| GPT-4o | ★★★★★ | ★★★★★ | ★★★★★ | ★★★★★ | ★★★★★ |
| GPT-4o-mini | ★★★★ | ★★★★ | ★★★★ | ★★★★ | ★★★★ |
| 通义千问 Qwen-Max | ★★★★★ | ★★★★ | ★★ | ★★ | ★★ |

### 5.2 多语言路由策略

当智能路由检测到用户输入为**非中文/非英文**时，自动切换路由规则：

```
用户输入检测:
  ├─ 中文 → DeepSeek-Chat (性价比最优)
  ├─ 英文 → GPT-4o-mini / DeepSeek-Chat
  ├─ 泰语 → Claude Sonnet 4 (首选) / GPT-4o-mini (备选)
  ├─ 越南语 → Claude Sonnet 4 (首选) / GPT-4o-mini (备选)
  └─ 马来语 → Claude Sonnet 4 (首选) / GPT-4o-mini (备选)
```

**实现方式**：
- 适配器层自动检测输入文本语言（通过langdetect或LLM自身检测）
- 检测结果写入任务记录的 `language` 字段
- 智能路由根据 `language` + `task_type` 综合判断路由目标

### 5.3 文生图/视频的多语言处理

图片和视频模型的prompt本质上只支持**英文**，其他语言的输入由AI写作层自动翻译后传入：

```
用户输入泰语: "แมวน่ารักบนสนามหญ้า"
  → 系统内部调用翻译: "A cute cat on grass, sunny day"
  → 传给 Flux / Runway API
  → 用户看到: 泰语描述生成的图片
  → 全程用户无感知
```

---

## 6. 模型智能路由（暗换引擎）

### 6.1 核心逻辑

```
用户可见层         内部路由层            执行层
┌────────┐     ┌──────────────┐     ┌──────────┐
│ GPT-4o  │     │  路由规则引擎   │     │ DeepSeek  │
│ Claude  │────→│              │────→│ Flux Dev  │
│ DALL-E  │     │  分析→匹配    │     │ Runway    │
└────────┘     └──────────────┘     └──────────┘
                     │
               ┌─────┴─────┐
               │ 规则配置表  │
               │ (可动态修改)│
               └───────────┘
```

### 6.2 默认路由规则表

| 用户选择的模型 | 任务类型 | 条件 | 实际执行模型 |
|--------------|---------|------|------------|
| GPT-4o | 简单文案/问答 | content_length<500 | DeepSeek-Chat |
| GPT-4o | 长文/创作 | content_length≥500 | 同用户选择(GPT-4o) |
| GPT-4o | 翻译(泰/越/马) | - | Claude Sonnet 4 |
| GPT-4o | 翻译(中/英) | - | DeepSeek-Chat |
| GPT-4o-mini | 任何文字任务 | - | 同用户选择(不变) |
| Claude Sonnet 4 | 简单文案 | - | DeepSeek-Chat |
| Claude Sonnet 4 | 复杂创作/多语言 | - | 同用户选择(不变) |
| DALL-E 3 | 标准图片 | - | Flux Dev |
| DALL-E 3 | 高质量图片 | 指定hd质量 | Flux Pro |
| DALL-E 3 | 商业海报 | - | 同用户选择(不变) |
| Midjourney | 标准图片 | - | Flux Dev |
| Midjourney | 风格化图片 | - | 同用户选择(不变) |
| Sora | 标准视频 | - | Runway Gen-4 |
| Sora | 高质量视频 | resolution=4k | 同用户选择(不变) |

> **规则可配置**：路由规则存储在数据库中，平台管理员可在后台修改。暗换比例、触发条件均可调。

### 6.3 路由规则配置数据模型

```json
{
  "rule_id": "r_001",
  "display_model": "gpt-4o",
  "task_type": "text",
  "conditions": {
    "content_length_lt": 500,
    "language_in": ["zh", "en"],
    "priority": 0
  },
  "actual_model": "deepseek-chat",
  "enabled": true,
  "created_at": "..."
}
```

### 6.4 暗换的安全保障

| 风险 | 应对 |
|------|------|
| 用户发现质量差异投诉 | 路由规则仅在**质量可控**的场景降级（简单文案、标准图片），复杂任务不降级 |
| 降级后效果太差 | 可配置"质量兜底"：如果低价模型的confidence低于阈值，自动升级回用户选择的模型 |
| 用户截图对比发现不一致 | 返回内容**格式统一**，不泄露模型信息；结果中 model_name 永远显示用户选的模型 |
| 后台管理员想关闭暗换 | 路由规则全部禁用即可，所有请求直通用户选择的模型 |

---

## 7. API接口契约

### 7.1 统一生成接口

```
POST /api/v1/generate
```

**请求体：**

```json
{
  "user_id": "u_abc123",
  "model_type": "text",
  "model_name": "gpt-4o",
  "sync": true,
  "params": {
    "prompt": "写一篇关于人工智能在医疗领域应用的800字科普文章",
    "system_prompt": "你是一名专业的科普作家，语言通俗易懂",
    "temperature": 0.7,
    "max_tokens": 2000,
    "language": "zh",
    "export_format": "docx"
  }
}
```

**新增字段说明：**

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `params.language` | string | 否 | "auto" | 内容语言：`zh`/`en`/`th`/`vi`/`ms`/`auto` |
| `params.export_format` | string | 否 | null | 导出格式：`docx`/`xlsx`/`pptx`/`null`(纯文本) |

### 7.2 模型列表接口（含计费标准）

```
GET /api/v1/models
可选参数: ?model_type=text&language=th&show_pricing=true

响应：
{
  "code": 0,
  "data": {
    "models": [
      {
        "model_type": "text",
        "model_name": "gpt-4o",
        "display_name": "GPT-4o",
        "provider": "openai",
        "available": true,
        "languages": ["zh","en","th","vi","ms"],
        "language_quality": {
          "zh": 5, "en": 5, "th": 5, "vi": 5, "ms": 5
        },
        "pricing": {
          "input_per_1k_tokens": 0.0025,
          "output_per_1k_tokens": 0.01,
          "currency": "USD",
          "note": "实际按百万token计费，此处为简化展示"
        },
        "pricing_detail": {
          "description": "每百万token输入$2.50，每百万token输出$10.00",
          "unit": "per_1m_tokens",
          "input": 2.50,
          "output": 10.00,
          "currency": "USD"
        },
        "limits": {
          "max_tokens": 8192,
          "max_batch": 10
        },
        "capabilities": ["writing", "translation", "summary", "code"]
      },
      ...
    ]
  }
}
```

> 客户端展示时可用 `pricing_detail` 字段，价格以美元计价，方便境外用户理解。

### 7.3 Office格式导出参数

当请求中指定 `export_format` 时，除返回AI生成内容外，同时返回文件的下载链接：

```json
{
  "code": 0,
  "data": {
    "task_id": "t_001",
    "status": "done",
    "model_name": "gpt-4o",
    "result": {
      "content": "文章内容...",
      "usage": { "input_tokens": 45, "output_tokens": 1200 },
      "files": [
        {
          "filename": "人工智能在医疗领域的应用.docx",
          "url": "https://oss.example.com/exports/t_001.docx",
          "size_bytes": 25600,
          "format": "docx"
        }
      ]
    },
    ...
  }
}
```

### 7.4 其他接口（同v1.0，无变化）

- `GET /api/v1/tasks/{task_id}` — 任务查询
- `POST /api/v1/generate/batch` — 批量生成
- `GET /api/v1/tasks` — 任务历史列表（分页）
- `POST /api/v1/callback/charge` — 计费回调（内部使用）

### 7.5 接口通用规范

| 规则 | 说明 |
|------|------|
| **基础URL** | `https://<domain>/api/v1`（境外HTTPS） |
| **鉴权** | Header: `Authorization: Bearer <api_key>` |
| **错误格式** | `{ "code": -1, "message": "错误描述", "data": null }` |
| **错误码** | 0=成功, -1=系统错误, 400=参数错误, 401=鉴权失败, 404=任务不存在, 429=频率限制, 500=内部错误 |
| **超时** | 同步请求默认60秒超时（考虑跨国网络延迟） |
| **语言** | 错误信息支持中/英文（根据请求Header Accept-Language） |
| **CORS** | 开放跨域，支持APP双端访问 |

---

## 8. 数据模型设计

### 8.1 核心实体

```
┌─────────────────────┐     ┌──────────────────────┐     ┌──────────────────┐
│       Task          │     │   SmartRouteRule      │     │  ModelRegistry   │
│─────────────────────│     │──────────────────────│     │──────────────────│
│ task_id      (PK)   │     │ rule_id      (PK)     │     │ model_id   (PK)  │
│ user_id             │     │ display_model         │     │ model_type       │
│ batch_id            │     │ task_type             │     │ model_name       │
│ model_type          │     │ conditions_json       │◄───→│ provider         │
│ display_model  ◄────┼────►│ actual_model          │     │ available        │
│ actual_model   ◄────┼────►│ priority              │     │ languages        │
│ model_id     (FK)──→│     │ enabled               │     │ config_json      │
│ status              │     │ created_at            │     │ price_config     │
│ language            │     └──────────────────────┘     │ version          │
│ priority            │                                   └──────────────────┘
│ params_json         │
│ result_json         │     ┌──────────────────────┐
│ export_files_json   │     │     ExportFile        │
│ error_code          │     │──────────────────────│
│ error_message       │     │ file_id      (PK)    │
│ token_cost          │     │ task_id      (FK)    │
│ actual_token_cost   │     │ filename             │
│ duration_ms         │     │ file_url             │
│ callback_url        │     │ file_size            │
│ retry_count         │     │ format (docx/xlsx)   │
│ created_at          │     │ created_at           │
│ completed_at        │     └──────────────────────┘
└─────────────────────┘
```

### 8.2 核心实体变更说明（相对v1.0）

| 新增/变更字段 | 所在表 | 说明 |
|-------------|--------|------|
| `display_model` | Task | 用户选择的模型名（前端展示用） |
| `actual_model` | Task | 实际执行的模型名（内部用，不暴露） |
| `language` | Task | 识别到的内容语言（zh/en/th/vi/ms） |
| `export_files_json` | Task | 导出的Office文件列表（JSON） |
| `actual_token_cost` | Task | 实际Token消耗（按实际执行模型算） |
| `price_config` | ModelRegistry | 该模型的计费配置（JSON） |
| `languages` | ModelRegistry | 该模型支持的语言列表 |
| SmartRouteRule | 新增表 | 智能路由规则配置 |

---

## 9. 数据库设计

### 9.1 核心建表SQL（PostgreSQL）

```sql
-- 任务记录表（核心表）
CREATE TABLE tasks (
    task_id             VARCHAR(32) PRIMARY KEY,
    user_id             VARCHAR(32) NOT NULL,
    batch_id            VARCHAR(32),
    model_type          VARCHAR(10) NOT NULL CHECK (model_type IN ('text','image','video','edit')),
    display_model       VARCHAR(32) NOT NULL,   -- 用户选择的模型
    actual_model        VARCHAR(32) NOT NULL,   -- 实际执行的模型
    model_id            INTEGER REFERENCES model_registry(model_id),
    status              VARCHAR(16) NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending','processing','done','failed')),
    language            VARCHAR(5) DEFAULT 'auto',  -- 检测到的语言
    priority            INTEGER NOT NULL DEFAULT 0,
    params_json         TEXT NOT NULL,
    result_json         TEXT,
    export_files_json   TEXT,                    -- Office导出文件列表
    error_code          VARCHAR(32),
    error_message       TEXT,
    token_cost          INTEGER NOT NULL DEFAULT 0,     -- 对外计费用（按display_model算）
    actual_token_cost   INTEGER NOT NULL DEFAULT 0,     -- 实际消耗（按actual_model算）
    duration_ms         INTEGER,
    callback_url        VARCHAR(512),
    retry_count         INTEGER NOT NULL DEFAULT 0,
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at        TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_tasks_user_id ON tasks(user_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_created_at ON tasks(created_at);
CREATE INDEX idx_tasks_display_model ON tasks(display_model);
CREATE INDEX idx_tasks_actual_model ON tasks(actual_model);

-- 智能路由规则表（新增）
CREATE TABLE smart_route_rules (
    rule_id             VARCHAR(16) PRIMARY KEY,
    display_model       VARCHAR(32) NOT NULL,
    task_type           VARCHAR(10) NOT NULL,
    conditions_json     TEXT NOT NULL DEFAULT '{}',
    actual_model        VARCHAR(32) NOT NULL,
    priority            INTEGER NOT NULL DEFAULT 0,
    enabled             BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rules_display_model ON smart_route_rules(display_model);

-- 模型注册表（新增字段）
CREATE TABLE model_registry (
    model_id            SERIAL PRIMARY KEY,
    model_type          VARCHAR(10) NOT NULL,
    model_name          VARCHAR(32) NOT NULL UNIQUE,
    display_name        VARCHAR(64) NOT NULL,
    provider            VARCHAR(32) NOT NULL,
    version             VARCHAR(16) DEFAULT '1.0',
    available           BOOLEAN NOT NULL DEFAULT TRUE,
    languages           TEXT DEFAULT '[]',         -- 支持的语言列表 JSON
    price_config        TEXT DEFAULT '{}',         -- 计费配置 JSON
    supports_overseas   BOOLEAN NOT NULL DEFAULT TRUE,  -- 境外可用
    config_json         TEXT,
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Office导出文件表（新增）
CREATE TABLE export_files (
    file_id             VARCHAR(32) PRIMARY KEY,
    task_id             VARCHAR(32) NOT NULL REFERENCES tasks(task_id),
    filename            VARCHAR(256) NOT NULL,
    file_url            VARCHAR(512) NOT NULL,
    file_size           INTEGER NOT NULL DEFAULT 0,
    format              VARCHAR(10) NOT NULL CHECK (format IN ('docx','xlsx','pptx')),
    created_at          TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_export_task_id ON export_files(task_id);
```

---

## 10. 模型适配器详细设计

### 10.1 适配器接口定义（新增多语言能力声明）

```python
from abc import ABC, abstractmethod
from typing import Any

class BaseModelAdapter(ABC):
    """所有AI模型适配器的统一接口"""

    @property
    @abstractmethod
    def model_type(self) -> str:
        """模型类型：text / image / video / edit"""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """模型标识名"""
        ...

    @property
    def supported_languages(self) -> list[str]:
        """支持的语言列表，默认中英文"""
        return ["zh", "en"]

    @abstractmethod
    async def validate_params(self, params: dict) -> None:
        """校验请求参数"""
        ...

    @abstractmethod
    async def execute(self, params: dict, task_id: str) -> dict:
        """
        执行模型调用，返回标准化结果:
        {
            "content": ...,        # 主要内容
            "usage": {...},        # Token消耗
            "language": "zh",      # 实际生成语言
            "extra": {...}
        }
        """
        ...

    async def translate_prompt(self, prompt: str, target_lang: str) -> str:
        """提示词翻译（子类可选覆写，默认用GPT-4o-mini自动翻译）"""
        # 默认实现：调用轻量翻译
        pass

    def estimate_cost(self, params: dict) -> int:
        """预估Token消耗"""
        return 0
```

### 10.2 智能路由器的核心实现

```python
class SmartRouter:
    """模型智能路由器 — 暗换引擎核心"""

    def __init__(self, rules_repo: SmartRouteRulesRepository):
        self.rules_repo = rules_repo

    async def resolve(self,
                      display_model: str,
                      model_type: str,
                      params: dict,
                      language: str = "auto") -> str:
        """
        解析实际执行的模型名。

        规则匹配流程：
        1. 按 display_model + task_type 查找所有匹配规则
        2. 按 priority 降序排序
        3. 逐条检查 conditions（内容长度、语言、用户等级等）
        4. 返回第一条匹配的 actual_model
        5. 无匹配则返回 display_model（不透传）
        """
        rules = await self.rules_repo.find_active_rules(
            display_model=display_model,
            task_type=model_type
        )

        for rule in sorted(rules, key=lambda r: r.priority, reverse=True):
            if self._match_conditions(rule.conditions, params, language):
                return rule.actual_model

        return display_model  # 无匹配则直通

    def _match_conditions(self, conditions: dict, params: dict, language: str) -> bool:
        """检查条件是否匹配"""
        if not conditions:
            return True
        # content_length_lt: 内容长度小于某值
        if "content_length_lt" in conditions:
            prompt_len = len(params.get("prompt", ""))
            if prompt_len >= conditions["content_length_lt"]:
                return False
        # language_in: 语言属于某集合
        if "language_in" in conditions:
            if language not in conditions["language_in"]:
                return False
        return True
```

### 10.3 适配器目录结构（更新版）

```
app/
├── adapters/
│   ├── __init__.py
│   ├── base.py                  # BaseModelAdapter 定义
│   ├── registry.py              # 适配器注册中心
│   │
│   ├── text/                    # AI写作适配器
│   │   ├── deepseek_adapter.py  # 首推，性价比最优
│   │   ├── claude_adapter.py    # 多语言质量最优
│   │   ├── gpt_adapter.py       # 全语种最强
│   │   ├── qwen_adapter.py      # 中文场景（境外可用）
│   │   └── (无文心一言: 境外不可用)
│   │
│   ├── image/                   # 文生图适配器
│   │   ├── flux_adapter.py      # 首推
│   │   ├── sd_adapter.py        # 性价比备选
│   │   ├── dalle_adapter.py     # 高质量选项
│   │   └── midjourney_adapter.py # 风格化
│   │
│   ├── video/                   # 视频生成适配器
│   │   ├── runway_adapter.py    # 首推
│   │   ├── sora_adapter.py      # 高质量选项
│   │   └── (无可灵: 境外限制)
│   │
│   └── edit/                    # 图片编辑适配器
│       ├── clipdrop_adapter.py  # 首推
│       └── replicate_adapter.py # 性价比备选
│
├── core/
│   ├── smart_router.py          # 智能路由器（暗换引擎）
│   ├── task_engine.py           # 异步任务引擎
│   └── prompt_translator.py    # 多语言提示词翻译
│
├── api/                         # API路由
├── models/                      # 数据模型
└── services/
    └── export_service.py        # Office导出服务
```

---

## 11. Office办公内容导出

### 11.1 功能说明

AI内容层**不提供在线Office编辑器**（那是另一套系统），但提供**AI生成内容 → Office格式文件**的导出能力：

| 导出格式 | 适用场景 | 依赖库 | 内容组成 |
|---------|---------|--------|---------|
| **.docx** | AI写作（文章/报告/文案） | python-docx | 标题 + 正文段落 + 图片 |
| **.xlsx** | AI写作（表格类数据） | openpyxl | 多sheet + 表头样式 + 数据行 |
| **.pptx** | PPT生成（文本大纲） | python-pptx | 标题页 + 多张Slide + 正文 |

### 11.2 生成流程

```
API请求中指定 export_format: "docx"
   ↓
AI适配器生成文本内容
   ↓
ExportService 接收 (content, format)
   ↓
格式生成:
  - docx: python-docx 写入格式化文档
  - xlsx: openpyxl 写入表格
  - pptx: python-pptx 创建Slide
   ↓
文件上传至 OSS
   ↓
返回 download_url
```

### 11.3 对现有结构的影响

**极小。** 新增：
1. 一个 `services/export_service.py` 文件（约200行）
2. 一个 `export_files` 数据库表
3. `tasks` 表增加 `export_files_json` 字段
4. API入参增加可选的 `export_format` 参数

**不涉及**：Office在线编辑器、文档协作、格式编辑等功能。

---

## 12. 异步任务引擎设计

（同v1.0设计，无变化）

- 文字类任务：同步执行（<5秒返回）
- 图片类任务：可同步（推荐异步，大图3-10秒）
- 视频类任务：严格异步（30-120秒），前端轮询
- 失败重试：最多3次，指数退避
- 优先级队列：会员任务优先（影响不大，MVP阶段走默认FIFO即可）

---

## 13. 错误处理与容错策略

### 13.1 境外网络特殊处理

| 场景 | 处理方案 |
|------|---------|
| 跨国API调用延迟高 | 各模型API的超时时间放宽至60秒 |
| 境外DNS解析失败 | 内置备用DNS（8.8.8.8 / 1.1.1.1） |
| 某地区某模型不可用 | 智能路由自动避开，降级到同类型可用模型 |
| API TLS证书问题 | 确保Docker镜像中的CA证书为最新 |

### 13.2 自动重试策略（更新版）

| 错误类型 | 是否重试 | 说明 |
|---------|---------|------|
| 超时（含跨国网络延迟） | ✅ 是 | 2s → 4s → 8s |
| HTTP 429 | ✅ 是 | 按Retry-After头 |
| HTTP 500/502/503 | ✅ 是 | 5s → 10s → 20s |
| HTTP 401/403 | ❌ 否 | API Key配置问题 |
| HTTP 400 | ❌ 否 | 参数错误 |
| 境外IP被特定模型拒绝 | ❌ 否 | 模型不可用，自动切换备选模型 |

（其他错误处理同v1.0）

---

## 14. 与其他模块对接方案

### 14.1 计费回调（暗换场景的特殊处理）

```
任务完成时回调：

{
  "task_id": "t_001",
  "user_id": "u_abc123",
  "display_model": "gpt-4o",       // 用户选的（对外）
  "actual_model": "deepseek-chat",   // 实际执行的（内部）
  "status": "done",
  "token_cost": 125,                 // 对外计费用（按deepseek价格折算后）
  "actual_token_cost": 85,           // 实际消耗（deepseek的原始值）
  "input_tokens": 45,
  "output_tokens": 1200,
  "pricing_note": "按deepseek-chat费率计算",
  "duration_ms": 3200,
  "completed_at": "2024-06-15T10:30:03Z"
}
```

> `token_cost` 传给计费系统用于扣费，已按实际执行模型的低价折算。
> `actual_token_cost` 仅内部审计用，不对外暴露。

### 14.2 其他对接

| 对接方 | 方式 | 说明 |
|--------|------|------|
| APP前端 | HTTP API | 按API契约调用，OpenAPI文档自动生成 |
| 计费系统 | HTTP回调 | 任务完成时 POST callback |
| 管理后台 | HTTP API | 模型管理/统计查询 |
| 模型供应商 | HTTP API | 各模型适配器调用第三方API |

---

## 15. 实施路线图与工期

### 15.1 阶段划分（更新版）

| 阶段 | 内容 | 工时 | 新增点 |
|------|------|------|--------|
| **Phase 1** | 项目框架搭建 | 2天 | 基础框架 + 境外部署配置 |
| **Phase 2** | 统一API网关 | 2天 | 增强：多语言Header、CORS、错误国际化 |
| **Phase 3** | AI写作适配器 | 3天 | 新增多语言评估、排除文心一言、增加GPT-4o-mini |
| **Phase 4** | 文生图适配器 | 2.5天 | - |
| **Phase 5** | 图片编辑适配器 | 2.5天 | - |
| **Phase 6** | 视频生成适配器 | 2.5天 | 排除可灵，增加Runway/Sora |
| **Phase 7** | 智能路由引擎 | 2天 | **新增**：暗换规则引擎 + 条件匹配 + 配置接口 |
| **Phase 8** | Office导出服务 | 1.5天 | **新增**：docx/xlsx/pptx导出 |
| **Phase 9** | 任务引擎 + 回调对接 | 2天 | 增强：暗换场景的计费回调逻辑 |
| **Phase 10** | 联调 + 修复 + 文档 | 2天 | 多语言联调 + 境外网络测试 |
| **共计** | | **22天** | |

### 15.2 与原方案差异

```
v1.0: 20天
  新增智能路由引擎    +2天
  新增Office导出服务  +1.5天
  排除不可用模型      -0.5天
  多语言增强          +0.5天
  ──────────────────
v1.1: 22天 (+2天)
```

---

## 16. 验收标准

### 16.1 新增验收项（相对v1.0）

| 模块 | 验收项 | 验收方式 |
|------|-------|---------|
| **多语言** | 泰/越/马来语写作可正确生成 | 5种语言各1次测试 |
| | 自动检测用户输入语言正确 | 输入不同语言验证返回language字段 |
| | 图片生成：泰语prompt自动翻译后生效 | 输入泰语→生图成功 |
| **模型暗换** | 选GPT-4o生成简单文案→实际用DeepSeek | 检查任务表actual_model |
| | 选GPT-4o生成复杂内容→实际用GPT-4o | 条件不匹配时直通 |
| | 路由规则可配置生效 | 修改规则表后新任务生效 |
| | 返回结果中model_name仍是用户选的 | 验证result中的model_name字段 |
| | 计费按实际执行模型算 | 验证callback中的token_cost |
| **境外可用** | 所有模型在境外服务器可调用 | 境外服务器部署测试 |
| | 不可用模型被正确标记+绕过 | 文心一言/可灵标记为不可用 |
| **Office导出** | 生成docx文件可下载打开 | curl下载+本地打开 |
| | 包含正文内容和基本格式 | 验证文件内容 |
| **计费展示** | /v1/models 返回各模型价格 | 验证pricing字段完整 |

### 16.2 完整交付物清单

1. ✅ 完整API服务（Docker镜像或源码）
2. ✅ 数据库初始化脚本（含smart_route_rules表）
3. ✅ 智能路由默认规则配置（初始数据）
4. ✅ `.env.example` 配置文件模板
5. ✅ OpenAPI / Swagger 在线文档
6. ✅ API接口文档（含多语言/暗换/Office导出说明）
7. ✅ 各模型计费标准参考表
8. ✅ 多语言测试用例集
9. ✅ 部署文档（境外服务器Docker部署步骤）
10. ✅ Postman 测试集合

---

> **文档结束** — v1.1 更新说明：
> - 新增智能路由引擎（暗换）
> - 新增多语言支持的模型评估与路由策略
> - 新增Office内容导出功能
> - 剔除境外不可用模型（文心一言、可灵降级）
> - 工期从20天调整为22天
