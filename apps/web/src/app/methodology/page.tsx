import { Nav } from "@/components/Nav";
import { fetchWorker } from "@/lib/api";

export default async function MethodologyPage() {
  let methodology = null;
  try {
    methodology = await fetchWorker<{
      version: string;
      description: string;
      formula: Record<string, string>;
      windowDays: number;
    }>("/v1/methodology");
  } catch {
    methodology = null;
  }

  return (
    <div className="min-h-screen bg-zinc-50">
      <Nav />
      <main className="mx-auto max-w-3xl px-6 py-10 prose prose-zinc">
        <h1>Market cap methodology</h1>
        {methodology ? (
          <>
            <p>{methodology.description}</p>
            <h2>Version {methodology.version}</h2>
            <ul>
              {Object.entries(methodology.formula).map(([key, value]) => (
                <li key={key}>
                  <strong>{key}</strong>: <code>{value}</code>
                </li>
              ))}
            </ul>
            <p>Window: {methodology.windowDays} days</p>
          </>
        ) : (
          <p>Start the worker service to load live methodology metadata.</p>
        )}
        <p>
          Full documentation:{" "}
          <a href="https://github.com/your-org/demand-index/blob/main/docs/market-cap-v1.md">
            docs/market-cap-v1.md
          </a>
        </p>
      </main>
    </div>
  );
}
