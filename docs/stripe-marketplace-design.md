# Phase 3 — Marketplace Payments Design (Stripe Connect)

> Not implemented in MVP. DB schema reserves hooks for future escrow flows.

## Goals

- Multi-party payouts when a problem is solved (backers, solvers, validators)
- Fiat via Stripe; crypto rails added in Phase 4
- Escrow released only on milestone/KPI verification

## Recommended Stripe architecture

Use **Stripe Connect Accounts v2** with **destination charges**:

- Platform accepts liability (`controller.losses.payments = application`)
- Funds route to connected accounts via `transfer_data.destination`
- Do **not** pass `payment_method_types` — use dynamic payment methods from Dashboard

## Entity hooks (already in schema)

| Table | Column | Purpose |
|-------|--------|---------|
| `problems` | `funding_escrow_id` | Stripe PaymentIntent or future on-chain escrow ref |
| `problems` | `bounty_usd` | Crowdfunded problem bounties |
| `participants` | `stripe_connect_account_id` | Solver/backer payout destination |
| `participants` | `wallet_address` | Web3 access gate (Phase 4) |

## Proposed flow

```mermaid
sequenceDiagram
  participant Backer
  participant Platform
  participant Stripe
  participant Solver

  Backer->>Platform: Fund problem bounty
  Platform->>Stripe: Checkout Session with transfer_data
  Stripe-->>Platform: Payment succeeded webhook
  Platform->>Platform: Escrow hold in DB
  Solver->>Platform: Submit deliverable
  Platform->>Platform: Validator approves KPI
  Platform->>Stripe: Transfer to connected accounts
  Stripe-->>Solver: Payout
```

## Phase 4 crypto overlay

- Fiat: Stripe (primary)
- Stablecoins / BTC: regulated on-ramp (e.g. Coinbase Commerce) before native chain escrow
- Smart contracts (Chainlink/UMA oracles) — separate security audit cycle

## Compliance notes

- KYC/AML for Connect onboarding
- Tax reporting (1099-K / international equivalents)
- Jurisdiction review before enabling crypto escrow
