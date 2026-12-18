/**
 * Paper Ink AI Gateway — Cloudflare Worker
 * Secrets required:
 *   DEEPSEEK_API_KEY
 *   OPENAI_API_KEY
 * Optional variables:
 *   DEEPSEEK_MODEL (default: deepseek-chat)
 *   OPENAI_MODEL (default: gpt-4.1)
 *   ALLOWED_ORIGIN (default: https://xiejiangning0830.github.io)
 */
const cors = (origin, env) => {
  const allowed = env.ALLOWED_ORIGIN || "https://xiejiangning0830.github.io";
  const ok = origin === allowed;
  return {
    "Access-Control-Allow-Origin": ok ? origin : allowed,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Vary": "Origin"
  };
};
function json(data, status, headers) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", ...headers }
  });
}
export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const headers = cors(origin, env);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers });
    if (origin && headers["Access-Control-Allow-Origin"] !== origin) return json({error:"Origin not allowed"},403,headers);
    if (request.method !== "POST") return json({error:"Use POST"},405,headers);
    try {
      const body = await request.json();
      const task = body.task || "writing";
      const system = String(body.system || "");
      const prompt = String(body.prompt || "");
      if (!prompt.trim()) return json({error:"Prompt is required"},400,headers);
      const useGPT = ["architecture","review"].includes(task);
      const key = useGPT ? env.OPENAI_API_KEY : env.DEEPSEEK_API_KEY;
      if (!key) return json({error: useGPT ? "OPENAI_API_KEY is not configured" : "DEEPSEEK_API_KEY is not configured"},500,headers);
      const base = useGPT ? "https://api.openai.com/v1" : "https://api.deepseek.com/v1";
      const model = useGPT ? (env.OPENAI_MODEL || "gpt-4.1") : (env.DEEPSEEK_MODEL || "deepseek-chat");
      const upstream = await fetch(base + "/chat/completions", {
        method:"POST",
        headers:{"Authorization":"Bearer "+key,"Content-Type":"application/json"},
        body:JSON.stringify({
          model,
          messages:[{role:"system",content:system},{role:"user",content:prompt}],
          temperature: useGPT ? 0.45 : 0.85,
          stream:false
        })
      });
      const data = await upstream.json();
      if (!upstream.ok) return json({error:data.error?.message || "Upstream model request failed",provider:useGPT?"openai":"deepseek",status:upstream.status},upstream.status,headers);
      return json({text:data.choices?.[0]?.message?.content || "",provider:useGPT?"openai":"deepseek",model},200,headers);
    } catch (e) {
      return json({error:e.message || "Gateway error"},500,headers);
    }
  }
};
