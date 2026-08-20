export interface Env {
    ASSET_BUCKET: R2Bucket;
    AUTH_BEARER_TOKEN: string;
}

export default {
    async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
        // 1. Enforce POST constraint for payload deliveries
        if (request.method !== 'POST') {
            return new Response('Method Not Allowed. Required: POST', { status: 405 });
        }

        // 2. Authenticate the Generative API Webhook
        const authHeader = request.headers.get('Authorization');
        if (!authHeader || authHeader !== `Bearer ${env.AUTH_BEARER_TOKEN}`) {
            return new Response('Unauthorized Webhook Origin', { status: 401 });
        }

        try {
            // 3. Parse JSON payload (Expects: { "task_id": "...", "model_url": "https://..." })
            const payload: any = await request.json();
            
            if (!payload.model_url || !payload.task_id) {
                return new Response('Invalid Payload Signature. Required: model_url, task_id', { status: 400 });
            }

            // 4. Stream binary from external CDN directly to R2
            const cdnResponse = await fetch(payload.model_url);
            if (!cdnResponse.ok) {
                throw new Error(`Failed to fetch from CDN: ${cdnResponse.statusText}`);
            }

            const assetKey = `generative_meshes/${payload.task_id}.glb`;

            // 5. Commit to R2 Bucket (This natively triggers an rclone sync to the local edge node)
            await env.ASSET_BUCKET.put(assetKey, cdnResponse.body, {
                httpMetadata: { contentType: 'model/gltf-binary' }
            });

            return new Response(`[SUCCESS] Asset ${payload.task_id} successfully buffered into R2 cache.`, { status: 200 });
        } catch (error: any) {
            return new Response(`[EDGE_FAILURE] Pipeline execution crashed: ${error.message}`, { status: 500 });
        }
    }
};
