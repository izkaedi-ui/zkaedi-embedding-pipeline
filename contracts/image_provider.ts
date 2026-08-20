/**
 * Corrected Canonical Contracts — Image Generation Provider Engine
 * Provides capability-driven request validation, native HTTP endpoints, and provider abstractions.
 */

import http from "node:http";

export type Aspect = "square" | "portrait" | "landscape";
export type Quality = "low" | "medium" | "high";
export type OutputMimeType = "image/png" | "image/webp" | "image/jpeg";

export interface ImageSize {
  aspect: Aspect;
  width: number;
  height: number;
}

export interface LoraBinding {
  id: string;
  scale: number;
}

export interface ReferenceImageBinding {
  assetId: string;
  weight?: number;
}

export interface IdentityProfile {
  id: string;
  name: string;
  anchorPrompt: string;
  negativePrompt?: string;
  referenceImages?: ReferenceImageBinding[];
  loras?: LoraBinding[];
  defaultSeed?: number;
}

export interface IdentitySelection {
  profileId?: string;
  referenceImages?: ReferenceImageBinding[];
  loras?: LoraBinding[];
  seed?: number;
}

export interface GenerateRequest {
  prompt: string;
  negativePrompt?: string;
  size: ImageSize;
  quality: Quality;
  identity?: IdentitySelection;
}

export interface ProviderCapabilities {
  supportedSizes: readonly ImageSize[];
  supportedQualities: readonly Quality[];

  referenceImages?: {
    maxCount: number;
    acceptedMimeTypes: readonly OutputMimeType[];
    maxBytesPerImage: number;
  };

  loras?: {
    maxCount: number;
    scaleRange: { min: number; max: number };
  };

  seeds?: {
    min: number;
    max: number;
  };
}

export interface ValidationIssue {
  path: string;
  code: string;
  message: string;
}

export interface ValidationResult {
  valid: boolean;
  issues: readonly ValidationIssue[];
}

export type ImagePayload =
  | { dataUrl: string; url?: never }
  | { url: string; dataUrl?: never };

export interface ImageResultBase {
  id: string;
  provider: string;
  mimeType: OutputMimeType;
  width: number;
  height: number;
  revisedPrompt?: string;
}

export type ImageResult = ImageResultBase & ImagePayload;

export interface ResolvedAssetMetadata {
  assetId: string;
  ownerId: string;
  mimeType: OutputMimeType;
  byteLength: number;
  width: number;
  height: number;
}

export class ProviderValidationError extends Error {
  readonly code = "provider_validation_failed";
  constructor(readonly issues: readonly ValidationIssue[]) {
    super("Provider validation failed");
    this.name = "ProviderValidationError";
  }
}

export interface ImageProvider {
  readonly name: string;
  readonly capabilities: ProviderCapabilities;

  validate(request: GenerateRequest): ValidationResult;

  generate(
    request: GenerateRequest,
    signal: AbortSignal
  ): Promise<ImageResult>;
}

// ---------------------------------------------------------------------------
// Capability Definition Startup Validation
// ---------------------------------------------------------------------------

export function validateCapabilities(capabilities: ProviderCapabilities): ValidationResult {
  const issues: ValidationIssue[] = [];

  if (!capabilities || typeof capabilities !== "object") {
    return { valid: false, issues: [{ path: "capabilities", code: "invalid", message: "Capabilities must be an object" }] };
  }

  if (!Array.isArray(capabilities.supportedSizes) || capabilities.supportedSizes.length === 0) {
    issues.push({ path: "supportedSizes", code: "invalid", message: "supportedSizes must be a non-empty array" });
  } else {
    for (const [i, s] of capabilities.supportedSizes.entries()) {
      if (!s || !["square", "portrait", "landscape"].includes(s.aspect)) {
        issues.push({ path: `supportedSizes[${i}].aspect`, code: "invalid", message: "Invalid aspect ratio" });
      }
      if (typeof s.width !== "number" || !Number.isFinite(s.width) || s.width <= 0) {
        issues.push({ path: `supportedSizes[${i}].width`, code: "invalid", message: "width must be a positive finite number" });
      }
      if (typeof s.height !== "number" || !Number.isFinite(s.height) || s.height <= 0) {
        issues.push({ path: `supportedSizes[${i}].height`, code: "invalid", message: "height must be a positive finite number" });
      }
    }
  }

  if (capabilities.referenceImages) {
    if (typeof capabilities.referenceImages.maxCount !== "number" || capabilities.referenceImages.maxCount < 0) {
      issues.push({ path: "referenceImages.maxCount", code: "invalid", message: "maxCount must be non-negative" });
    }
    if (typeof capabilities.referenceImages.maxBytesPerImage !== "number" || capabilities.referenceImages.maxBytesPerImage <= 0) {
      issues.push({ path: "referenceImages.maxBytesPerImage", code: "invalid", message: "maxBytesPerImage must be positive" });
    }
  }

  if (capabilities.loras) {
    if (typeof capabilities.loras.maxCount !== "number" || capabilities.loras.maxCount < 0) {
      issues.push({ path: "loras.maxCount", code: "invalid", message: "maxCount must be non-negative" });
    }
    const { min, max } = capabilities.loras.scaleRange ?? {};
    if (typeof min !== "number" || typeof max !== "number" || min > max) {
      issues.push({ path: "loras.scaleRange", code: "invalid", message: "scaleRange min must be <= max" });
    }
  }

  return { valid: issues.length === 0, issues };
}

