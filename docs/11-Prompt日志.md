# 11 · Prompt 日志（创作过程档案）

> 说明：本文按大赛要求的四栏（使用工具 — 我的 Prompt — AI 返回结果 — 我做的人工改动）整理，
> 覆盖 D0–D4 的主要开发阶段。Prompt 为当时意图的摘要复述，不是逐字截屏；AI 返回结果为实际落地的产物。

## 阶段一：项目定位与脚手架（D0）

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理（DSH）、Next.js 16 文档 |
| 我的 Prompt | “我们是 5 人 6 天比赛队伍，要做一个校园互助平台：委托、答疑、失物。先搭 Next.js 骨架，11 个页面，再用三层接口把页面和数据解耦，保证不会写代码的同学也能对接。” |
| AI 返回结果 | Next.js 16 App Router 骨架、11 个页面、types/data/api 三层、Tailwind 样式、mock 数据 |
| 我做的人工改动 | 删掉 cacheComponents 与 partialPrefetching 实验配置（AI 生成的代码在团队里更容易看懂）；把 ignoreBuildErrors 打开并在 CI 单独跑 typecheck；统一中文文案 |

## 阶段二：三层接口与预留（D1）

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理、GitHub API |
| 我的 Prompt | “页面以后会换 Supabase，接口签名不能动。把任务、答疑、失物、信息库都收进 data 层，HTTP 层只做校验和转发；还没实现的接口先建 501 占位，写清负责人和启用日期。” |
| AI 返回结果 | src/lib/data 下六个模块、9 个路由文件、ok/fail/notImplemented 响应工具、5 个 501 预留路由 |
| 我做的人工改动 | 把 501 提示改成“接口已预留，由 C 在 D2 实现”，让它直接告诉队友该做什么；在契约文档里补状态列（已实现/预留） |

## 阶段三：委托闭环与自动归档

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理 |
| 我的 Prompt | “委托要有状态机：待接单→进行中→已完成→已归档，取消单独一条。已完成和过期超过阈值自动归档，管理页能手动触发。归档只改状态不删数据。” |
| AI 返回结果 | task-scheduler.ts（解析多种时间格式）、归档逻辑、管理页三个按钮、定时工作流 |
| 我做的人工改动 | 把“7 天阈值”改成可配置；发现 dev 下页面与 API 是两份模块实例导致“发布后列表看不到”，把 store 挂到 globalThis 并写进开发日志 |

## 阶段四：真实地图与坐标统一（D2–D3）

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理、Leaflet、高德瓦片 |
| 我的 Prompt | “把演示色块换成 Leaflet 真地图，底图用高德，坐标统一 GCJ-02，点位按分类着色，点击进详情；发布页要能点选位置并回填坐标。” |
| AI 返回结果 | map-canvas.tsx、map-picker.tsx、地名坐标表、瓦片源配置（含 OSM 兜底）、迁移 0003 补 lat/lng |
| 我做的人工改动 | 要求坐标必须成对校验、400 BAD_COORD；亲自核对 Supabase insert 是否带 lat/lng；保留 attribution |

## 阶段五：爬虫与学校信息库（D2）

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理、Python requests/BeautifulSoup |
| 我的 Prompt | “抓矿大新闻网和计算机学院官网的公开页面，列表分页 + 详情 + 教师简介，按 URL 去重，输出团队契约的 CSV；限速 0.8 秒，失败重试，保留 source_url。” |
| AI 返回结果 | 885 行爬虫、310 条新闻、127 位教师、统计 JSON、Excel 输出 |
| 我做的人工改动 | 审计发现 CSV 里有 2 位教师手机号，与合规说明冲突：在清洗函数加脱敏正则并重刷数据；把 README 被整体替换的问题改回去，个人说明移到 docs/team/ |

## 阶段六：登录与 Supabase（D3）

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理、Supabase 文档 |
| 我的 Prompt | “接 Supabase 登录：邮箱密码注册/登录、/auth/callback、/auth/signout，/admin 未登录要跳转。数据层双后端：配了环境变量走数据库，没配继续内存演示，签名不能变。” |
| AI 返回结果 | lib/supabase 三层客户端、登录页、callback/signout 路由、proxy 保护、tasks 双后端、迁移 0002 |
| 我做的人工改动 | Next 16 把 middleware 改名 proxy，按官方文档改文件并验证；服务端额外加 service_role 客户端，只给归档用；本地无凭据，明确标注“DB 分支未经真实环境验证” |

## 阶段七：合并冲突与发布（D4）

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理、Git、GitHub API |
| 我的 Prompt | “D 的两个 PR 要合进 develop，先合地图选点再合打磨；如果冲突，按‘保留新功能文案 + 保留字号统一’解决，本地跑通 build 再推。” |
| AI 返回结果 | 冲突定位到两个文件四处；给出合并方案；本地 typecheck/lint/build 通过；发布 v0.2.0 |
| 我做的人工改动 | 合并顺序调整（先 #7 后 #8）；worktree 里用 junction 链接 node_modules 导致 Turbopack 报 workspace 错误，改为正常安装依赖；发布后把 develop 快进到 main |

## 阶段八：文档与提交材料

| 项 | 内容 |
| --- | --- |
| 使用工具 | DeepSeek 编码代理、python-docx、pandoc 思路 |
| 我的 Prompt | “把策划案和任务清单合成一份正式总纲，再整理版本迭代记录、合并记录和协作日志，输出能直接发群和提交的版本。” |
| AI 返回结果 | 项目总纲 304 行、版本与合并记录、协作日志、D3/D4 开发日志、部署清单 |
| 我做的人工改动 | 要求所有文档标注“整理版、非逐字记录”；把“已完成/未完成”写成对照表而不是只写成绩；补上踩坑与返工记录 |

## 人工介入汇总（可追溯的改动）

| 类型 | 具体动作 |
| --- | --- |
| 架构修正 | 内存 store 挂 globalThis；删除实验性缓存配置 |
| 安全与合规 | 爬虫手机号脱敏；service_role 仅服务端；坐标成对校验 |
| 协作修复 | 恢复被替换的 README；Actions 改为推独立分支；解 #7/#8 冲突 |
| 流程约束 | 建立 develop 保护、PR 必须 CI、发布打 tag、develop 快进 |
| 文档纠偏 | 删除与事实不符的表述，补“未验证”标注 |
