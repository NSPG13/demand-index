import Link from "next/link";
import { Nav } from "@/components/Nav";
import { MarketCapResponse, fetchWorker, formatScore, formatUsd } from "@/lib/api";

type Props = {
  params: Promise<{ slug: string }>;
};

export default async function TaskDetailPage({ params }: Props) {
  const { slug } = await params;
  let data: MarketCapResponse | null = null;

  try {
    data = await fetchWorker<MarketCapResponse>(`/v1/tasks/${slug}/marketcap`);
  } catch {
    data = null;
  }

  return (
    <div className="min-h-screen bg-zinc-50">
      <Nav />
      <main className="mx-auto max-w-4xl px-6 py-10">
        {!data ? (
          <p className="text-zinc-600">Task not found or no market cap data yet.</p>
        ) : (
          <>
            <Link href="/" className="text-sm text-zinc-500 hover:text-zinc-800">
              ← Back to demand map
            </Link>
            <h1 className="mt-4 text-3xl font-semibold text-zinc-900">{data.name}</h1>
            <p className="mt-2 text-zinc-600">{data.slug}</p>

            <div className="mt-8 grid gap-4 sm:grid-cols-2">
              <Metric label="Market cap" value={formatUsd(data.marketCapUsd)} />
              <Metric label="Composite score" value={formatScore(data.compositeScore)} />
              <Metric label="Demand score" value={formatScore(data.demandScore)} />
              <Metric label="30d postings" value={String(data.postingCount30d)} />
            </div>

            <div className="mt-8 rounded-xl border border-zinc-200 bg-white p-6">
              <h2 className="font-medium text-zinc-900">Sources</h2>
              <p className="mt-2 text-sm text-zinc-600">
                {(data.sources.length ? data.sources : ["none"]).join(", ")}
              </p>
              <p className="mt-4 text-xs text-zinc-500">
                Methodology {data.methodologyVersion} · Updated {new Date(data.updatedAt).toLocaleString()}
              </p>
            </div>
          </>
        )}
      </main>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-zinc-200 bg-white p-5">
      <p className="text-sm text-zinc-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums text-zinc-900">{value}</p>
    </div>
  );
}
