import { EntityTable } from "@/components/EntityTable";
import { Nav } from "@/components/Nav";
import { EntityListResponse, fetchWorker, IngestionRunsResponse } from "@/lib/api";

async function getEntities(type: string) {
  try {
    return await fetchWorker<EntityListResponse>(`/v1/${type}s?limit=20`);
  } catch {
    return { entityType: type, items: [] };
  }
}

async function getIngestionRuns() {
  try {
    return await fetchWorker<IngestionRunsResponse>("/v1/ingestion-runs?limit=5");
  } catch {
    return { runs: [] };
  }
}

export default async function Home() {
  const [tasks, workflows, roles, ingestionRuns] = await Promise.all([
    getEntities("task"),
    getEntities("workflow"),
    getEntities("role"),
    getIngestionRuns(),
  ]);

  return (
    <div className="min-h-screen bg-zinc-50">
      <Nav />
      <main className="mx-auto max-w-6xl px-6 py-10">
        <section className="mb-10">
          <p className="text-sm font-medium uppercase tracking-wide text-emerald-700">
            Open demand intelligence
          </p>
          <h1 className="mt-2 text-4xl font-semibold tracking-tight text-zinc-900">
            Where is labor demand worth the most?
          </h1>
          <p className="mt-4 max-w-3xl text-lg text-zinc-600">
            Demand Index turns job postings into living market cap scores for tasks, workflows,
            roles, and problems — agent-first and transparent by design.
          </p>
        </section>

        <section className="mb-12">
          <h2 className="mb-4 text-xl font-semibold text-zinc-900">Highest market cap opportunities</h2>
          <EntityTable entityType="task" items={tasks.items} />
        </section>

        <section className="mb-12">
          <h2 className="mb-4 text-xl font-semibold text-zinc-900">Top workflows by market cap</h2>
          <EntityTable entityType="workflow" items={workflows.items} />
        </section>

        <section className="mb-12">
          <h2 className="mb-4 text-xl font-semibold text-zinc-900">Top job roles</h2>
          <EntityTable entityType="role" items={roles.items} />
        </section>

        <section className="mb-12 rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm">
          <h2 className="text-xl font-semibold text-zinc-900">How these market caps are built</h2>
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            <div className="rounded-xl bg-zinc-50 p-4">
              <p className="text-sm font-medium text-zinc-900">Source data</p>
              <p className="mt-2 text-sm text-zinc-600">The score is derived from recent job postings and their linked task relevance.</p>
            </div>
            <div className="rounded-xl bg-zinc-50 p-4">
              <p className="text-sm font-medium text-zinc-900">Time window</p>
              <p className="mt-2 text-sm text-zinc-600">The current view uses the latest 30-day postings and weights fresh signals more heavily.</p>
            </div>
            <div className="rounded-xl bg-zinc-50 p-4">
              <p className="text-sm font-medium text-zinc-900">How to read it</p>
              <p className="mt-2 text-sm text-zinc-600">Higher market cap means bigger inferred annual demand; the score reflects both size and momentum.</p>
            </div>
          </div>
        </section>

        <section>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-xl font-semibold text-zinc-900">Recent ingestion runs</h2>
            <p className="text-sm text-zinc-500">Worker activity and last sync status</p>
          </div>

          <div className="space-y-3">
            {ingestionRuns.runs.length === 0 ? (
              <div className="rounded-lg border border-zinc-200 bg-white p-4 text-sm text-zinc-500">
                No ingestion runs recorded yet.
              </div>
            ) : (
              ingestionRuns.runs.map((run) => (
                <div
                  key={run.id}
                  className="rounded-lg border border-zinc-200 bg-white p-4 shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="font-medium text-zinc-900">{run.connector}</p>
                      <p className="text-sm text-zinc-500">
                        {run.startedAt
                          ? new Date(run.startedAt).toLocaleString()
                          : "Waiting to start"}
                      </p>
                    </div>
                    <span className="rounded-full bg-zinc-100 px-3 py-1 text-sm font-medium text-zinc-700">
                      {run.status}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-4 text-sm text-zinc-600">
                    <span>Fetched: {run.postingsFetched}</span>
                    <span>Inserted: {run.postingsInserted}</span>
                    {run.errorMessage ? <span className="text-rose-600">{run.errorMessage}</span> : null}
                  </div>
                </div>
              ))
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
