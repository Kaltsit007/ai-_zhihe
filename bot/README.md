# 群机器人（失物招领日报）

每天 20:00 把当天新增和未解决的失物招领汇总发到群里。**已实现并实测**：离线生成、真实 webhook 发送、发送记录。

## 快速使用

~~~powershell
# 1) 只看会发什么（不发送）
python bot/digest_bot.py --dry-run

# 2) 发到企业微信 / 钉钉群机器人
python bot/digest_bot.py --webhook "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"

# 3) 发到飞书群机器人
python bot/digest_bot.py --webhook "https://open.feishu.cn/open-apis/bot/v2/hook/xxx" --platform feishu

# 4) 站点已部署时，直接让站点发（数据在 Supabase 更准确）
python bot/digest_bot.py --api https://ai-zhihe.vercel.app --cron-secret 你的CRON_SECRET
~~~

## 平台格式

| 平台 | 参数 | 消息体 |
| --- | --- | --- |
| 企业微信 | wecom（默认） | msgtype / text / content |
| 钉钉 | dingtalk | msgtype / text / content |
| 飞书 | feishu | msg_type / content.text |
| 自定义 | generic | text |

## 数据来源优先级

1. --api：调用已部署站点的 /api/internal/digest
2. 环境变量 SUPABASE_URL + SUPABASE_ANON_KEY：直接读 public.lost_found
3. 本地 data/seed/lost-found.csv（离线演示）

## 发送记录

每次执行追加一行 JSON 到 bot/digests.jsonl：时间、模式、平台、数据来源、条数、结果。
失败不会静默，退出码为 2，GitHub Actions 会标红。

## 定时

- 仓库内 .github/workflows/bot-digest.yml：每天 UTC 12:00（北京 20:00）触发
- 需要配置仓库 Secrets：BOT_WEBHOOK_URL，可选 BOT_PLATFORM 和两个 SUPABASE 变量
- 没配 webhook 时工作流自动降级为 dry-run，只打印不报错

## 汇总格式

~~~text
【校园互助 · 失物招领日报】11-29
待寻回 2 条 / 待认领 1 条 / 今日新增 0 条

【待寻回】
  1. 丢失：黑色耳机盒
     地点：图书馆二楼
     时间：2026-11-24 18:20

【待认领】
  1. 拾到：校园卡
     地点：一食堂门口
     时间：2026-11-24 12:10

完整列表与认领：打开站点「失物招领」页
说明：群内不发送联系方式，详情页查看。
~~~

## 约定

- 不发送联系方式到公开群，详情页查看。
- webhook 只放环境变量或仓库 Secrets，不进 Git。
- 失败留档，不静默失败。
