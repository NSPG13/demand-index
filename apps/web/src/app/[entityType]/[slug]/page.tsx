import Link from "next/link";
import { Nav } from "@/components/Nav";
import { MarketCapResponse, fetchWorker, formatScore, formatUsd } from "@/lib/api";

type Props = {
    params: Promise<{ entityType: string; slug: string }>;
};

export default async function EntityDetailPage({ params }: Props) {
    const { entityType, slug } = await params;
    const allowedTypes = new Set(["task", "workflow", "role", "problem"]);
    let data: MarketCapResponse | null = null;

    if (allowedTypes.has(entityType)) {
        try {
            data = await fetchWorker<MarketCapResponse>(`/v1/${entityType}s/${slug}/marketcap`);
            console.log("Page data received:", JSON.stringify(data, null, 2));
        } catch {
            data = null;
        }
    }

    const title = entityType === "role" ? "Role" : entityType === "workflow" ? "Workflow" : entityType === "problem" ? "Problem" : "Task";

    return (
        <div className="min-h-screen bg-zinc-50">
            <Nav />
            <main className="mx-auto max-w-4xl px-6 py-10">
                {!data ? (
                    <div className="rounded-xl border border-zinc-200 bg-white p-8 text-sm text-zinc-600">
                        <p>{title} not found or no market cap data yet.</p>
                    </div>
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
                            <Metric label="Median salary (per posting)" value={data.medianSalaryUsd ? formatUsd(data.medianSalaryUsd) : "Not available"} />
                            <Metric label="Average salary (per posting)" value={data.averageSalaryUsd ? formatUsd(data.averageSalaryUsd) : "Not available"} />
                        </div>

                        <div className="mt-8 rounded-xl border border-zinc-200 bg-white p-6">
                            <h2 className="font-medium text-zinc-900">Where this value comes from</h2>
                            <p className="mt-3 text-sm text-zinc-600">
                                This market-cap figure is built from recent job postings linked to this {title.toLowerCase()}, weighted by salary, freshness, and relevance.
                            </p>
                            <div className="mt-4 flex flex-wrap gap-2 text-sm text-zinc-600">
                                <span className="rounded-full bg-zinc-100 px-3 py-1">Window: 30 days</span>
                                <span className="rounded-full bg-zinc-100 px-3 py-1">Sources: {(data.sources.length ? data.sources : ["none"]).join(", ")}</span>
                            </div>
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
