"use client";

import { useRef, useState } from "react";
import { streamQuery, SourceChunk } from "@/lib/api";

type Message =
  | { id: string; role: "user"; content: string }
  | { id: string; role: "assistant"; content: string; sources: SourceChunk[] };

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const question = input.trim();
    if (!question || loading) return;

    if (abortRef.current) abortRef.current.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setInput("");
    setLoading(true);
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: "user", content: question },
      { id: crypto.randomUUID(), role: "assistant", content: "", sources: [] },
    ]);

    try {
      await streamQuery(
        question,
        (chunk) => {
          setMessages((prev) => {
            const next = [...prev];
            const last = next[next.length - 1];
            if (last.role === "assistant") {
              next[next.length - 1] = { ...last, content: last.content + chunk };
            }
            return next;
          });
        },
        (sources) => {
          setMessages((prev) => {
            const next = [...prev];
            const last = next[next.length - 1];
            if (last.role === "assistant") {
              next[next.length - 1] = { ...last, sources };
            }
            return next;
          });
        },
        controller.signal,
      );
    } catch (e: unknown) {
      if ((e as Error).name === "AbortError") return;
      const msg = (e as Error).message ?? "Error";
      setMessages((prev) => {
        const next = [...prev];
        const last = next[next.length - 1];
        if (last.role === "assistant") {
          next[next.length - 1] = { ...last, content: `[Error: ${msg}]` };
        }
        return next;
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-2xl flex-col px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold">Chat</h1>

      <div className="flex flex-1 flex-col gap-4 overflow-y-auto pb-4">
        {messages.length === 0 && (
          <p className="text-sm text-neutral-400">Ask a question about your uploaded documents.</p>
        )}
        {messages.map((msg, i) => (
          <div key={msg.id} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[80%] rounded-xl px-4 py-2 text-sm ${
                msg.role === "user"
                  ? "bg-neutral-900 text-white"
                  : "border border-neutral-200 bg-white text-neutral-900"
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.content || (loading && i === messages.length - 1 ? "…" : "")}</p>
              {msg.role === "assistant" && msg.sources.length > 0 && (
                <details className="mt-2 text-xs">
                  <summary className="cursor-pointer text-neutral-500 hover:text-neutral-700">
                    {msg.sources.length} source{msg.sources.length !== 1 ? "s" : ""}
                  </summary>
                  <ul className="mt-1 space-y-1">
                    {msg.sources.map((src, j) => (
                      <li key={src.id} className="rounded border border-neutral-100 bg-neutral-50 p-2">
                        <span className="font-medium text-neutral-700">[{j + 1}] {src.metadata.filename}</span>
                        <p className="mt-0.5 line-clamp-3 text-neutral-500">{src.text}</p>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="mt-4 flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question…"
          disabled={loading}
          className="flex-1 rounded-md border border-neutral-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-neutral-900 disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="rounded-md bg-neutral-900 px-4 py-2 text-sm font-medium text-white hover:bg-neutral-700 disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </main>
  );
}
