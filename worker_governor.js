export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("Method not allowed", { status: 405 });
    
    const body = await request.json();
    const { action, semantic_hash, payload, result } = body;

    if (action === "GET_CACHE") {
      const cached = await env.ZKAEDI_TELEMETRY.prepare("SELECT result FROM audit_cache WHERE semantic_hash = ?").bind(semantic_hash).first();
      return new Response(JSON.stringify(cached), { headers: { 'Content-Type': 'application/json' }});
    }

    if (action === "PUT_CACHE") {
      await env.ZKAEDI_TELEMETRY.prepare("INSERT OR REPLACE INTO audit_cache (semantic_hash, result, hamiltonian_state_vector) VALUES (?, ?, ?)")
        .bind(semantic_hash, result, payload.vector || 0)
        .run();
      return new Response("Cached", { status: 200 });
    }

    return new Response("Unknown action", { status: 400 });
  }
};
