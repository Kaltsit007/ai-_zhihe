#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""失物招领日报机器人。

用法：
    # 只看会发什么，不发送
    python bot/digest_bot.py --dry-run

    # 发到企业微信 / 钉钉群机器人
    python bot/digest_bot.py --webhook https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx

    # 发到飞书群机器人
    python bot/digest_bot.py --webhook https://open.feishu.cn/open-apis/bot/v2/hook/xxx --platform feishu

    # 调用已部署站点的接口（数据在 Supabase 时更方便）
    python bot/digest_bot.py --api https://ai-zhihe.vercel.app --cron-secret xxx

数据来源优先级：
    1) --api：让站点生成并发送
    2) SUPABASE_URL + SUPABASE_ANON_KEY：直接读 public.lost_found
    3) 本地 data/seed/lost-found.csv（离线演示）
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "seed" / "lost-found.csv"
LOG = pathlib.Path(__file__).resolve().parent / "digests.jsonl"

TYPE_LABEL = {"lost": "丢失", "found": "拾到", "picked": "拾到"}


# ----------------------------------------------------------------- 数据来源
def load_from_csv(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return [row for row in csv.DictReader(fh) if (row.get("status") or "open") == "open"]


def load_from_supabase(url: str, key: str) -> list[dict]:
    endpoint = url.rstrip("/") + "/rest/v1/lost_found?select=*&status=eq.open"
    req = urllib.request.Request(
        endpoint,
        headers={"apikey": key, "Authorization": "Bearer " + key, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ----------------------------------------------------------------- 文本生成
def build_text(items: list[dict], today: str) -> str:
    lost = [i for i in items if (i.get("type") or "") in ("lost",)]
    found = [i for i in items if (i.get("type") or "") not in ("lost",)]
    added = [
        i
        for i in items
        if str(i.get("happened_at") or i.get("created_at") or "").startswith(today)
    ]

    lines = [
        "【校园互助 · 失物招领日报】" + today,
        "待寻回 " + str(len(lost)) + " 条 / 待认领 " + str(len(found)) + " 条 / 今日新增 " + str(len(added)) + " 条",
        "",
    ]

    def block(title: str, rows: list[dict], limit: int = 6) -> None:
        lines.append(title)
        if not rows:
            lines.append("  （暂无）")
        for idx, item in enumerate(rows[:limit], 1):
            when = str(item.get("happened_at") or "").replace("T", " ")[:16]
            lines.append(
                "  "
                + str(idx)
                + ". "
                + TYPE_LABEL.get(item.get("type") or "", "信息")
                + "："
                + (item.get("title") or "未命名")
            )
            lines.append("     地点：" + (item.get("location") or item.get("location_name") or "未填写"))
            if when:
                lines.append("     时间：" + when)
        if len(rows) > limit:
            lines.append("  … 另有 " + str(len(rows) - limit) + " 条")
        lines.append("")

    block("【待寻回】", lost)
    block("【待认领】", found)
    lines.append("完整列表与认领：打开站点「失物招领」页")
    lines.append("说明：群内不发送联系方式，详情页查看。")
    return "\n".join(lines)


# ----------------------------------------------------------------- 发送
def payload_for(platform: str, text: str) -> dict:
    if platform == "feishu":
        return {"msg_type": "text", "content": {"text": text}}
    if platform == "generic":
        return {"text": text}
    # 企业微信 / 钉钉 共用
    return {"msgtype": "text", "text": {"content": text}}


def send(webhook: str, payload: dict, retries: int = 3) -> tuple[bool, str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    last = ""
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                webhook,
                data=body,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return True, "HTTP " + str(resp.status) + " " + raw[:120]
        except urllib.error.HTTPError as exc:
            last = "HTTP " + str(exc.code) + " " + exc.read().decode("utf-8", "replace")[:120]
        except Exception as exc:  # noqa: BLE001
            last = type(exc).__name__ + ": " + str(exc)[:120]
        time.sleep(2 * attempt)
    return False, last


def call_api(base: str, secret: str) -> tuple[bool, str]:
    endpoint = base.rstrip("/") + "/api/internal/digest"
    req = urllib.request.Request(
        endpoint,
        data=b"{}",
        headers={"Content-Type": "application/json", "x-cron-secret": secret},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return True, resp.read().decode("utf-8", "replace")[:300]


def append_log(record: dict) -> None:
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="失物招领日报机器人")
    parser.add_argument("--webhook", default=os.environ.get("BOT_WEBHOOK_URL", ""))
    parser.add_argument("--platform", default=os.environ.get("BOT_PLATFORM", "wecom"),
                        choices=["wecom", "dingtalk", "feishu", "generic"])
    parser.add_argument("--api", default="", help="调用已部署站点的 /api/internal/digest")
    parser.add_argument("--cron-secret", default=os.environ.get("CRON_SECRET", ""))
    parser.add_argument("--csv", default=str(SEED))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    today = date.today().strftime("%m-%d")

    if args.api:
        ok, detail = call_api(args.api, args.cron_secret)
        print(("发送成功：" if ok else "发送失败：") + detail)
        append_log({"at": datetime.now().isoformat(timespec="seconds"), "mode": "api",
                    "ok": ok, "detail": detail})
        return 0 if ok else 2

    supabase_url = os.environ.get("SUPABASE_URL") or os.environ.get("NEXT_PUBLIC_SUPABASE_URL", "")
    supabase_key = os.environ.get("SUPABASE_ANON_KEY") or os.environ.get("NEXT_PUBLIC_SUPABASE_ANON_KEY", "")
    if supabase_url and supabase_key:
        try:
            items = load_from_supabase(supabase_url, supabase_key)
            source = "supabase"
        except Exception as exc:  # noqa: BLE001
            print("读取 Supabase 失败，回退本地 CSV：" + str(exc))
            items = load_from_csv(pathlib.Path(args.csv))
            source = "csv"
    else:
        items = load_from_csv(pathlib.Path(args.csv))
        source = "csv"

    text = build_text(items, today)

    if args.dry_run or not args.webhook:
        print(text)
        if not args.webhook and not args.dry_run:
            print("\n[提示] 未提供 --webhook，仅打印不发送。")
        append_log({"at": datetime.now().isoformat(timespec="seconds"), "mode": "dry-run",
                    "source": source, "items": len(items), "ok": True})
        return 0

    ok, detail = send(args.webhook, payload_for(args.platform, text))
    print(("发送成功：" if ok else "发送失败：") + detail)
    print(text)
    append_log({"at": datetime.now().isoformat(timespec="seconds"), "mode": "webhook",
                "platform": args.platform, "source": source, "items": len(items),
                "ok": ok, "detail": detail})
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
