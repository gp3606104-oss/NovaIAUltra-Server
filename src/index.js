export default {
  async fetch(request, env) {
    const cors = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type"
    };

    const json = (data, status = 200) =>
      new Response(JSON.stringify(data), {
        status,
        headers: { ...cors, "Content-Type": "application/json" }
      });

    if (request.method === "OPTIONS") {
      return new Response(null, { headers: cors });
    }

    const url = new URL(request.url);

    if (url.pathname === "/health" && request.method === "GET") {
      return json({ status: "ok", service: "Nova IA Ultra" });
    }

    if (url.pathname !== "/chat" || request.method !== "POST") {
      return json({ error: "Not found" }, 404);
    }

    if (!env.GEMINI_API_KEY || !env.GEMINI_MODEL) {
      return json({ error: "Gemini configuration missing" }, 500);
    }

    try {
      const body = await request.json();
      const message = body.message || body.prompt;

      if (typeof message !== "string" || !message.trim()) {
        return json({ error: "Message is required" }, 400);
      }

      const response = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(env.GEMINI_MODEL)}:generateContent`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "x-goog-api-key": env.GEMINI_API_KEY
          },
          body: JSON.stringify({
            contents: [{ parts: [{ text: message }] }]
          })
        }
      );

      const result = await response.json();

      if (!response.ok) {
        return json({
          error: "Gemini API error",
          details: result.error?.message || "Request failed"
        }, response.status);
      }

      const reply = result.candidates?.[0]?.content?.parts
        ?.map(part => part.text || "")
        .join("");

      return json({ reply: reply || "No response received" });
    } catch {
      return json({ error: "Invalid request or server error" }, 500);
    }
  }
};
