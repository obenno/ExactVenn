export type LlmProviderKind = 'openai-compatible' | 'anthropic' | 'gemini';

export type LlmModel = {
  id: string;
  name: string;
  supportsImage: boolean;
  context?: number;
  output?: number;
  inputCost?: number;
  outputCost?: number;
};

export type LlmProvider = {
  id: string;
  name: string;
  kind: LlmProviderKind;
  baseUrl: string;
  docsUrl?: string;
  models: LlmModel[];
};

type ModelsDevModel = {
  id?: string;
  name?: string;
  modalities?: { input?: string[]; output?: string[] };
  limit?: { context?: number; output?: number };
  cost?: { input?: number; output?: number };
};

type ModelsDevProvider = {
  id?: string;
  name?: string;
  npm?: string;
  api?: string;
  doc?: string;
  models?: Record<string, ModelsDevModel>;
};

type ModelsDevCatalog = Record<string, ModelsDevProvider>;

export type LlmRequest = {
  provider: LlmProvider;
  model: string;
  endpoint: string;
  apiKey: string;
  prompt: string;
  imageDataUrl?: string;
};

const modelsDevUrl = 'https://models.dev/api.json';
const supportedProviderIds = new Set([
  'openai',
  'anthropic',
  'google',
  'moonshotai',
  'minimax',
  'deepseek',
  'zhipuai'
]);

const fallbackProviders: LlmProvider[] = [
  {
    id: 'openai',
    name: 'OpenAI',
    kind: 'openai-compatible',
    baseUrl: 'https://api.openai.com/v1',
    docsUrl: 'https://platform.openai.com/docs/models',
    models: [
      { id: 'gpt-4.1', name: 'GPT-4.1', supportsImage: true },
      { id: 'gpt-4o', name: 'GPT-4o', supportsImage: true }
    ]
  },
  {
    id: 'anthropic',
    name: 'Anthropic',
    kind: 'anthropic',
    baseUrl: 'https://api.anthropic.com',
    docsUrl: 'https://docs.anthropic.com/en/docs/about-claude/models',
    models: [
      { id: 'claude-sonnet-4-20250514', name: 'Claude Sonnet 4', supportsImage: true },
      { id: 'claude-3-5-sonnet-20241022', name: 'Claude 3.5 Sonnet', supportsImage: true }
    ]
  },
  {
    id: 'google',
    name: 'Google Gemini',
    kind: 'gemini',
    baseUrl: 'https://generativelanguage.googleapis.com/v1beta',
    docsUrl: 'https://ai.google.dev/gemini-api/docs/models',
    models: [
      { id: 'gemini-2.5-pro', name: 'Gemini 2.5 Pro', supportsImage: true },
      { id: 'gemini-2.5-flash', name: 'Gemini 2.5 Flash', supportsImage: true }
    ]
  },
  {
    id: 'custom-local',
    name: 'Custom / Local endpoint',
    kind: 'openai-compatible',
    baseUrl: 'http://127.0.0.1:11434/v1',
    models: [{ id: 'custom-model', name: 'custom-model', supportsImage: true }]
  }
];

function providerKind(providerId: string, npm = ''): LlmProviderKind | null {
  if (providerId === 'anthropic' || npm.includes('@ai-sdk/anthropic')) return 'anthropic';
  if (providerId === 'google' || npm === '@ai-sdk/google') return 'gemini';
  if (providerId === 'openai' || npm.includes('@ai-sdk/openai') || npm.includes('openai-compatible')) return 'openai-compatible';
  return null;
}

function defaultBaseUrl(providerId: string, kind: LlmProviderKind, api?: string) {
  if (api) return api.replace(/\/$/, '');
  if (providerId === 'openai') return 'https://api.openai.com/v1';
  if (kind === 'anthropic') return 'https://api.anthropic.com';
  if (kind === 'gemini') return 'https://generativelanguage.googleapis.com/v1beta';
  return '';
}

function parseModels(models: Record<string, ModelsDevModel> | undefined): LlmModel[] {
  return Object.entries(models ?? {})
    .map(([modelId, model]) => ({
      id: model.id ?? modelId,
      name: model.name ?? model.id ?? modelId,
      supportsImage: Boolean(model.modalities?.input?.includes('image')),
      context: model.limit?.context,
      output: model.limit?.output,
      inputCost: model.cost?.input,
      outputCost: model.cost?.output
    }))
    .filter((model) => model.id)
    .sort((a, b) => Number(b.supportsImage) - Number(a.supportsImage) || a.name.localeCompare(b.name));
}

