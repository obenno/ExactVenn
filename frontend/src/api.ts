export type SourceInput = {
  name: string;
  items: string;
};

export type PlotPayload = {
  sources: SourceInput[];
  label_mode: 'count' | 'percent' | 'count_percent';
  dpi: number;
};

export type ChatMessage = {
  role: 'user' | 'assistant';
  content: string;
};

async function parseResponse(response: Response) {
  const contentType = response.headers.get('content-type') || '';
  if (response.ok) {
    return contentType.includes('application/json') ? response.json() : response.text();
  }
  let detail = response.statusText;
  try {
    const data = await response.json();
    detail = data.detail || JSON.stringify(data);
  } catch {
    detail = await response.text();
  }
  throw new Error(detail || `Request failed with ${response.status}`);
}

export async function createPlot(payload: PlotPayload) {
  const response = await fetch('/api/plot', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  return parseResponse(response);
}

export async function downloadPlot(payload: PlotPayload) {
  const response = await fetch('/api/download', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    await parseResponse(response);
  }
  return response.blob();
}

export async function getLlmSettings() {
  const response = await fetch('/api/llm-settings');
  return parseResponse(response);
}

export async function saveLlmKey(payload: { api_key: string; api_base_url: string; model: string }) {
  const response = await fetch('/api/llm-key', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  return parseResponse(response);
}

export async function sendChat(payload: {
  messages: ChatMessage[];
  result_context: string;
  api_base_url?: string;
  model?: string;
}) {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  return parseResponse(response);
}