// ---------------------------------------------------------------------------
// Capability-driven request validation (accepting unknown runtime input)
// ---------------------------------------------------------------------------

function supportsSize(
  requested: ImageSize,
  capabilities: ProviderCapabilities
): boolean {
  return capabilities.supportedSizes.some(
    (s) =>
      s.aspect === requested.aspect &&
      s.width === requested.width &&
      s.height === requested.height
  );
}

export function validateGenerateRequest(
  input: unknown,
  capabilities: ProviderCapabilities
): ValidationResult {
  const issues: ValidationIssue[] = [];

  if (!input || typeof input !== "object") {
    return {
      valid: false,
      issues: [{ path: "request", code: "invalid_type", message: "Request must be a non-null object" }],
    };
  }

  const req = input as Partial<GenerateRequest>;

  if (typeof req.prompt !== "string" || req.prompt.trim().length === 0) {
    issues.push({
      path: "prompt",
      code: "required",
      message: "prompt must be a non-empty string",
    });
  }

  if (!req.size || typeof req.size !== "object") {
    issues.push({
      path: "size",
      code: "required",
      message: "size is required and must be an object",
    });
  } else if (!supportsSize(req.size, capabilities)) {
    issues.push({
      path: "size",
      code: "unsupported",
      message: `size ${req.size.width}x${req.size.height} (${req.size.aspect}) is not supported by this provider`,
    });
  }

  if (!req.quality || !capabilities.supportedQualities.includes(req.quality)) {
    issues.push({
      path: "quality",
      code: "unsupported",
      message: `quality "${String(req.quality)}" is not supported by this provider`,
    });
  }

  const refs = req.identity?.referenceImages ?? [];
  if (Array.isArray(refs) && refs.length > 0) {
    if (!capabilities.referenceImages) {
      issues.push({
        path: "identity.referenceImages",
        code: "unsupported",
        message: "this provider does not support reference images",
      });
    } else if (refs.length > capabilities.referenceImages.maxCount) {
      issues.push({
        path: "identity.referenceImages",
        code: "limit_exceeded",
        message: `reference image count ${refs.length} exceeds provider limit of ${capabilities.referenceImages.maxCount}`,
      });
    }

    for (const [i, ref] of refs.entries()) {
      if (!ref || typeof ref.assetId !== "string" || ref.assetId.trim().length === 0) {
        issues.push({
          path: `identity.referenceImages[${i}].assetId`,
          code: "invalid",
          message: "assetId must be a non-empty string",
        });
      }
      if (ref?.weight !== undefined && (typeof ref.weight !== "number" || !Number.isFinite(ref.weight))) {
        issues.push({
          path: `identity.referenceImages[${i}].weight`,
          code: "invalid",
          message: "weight must be a finite number",
        });
      }
    }
  }

  const loras = req.identity?.loras ?? [];
  if (Array.isArray(loras) && loras.length > 0) {
    if (!capabilities.loras) {
      issues.push({
        path: "identity.loras",
        code: "unsupported",
        message: "this provider does not support LoRAs",
      });
    } else {
      if (loras.length > capabilities.loras.maxCount) {
        issues.push({
          path: "identity.loras",
          code: "limit_exceeded",
          message: `LoRA count ${loras.length} exceeds provider limit of ${capabilities.loras.maxCount}`,
        });
      }
      const { min, max } = capabilities.loras.scaleRange;
      for (const [i, lora] of loras.entries()) {
        if (!lora || typeof lora.id !== "string" || lora.id.trim().length === 0) {
          issues.push({
            path: `identity.loras[${i}].id`,
            code: "invalid",
            message: "id must be a non-empty string",
          });
        }
        if (typeof lora?.scale !== "number" || !Number.isFinite(lora.scale)) {
          issues.push({
            path: `identity.loras[${i}].scale`,
            code: "invalid",
            message: "scale must be a finite number",
          });
        } else if (lora.scale < min || lora.scale > max) {
          issues.push({
            path: `identity.loras[${i}].scale`,
            code: "out_of_range",
            message: `scale must be in [${min}, ${max}]`,
          });
        }
      }
    }
  }

  if (req.identity?.seed !== undefined) {
    if (!capabilities.seeds) {
      issues.push({
        path: "identity.seed",
        code: "unsupported",
        message: "this provider does not support seeds",
      });
    } else if (
      typeof req.identity.seed !== "number" ||
      !Number.isInteger(req.identity.seed) ||
      !Number.isFinite(req.identity.seed)
    ) {
      issues.push({
        path: "identity.seed",
        code: "invalid",
        message: "seed must be an integer",
      });
    } else if (
      req.identity.seed < capabilities.seeds.min ||
      req.identity.seed > capabilities.seeds.max
    ) {
      issues.push({
        path: "identity.seed",
        code: "out_of_range",
        message: `seed must be in [${capabilities.seeds.min}, ${capabilities.seeds.max}]`,
      });
    }
  }

  return { valid: issues.length === 0, issues };
}