export async function loadLlmProviders(): Promise<LlmProvider[]> {
  const response = await fetch(modelsDevUrl, { method: 'GET' });
  if (!response.ok) throw new Error(`models.dev metadata request failed with ${response.status}`);
  const catalog = (await response.json()) as ModelsDevCatalog;
  const providers = Object.entries(catalog)
    .map(([providerId, provider]) => {
      const id = provider.id ?? providerId;
      if (!supportedProviderIds.has(id)) return null;
      const kind = providerKind(id, provider.npm ?? '');
      if (!kind) return null;
      const models = parseModels(provider.models);
      if (!models.length) return null;
      return {
        id,
        name: provider.name ?? id,
        kind,
        baseUrl: defaultBaseUrl(id, kind, provider.api),
        docsUrl: provider.doc,
        models
      } satisfies LlmProvider;
    })
    .filter((provider): provider is LlmProvider => Boolean(provider));
  return [
    ...providers,
    fallbackProviders.find((provider) => provider.id === 'custom-local') as LlmProvider
  ];
}

export function getFallbackProviders() {
  return fallbackProviders;
}

function normalizeEndpoint(endpoint: string) {
  return endpoint.trim().replace(/\/$/, '');
}

async function parseProviderResponse(response: Response) {
  if (response.ok) return response.json();
  let detail = response.statusText;
  try {
    const data = await response.json();
    detail = data.error?.message || data.message || JSON.stringify(data);
  } catch {
    detail = await response.text();
  }
  throw new Error(detail || `LLM request failed with ${response.status}`);
}

function optionalAuthHeaders(apiKey: string, provider: LlmProvider) {
  const trimmed = apiKey.trim();
  if (!trimmed && provider.id === 'custom-local') return {};
  if (!trimmed) throw new Error('API key is required for this provider');
  return { Authorization: `Bearer ${trimmed}` };
}

function splitPngDataUrl(dataUrl: string) {
  const marker = 'data:image/png;base64,';
  if (!dataUrl.startsWith(marker)) throw new Error('Expected PNG data URL for multimodal request');
  return dataUrl.slice(marker.length);
}

export async function sendLlmRequest(request: LlmRequest): Promise<string> {
  if (request.provider.kind === 'gemini') {
    const endpoint = `${normalizeEndpoint(request.endpoint)}/models/${encodeURIComponent(request.model)}:generateContent?key=${encodeURIComponent(request.apiKey.trim())}`;
    const parts: Array<Record<string, unknown>> = [{ text: request.prompt }];
    if (request.imageDataUrl) parts.push({ inline_data: { mime_type: 'image/png', data: splitPngDataUrl(request.imageDataUrl) } });
    const response = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ contents: [{ role: 'user', parts }], generationConfig: { temperature: 0.2, maxOutputTokens: 1200 } })
    });
    const data = await parseProviderResponse(response);
    return data.candidates?.[0]?.content?.parts?.map((part: { text?: string }) => part.text ?? '').join('\n').trim() || 'No text response returned.';
  }

  if (request.provider.kind === 'anthropic') {
    const endpoint = `${normalizeEndpoint(request.endpoint)}/v1/messages`;
    const content: Array<Record<string, unknown>> = [{ type: 'text', text: request.prompt }];
    if (request.imageDataUrl) {
      content.push({
        type: 'image',
        source: { type: 'base64', media_type: 'image/png', data: splitPngDataUrl(request.imageDataUrl) }
      });
    }
    const response = await fetch(endpoint, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-api-key': request.apiKey.trim(),
        'anthropic-version': '2023-06-01',
        'anthropic-dangerous-direct-browser-access': 'true'
      },
      body: JSON.stringify({ model: request.model, max_tokens: 1200, messages: [{ role: 'user', content }] })
    });
    const data = await parseProviderResponse(response);
    return data.content?.filter((block: { type?: string }) => block.type === 'text').map((block: { text?: string }) => block.text ?? '').join('\n').trim() || 'No text response returned.';
  }

  const endpoint = `${normalizeEndpoint(request.endpoint)}/chat/completions`;
  const content: Array<Record<string, unknown>> = [{ type: 'text', text: request.prompt }];
  if (request.imageDataUrl) content.push({ type: 'image_url', image_url: { url: request.imageDataUrl } });
  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...optionalAuthHeaders(request.apiKey, request.provider)
    },
    body: JSON.stringify({ model: request.model, temperature: 0.2, messages: [{ role: 'user', content }] })
  });
  const data = await parseProviderResponse(response);
  return data.choices?.[0]?.message?.content?.trim() || 'No text response returned.';
}
