"use client";

import { useRef, useState } from "react";
import { ingestFile } from "@/lib/api";

type Status =
  | { type: "idle" }
  | { type: "loading" }
  | { type: "success"; doc_id: string; chunks: number }
  | { type: "error"; message: string };

export default function UploadPage() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [status, setStatus] = useState<Status>({ type: "idle" });

  async function handleUpload() {
    const file = inputRef.current?.files?.[0];
    if (!file) return;
    setStatus({ type: "loading" });
    try {
      const result = await ingestFile(file);
      setStatus({ type: "success", doc_id: result.doc_id, chunks: result.chunks_stored });
    } catch (e: unknown) {
      const err = e as Error & { status?: number };
      const msg =
        err.status === 409
          ? "This document has already been uploaded."
          : err.message ?? "Upload failed";
      setStatus({ type: "error", message: msg });
    }
  }

  return (
    <main className="mx-auto max-w-2xl px-4 py-16">
      <h1 className="text-2xl font-semibold">Upload Document</h1>
      <p className="mt-1 text-sm text-neutral-500">Supported formats: .txt, .pdf — max 20 MB</p>

      <div className="mt-8 flex flex-col gap-4">
        <input
          ref={inputRef}
          type="file"
          accept=".txt,.pdf"
          className="block w-full text-sm text-neutral-700 file:mr-4 file:rounded-md file:border-0 file:bg-neutral-100 file:px-4 file:py-2 file:text-sm file:font-medium hover:file:bg-neutral-200"
          onChange={() => setStatus({ type: "idle" })}
        />
        <button
          onClick={handleUpload}
          disabled={status.type === "loading"}
          className="w-fit rounded-md bg-neutral-900 px-5 py-2 text-sm font-medium text-white hover:bg-neutral-700 disabled:opacity-50"
        >
          {status.type === "loading" ? "Uploading…" : "Upload"}
        </button>
      </div>

      {status.type === "success" && (
        <div className="mt-6 rounded-md border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800">
          Uploaded successfully — {status.chunks} chunks stored (doc_id: {status.doc_id})
        </div>
      )}

      {status.type === "error" && (
        <div className="mt-6 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {status.message}
        </div>
      )}
    </main>
  );
}
