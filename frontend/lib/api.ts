export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Health = { status: string; llm_provider: string };

export async function getHealth(): Promise<Health> {
  const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Backend returned ${res.status}`);
  return res.json();
}

export async function ingestFile(file: File): Promise<{ doc_id: string; chunks_stored: number }> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_URL}/ingest`, { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw Object.assign(new Error(err.detail ?? "Ingest failed"), { status: res.status });
  }
  return res.json();
}

export type SourceChunk = {
  id: string;
  text: string;
  metadata: { filename: string; doc_id: string; chunk_index: number };
  distance: number;
};

type StreamEvent =
  | { type: "sources"; sources: SourceChunk[] }
  | { type: "token"; content: string }
  | { type: "error"; message: string }
  | { type: "done" };

export async function streamQuery(
  question: string,
  onChunk: (text: string) => void,
  onSources: (sources: SourceChunk[]) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_URL}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Query failed");
  }

  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      const event = JSON.parse(line.slice(6)) as StreamEvent;
      switch (event.type) {
        case "sources":
          onSources(event.sources);
          break;
        case "token":
          onChunk(event.content);
          break;
        case "error":
          throw new Error(event.message);
        case "done":
          return;
      }
    }
  }
}
