import Link from "next/link";
import { getHealth } from "@/lib/api";

export default async function Home() {
  let status: string;
  try {
    const health = await getHealth();
    status = `Backend is up (provider: ${health.llm_provider})`;
  } catch {
    status = "Backend is not reachable. Start it with uvicorn on port 8000.";
  }

  return (
    <main className="mx-auto max-w-2xl px-4 py-16">
      <h1 className="text-3xl font-semibold">RAG Chat</h1>
      <p className="mt-2 text-neutral-600">
        Upload documents and ask questions. Answers will cite their sources.
      </p>
      <p className="mt-8 rounded-md border border-neutral-200 bg-white px-4 py-3 text-sm">{status}</p>
      <nav className="mt-8 flex gap-4">
        <Link
          href="/upload"
          className="rounded-md bg-neutral-900 px-5 py-2 text-sm font-medium text-white hover:bg-neutral-700"
        >
          Upload Documents
        </Link>
        <Link
          href="/chat"
          className="rounded-md border border-neutral-200 bg-white px-5 py-2 text-sm font-medium text-neutral-900 hover:bg-neutral-50"
        >
          Chat
        </Link>
      </nav>
    </main>
  );
}
