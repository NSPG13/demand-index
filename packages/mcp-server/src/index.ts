#!/usr/bin/env node
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { METHODOLOGY_V1 } from "@demand-index/schema";

const WORKER_API_URL = process.env.WORKER_API_URL ?? "http://localhost:8000";

async function fetchWorker<T>(path: string): Promise<T> {
  const response = await fetch(`${WORKER_API_URL}${path}`);
  if (!response.ok) {
    throw new Error(`Worker API error: ${response.status} ${path}`);
  }
  return response.json() as Promise<T>;
}

const server = new McpServer({
  name: "demand-index",
  version: "0.1.0",
});

server.tool(
  "search_demand_entities",
  "Search tasks, workflows, roles, and problems by keyword",
  {
    q: z.string().min(2),
    limit: z.number().int().min(1).max(100).optional(),
  },
  async ({ q, limit = 20 }) => {
    const data = await fetchWorker<{ query: string; results: unknown[] }>(
      `/v1/search?q=${encodeURIComponent(q)}&limit=${limit}`,
    );
    return {
      content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
    };
  },
);

server.tool(
  "get_market_cap",
  "Get market cap snapshot for a task, workflow, role, or problem",
  {
    entityType: z.enum(["task", "workflow", "role", "problem"]),
    slug: z.string(),
  },
  async ({ entityType, slug }) => {
    const data = await fetchWorker<unknown>(`/v1/${entityType}s/${slug}/marketcap`);
    return {
      content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
    };
  },
);

server.tool(
  "list_top_entities",
  "List top entities by composite market cap score",
  {
    entityType: z.enum(["task", "workflow", "role", "problem"]),
    limit: z.number().int().min(1).max(200).optional(),
  },
  async ({ entityType, limit = 50 }) => {
    const data = await fetchWorker<unknown>(`/v1/${entityType}s?limit=${limit}`);
    return {
      content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
    };
  },
);

server.tool("explain_methodology", "Explain the market cap scoring methodology", {}, async () => {
  try {
    const live = await fetchWorker<unknown>("/v1/methodology");
    return { content: [{ type: "text", text: JSON.stringify(live, null, 2) }] };
  } catch {
    return { content: [{ type: "text", text: JSON.stringify(METHODOLOGY_V1, null, 2) }] };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
