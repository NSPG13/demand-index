import { Nav } from "@/components/Nav";

export default function ApiDocsPage() {
  const endpoints = [
    "GET /v1/tasks",
    "GET /v1/tasks/{slug}/marketcap",
    "GET /v1/workflows/{slug}/marketcap",
    "GET /v1/roles/{slug}/marketcap",
    "GET /v1/problems/{slug}/marketcap",
    "GET /v1/search?q=...",
    "GET /v1/methodology",
  ];

  return (
    <div className="min-h-screen bg-zinc-50">
      <Nav />
      <main className="mx-auto max-w-3xl px-6 py-10">
        <h1 className="text-3xl font-semibold text-zinc-900">Agent API</h1>
        <p className="mt-4 text-zinc-600">
          REST endpoints are served by the worker at{" "}
          <code className="rounded bg-zinc-200 px-1">WORKER_API_URL</code>. MCP tools mirror
          these in <code className="rounded bg-zinc-200 px-1">packages/mcp-server</code>.
        </p>
        <ul className="mt-8 space-y-2 font-mono text-sm text-zinc-800">
          {endpoints.map((endpoint) => (
            <li key={endpoint} className="rounded-lg border border-zinc-200 bg-white px-4 py-3">
              {endpoint}
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}
