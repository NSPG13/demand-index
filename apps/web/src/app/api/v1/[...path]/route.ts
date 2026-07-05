import { NextRequest, NextResponse } from "next/server";

const WORKER_API_URL = process.env.WORKER_API_URL ?? "http://localhost:8000";

async function proxy(request: NextRequest, path: string) {
  const url = new URL(`${WORKER_API_URL}/v1/${path}`);
  request.nextUrl.searchParams.forEach((value, key) => {
    url.searchParams.set(key, value);
  });

  const response = await fetch(url.toString(), {
    method: request.method,
    headers: { "Content-Type": "application/json" },
    body: request.method === "GET" ? undefined : await request.text(),
  });

  const body = await response.text();
  return new NextResponse(body, {
    status: response.status,
    headers: { "Content-Type": "application/json" },
  });
}

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxy(request, path.join("/"));
}

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxy(request, path.join("/"));
}
