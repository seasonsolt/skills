---
schema_version: 2
title: 标题（≤20 字，含标点）
slug: english-kebab-slug
date: YYYY-MM-DD
status: draft                # idea | draft | lint-passed | prototyped | scheduled | published | archived
format: 图片笔记              # 图片笔记 | 演示视频与互动Demo | 长文
engine: 双                   # 搜索 | 推荐 | 双
track: 博主号                 # 博主号 | 产品服务号
voice_profile: 实操利他体      # 实操利他体 | 同行洞察体 | 严肃叙事体
series: 手搓skill             # string | null
series_index: 1              # int | null
deliverable:
  type: skill                # prompt | skill | template | checklist | demo-tool | teardown | comparison | essay
  ready: true                # true | false (false = 待制作，禁止在正文/置顶承诺立即领取)
  summary: 读者读完可直接带走的具体成品或方法
dual_impulse: 想做            # 想要 | 想做 | 双重
funnel_layers:               # 至少选 2 项；全部元素须来自合法集合
  - L1_审美
  - L4_可玩或即用交付物
  - L6_同款或复现路径
  - L7_合规涨粉或追更钩子
campaign: null               # e.g. "#TECHIRL #Demo @科技薯" | null
theme: editorial             # 图片笔记必填: editorial|vintage|receipt|matrix|bulletin|paper|mechanical-manuscript; 长文/视频可 null
cards: 7                     # int: 图片笔记 >= 1; 长文/视频 == 0
compliance_check: pass       # pass | blocked
source:                      # string 或 string 列表（须含真实 URL 或 "个人实操"）
  - 个人实操
tags: [AI工具, Skill, 提示词, 效率工具]   # 3–10 项，不带前导 #
published_at: null           # YYYY-MM-DD 或 ISO8601 | null
cover_click_rate: null       # float (百分比数值，如 16.5) | null
metrics:
  as_of: null
  观看: null
  赞: null
  收藏: null
  评论: null
  分享: null
  净涨粉: null
---

# 选题与利他体检

## 非共识与双源依据
- （≥1 条带具体出处/数字的非共识论点；关键数字双源含一手）

## 正文兑现审计
- 标题承诺：…
- 正文兑现证据：…
- 边界与免责条件：…（防标题党与伪因果）

# 三槽位钩子封装

## 标题与开头
- 标题模式：惊艳度÷获得门槛 | 专业颗粒度
- 标题：…
- 开头前两行：…

## 正文结尾钩子
- 软/硬钩子：…
- 接话空间（过“非本领域一句话能接”护栏）：…

## 评论区置顶文案
（发布后立刻置顶的合规纯文本：透明给到提示词 / RED Skill 组件 / 小红书小工具 / 复现步骤 / 互动追问；严禁任何强制关注、互动诱导、拼音变体规避或站外导流，详见 hook-packaging.md）

# 正文
（图片笔记与视频Demo：纯文本正文 + 末尾 #标签 行，总字数 ≤ 1000；
 长文：1500–3000 字 Markdown 正文，含 ## 二级标题、> 引用、列表、以及 `【配图N：file — 图注】` 或标准 Markdown 图片标记指向 `assets/`）

# 发布说明
（仅 format == 长文 必填：80–200 字纯文本摘要，0 emoji）

# 视觉与制作
（图片笔记：含 ## infographic_check 与 ## 卡片脚本 或 cards/cards.json 说明；
 演示视频与互动Demo：含 Motion Thesis、3 拍/Beat Graph、Anti-PPT 检查、隐私脱敏与响度目标；
 长文：含 article/assets/* 来源清单与截图日期）

# 复盘
- 表现：
- 有效的：
- 下次改：