export function validateAgainstCapabilities(
  request: GenerateRequest,
  capabilities: ProviderCapabilities
): ValidationResult {
  return validateGenerateRequest(request, capabilities);
}

// ---------------------------------------------------------------------------
// Native HTTP capability discovery (no Express)
// ---------------------------------------------------------------------------

const ASPECTS = ["square", "portrait", "landscape"] as const;

function isAspect(value: string): value is Aspect {
  return (ASPECTS as readonly string[]).includes(value);
}

function sendJson(
  res: http.ServerResponse,
  statusCode: number,
  data: unknown,
  headers: Record<string, string> = {}
) {
  res.writeHead(statusCode, {
    "Content-Type": "application/json",
    ...headers,
  });
  res.end(JSON.stringify(data));
}

export function handleCapabilities(
  req: http.IncomingMessage,
  res: http.ServerResponse,
  provider: ImageProvider
): boolean {
  let pathname: string;
  try {
    const parsedUrl = new URL(req.url ?? "/", "http://localhost");
    pathname = parsedUrl.pathname;
  } catch {
    sendJson(res, 400, { error: "invalid_request_url" });
    return true;
  }

  // GET /capabilities
  if (req.method === "GET" && pathname === "/capabilities") {
    sendJson(
      res,
      200,
      {
        provider: provider.name,
        capabilities: provider.capabilities,
        timestamp: new Date().toISOString(),
      },
      {
        "Cache-Control": "private, max-age=60",
      }
    );
    return true;
  }

  // GET /capabilities/aspects/:aspect
  const aspectMatch = pathname.match(/^\/capabilities\/aspects\/([^/]+)$/);
  if (req.method === "GET" && aspectMatch) {
    const candidate = aspectMatch[1];
    if (!isAspect(candidate)) {
      sendJson(res, 400, {
        error: "invalid_aspect",
        allowed: ASPECTS,
      });
      return true;
    }

    const supported = provider.capabilities.supportedSizes.some(
      (s) => s.aspect === candidate
    );

    sendJson(res, 200, {
      aspect: candidate,
      supported,
      provider: provider.name,
    });
    return true;
  }

  return false;
}

// ---------------------------------------------------------------------------
// Provider implementation adapter
// ---------------------------------------------------------------------------

export class CurrentProvider implements ImageProvider {
  readonly name = "current";
  readonly capabilities: ProviderCapabilities = {
    supportedSizes: [
      { aspect: "square", width: 1024, height: 1024 },
      { aspect: "portrait", width: 1024, height: 1536 },
      { aspect: "landscape", width: 1536, height: 1024 },
    ],
    supportedQualities: ["low", "medium", "high"],
    // referenceImages / loras / seeds omitted until trusted resolution boundary exists
  };

  validate(request: GenerateRequest): ValidationResult {
    return validateGenerateRequest(request, this.capabilities);
  }

  async generate(
    request: GenerateRequest,
    signal: AbortSignal
  ): Promise<ImageResult> {
    const validation = this.validate(request);
    if (!validation.valid) {
      throw new ProviderValidationError(validation.issues);
    }

    if (signal?.aborted) {
      throw signal.reason instanceof Error
        ? signal.reason
        : new Error("Generation request aborted");
    }

    throw new Error("current_provider_generation_not_configured");
  }
}
