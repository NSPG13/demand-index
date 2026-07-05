import { z } from "zod";

export const EntityTypeSchema = z.enum(["task", "workflow", "role", "problem"]);
export type EntityType = z.infer<typeof EntityTypeSchema>;

export const NormalizedJobPostingSchema = z.object({
  source: z.string(),
  externalId: z.string(),
  contentHash: z.string(),
  title: z.string(),
  description: z.string().optional(),
  companyName: z.string().optional(),
  location: z.string().optional(),
  countryCode: z.string().optional(),
  remoteType: z.enum(["remote", "hybrid", "onsite", "unknown"]).default("unknown"),
  employmentType: z.enum(["full_time", "part_time", "contract", "temporary", "unknown"]).default("unknown"),
  salaryMin: z.number().optional(),
  salaryMax: z.number().optional(),
  salaryCurrency: z.string().default("USD"),
  salaryPeriod: z.enum(["annual", "hourly", "monthly"]).default("annual"),
  postedAt: z.string().datetime().optional(),
  rawPayload: z.record(z.unknown()).optional(),
});
export type NormalizedJobPosting = z.infer<typeof NormalizedJobPostingSchema>;

export const ExtractedTaskSchema = z.object({
  name: z.string(),
  slug: z.string(),
  relevanceScore: z.number().min(0).max(1),
});
export type ExtractedTask = z.infer<typeof ExtractedTaskSchema>;

export const ExtractionResultSchema = z.object({
  tasks: z.array(ExtractedTaskSchema).min(1).max(15),
  seniority: z.enum(["intern", "junior", "mid", "senior", "lead", "executive", "unknown"]).default("unknown"),
  skills: z.array(z.string()).default([]),
  roleTitle: z.string().optional(),
  problemTags: z.array(z.string()).default([]),
});
export type ExtractionResult = z.infer<typeof ExtractionResultSchema>;

export const MarketCapResponseSchema = z.object({
  entityType: EntityTypeSchema,
  slug: z.string(),
  name: z.string().optional(),
  marketCapUsd: z.number(),
  compositeScore: z.number(),
  demandScore: z.number(),
  velocity: z.number(),
  postingCount30d: z.number(),
  methodologyVersion: z.string(),
  sources: z.array(z.string()),
  updatedAt: z.string().datetime(),
});
export type MarketCapResponse = z.infer<typeof MarketCapResponseSchema>;

export const SearchResultSchema = z.object({
  entityType: EntityTypeSchema,
  slug: z.string(),
  name: z.string(),
  compositeScore: z.number(),
  marketCapUsd: z.number(),
});
export type SearchResult = z.infer<typeof SearchResultSchema>;

export const TopMoverSchema = z.object({
  entityType: EntityTypeSchema,
  slug: z.string(),
  name: z.string(),
  deltaCompositeScore: z.number(),
  currentCompositeScore: z.number(),
  previousCompositeScore: z.number(),
});
export type TopMover = z.infer<typeof TopMoverSchema>;

export const MethodologySchema = z.object({
  version: z.string(),
  description: z.string(),
  formula: z.object({
    postingValue: z.string(),
    taskMarketCap: z.string(),
    compositeScore: z.string(),
    rollUp: z.string(),
  }),
  windowDays: z.number(),
});
export type Methodology = z.infer<typeof MethodologySchema>;

export const METHODOLOGY_V1: Methodology = {
  version: "v1",
  description:
    "Market cap estimates aggregate imputed annual compensation from job postings linked to each entity, weighted by freshness and demand signals.",
  formula: {
    postingValue: "annual_salary_mid ?? imputed_salary(task, geo, seniority)",
    taskMarketCap: "SUM(posting_value * task_relevance_score * posting_weight)",
    compositeScore:
      "normalize(market_cap)*0.5 + normalize(demand_score)*0.3 + normalize(velocity)*0.2",
    rollUp: "workflow = sum(tasks); role = sum(workflows); problem = sum(roles/workflows) + bounties",
  },
  windowDays: 30,
};
