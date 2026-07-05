import Link from "next/link";
import { EntityListItem, formatScore, formatUsd } from "@/lib/api";

type Props = {
  entityType: string;
  items: EntityListItem[];
};

export function EntityTable({ entityType, items }: Props) {
  if (items.length === 0) {
    return (
      <p className="rounded-lg border border-dashed border-zinc-300 px-4 py-8 text-center text-sm text-zinc-500">
        No {entityType} scores yet. Run ingestion to populate data.
      </p>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-zinc-200">
      <table className="min-w-full divide-y divide-zinc-200 text-sm">
        <thead className="bg-zinc-50 text-left text-zinc-600">
          <tr>
            <th className="px-4 py-3 font-medium">Name</th>
            <th className="px-4 py-3 font-medium">Market Cap</th>
            <th className="px-4 py-3 font-medium">Score</th>
            <th className="px-4 py-3 font-medium">Avg Salary</th>
            <th className="px-4 py-3 font-medium">Postings</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-zinc-100 bg-white">
          {items.map((item) => (
            <tr key={item.slug} className="hover:bg-zinc-50">
              <td className="px-4 py-3">
                <Link
                  href={`/${entityType}s/${item.slug}`}
                  className="font-medium text-zinc-900 hover:underline"
                >
                  {item.name}
                </Link>
                <div className="mt-1 text-xs text-zinc-500">
                  Window: {item.window_days ?? 30}d · {item.sources.slice(0, 2).join(", ") || "No source"}
                </div>
              </td>
              <td className="px-4 py-3 tabular-nums">{formatUsd(item.market_cap_usd)}</td>
              <td className="px-4 py-3 tabular-nums">{formatScore(item.composite_score)}</td>
              <td className="px-4 py-3 tabular-nums">
                {item.average_salary_usd ? formatUsd(item.average_salary_usd) : "—"}
              </td>
              <td className="px-4 py-3 tabular-nums">{item.posting_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
