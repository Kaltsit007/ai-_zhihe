import { ok } from "@/lib/api/respond";

export const dynamic = "force-dynamic";

/**
 * 机器人链路回声接口。
 *
 * 用途：没有真实群 webhook 时，把 BOT_WEBHOOK_URL 指向本站这个地址，
 * 就能在不接群的情况下验证“生成日报 → POST → 收到”整条链路。
 * 收到的最新一条会保存在内存里，GET 可读回，管理员可在管理页查看。
 *
 * 接真实群时，只需把 BOT_WEBHOOK_URL 换成群机器人地址，代码不用改。
 */
type EchoStore = { last?: { at: string; body: unknown } };

const globalForEcho = globalThis as unknown as { __botEcho?: EchoStore };
const store: EchoStore = (globalForEcho.__botEcho ??= {});

export async function POST(request: Request) {
  let body: unknown = null;
  try {
    body = await request.json();
  } catch {
    body = await request.text();
  }
  store.last = { at: new Date().toISOString(), body };
  return ok({ received: true });
}

export async function GET() {
  return ok(store.last ?? null);
}
