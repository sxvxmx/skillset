// Store API_KEY, TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID as Worker secrets.
const json = (body, status = 200) => Response.json(body, { status });

export default {
  async fetch(request, env) {
    if (new URL(request.url).pathname !== "/messages") return json({ ok: false }, 404);
    if (request.method !== "POST") return json({ ok: false }, 405);
    if (!env.API_KEY || !env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID)
      return json({ ok: false }, 503);
    const supplied = request.headers.get("X-API-Key") || "";
    // Compare fixed-length hashes using the Workers timing-safe primitive.
    const digest = async value => crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
    if (!crypto.subtle.timingSafeEqual(await digest(supplied), await digest(env.API_KEY)))
      return json({ ok: false }, 401);
    let body;
    try { body = await request.json(); } catch { return json({ ok: false }, 400); }
    if (!body || typeof body.content !== "string" || !body.content.trim() ||
        body.content.length > 3800 || typeof body.source !== "string" ||
        !body.source.trim() || body.source.length > 128)
      return json({ ok: false }, 400);
    try {
      const response = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text: `${body.source}\n\n${body.content}` })
      });
      const result = await response.json();
      if (!response.ok || !result.ok) {
        const status = response.status === 429 ? 429 : response.status >= 500 ? 502 : 400;
        return json({ ok: false, ...(result.parameters?.retry_after ? { retry_after: result.parameters.retry_after } : {}) }, status);
      }
      return json({ ok: true, message_id: result.result.message_id });
    } catch { return json({ ok: false }, 502); }
  }
};
