-- Seed problem categories for MVP-lite mapping
INSERT INTO problems (slug, name, description, category) VALUES
  ('reduce-customer-churn', 'Reduce customer churn', 'Improve retention for subscription businesses', 'business'),
  ('improve-water-access', 'Improve water access', 'Expand reliable clean water in underserved communities', 'climate'),
  ('automate-data-pipelines', 'Automate data pipelines', 'Build reliable ETL/ELT and analytics infrastructure', 'technology'),
  ('hire-software-engineers', 'Hire software engineers', 'Staff engineering teams to ship product', 'talent'),
  ('improve-cybersecurity-posture', 'Improve cybersecurity posture', 'Reduce breach risk and compliance gaps', 'security'),
  ('optimize-supply-chain', 'Optimize supply chain', 'Reduce cost and latency in logistics networks', 'operations'),
  ('accelerate-clinical-trials', 'Accelerate clinical trials', 'Speed safe drug and treatment validation', 'health'),
  ('decarbonize-energy-grid', 'Decarbonize energy grid', 'Shift generation and storage to low-carbon sources', 'climate'),
  ('improve-education-access', 'Improve education access', 'Expand quality learning in underserved regions', 'education'),
  ('build-ai-agent-infrastructure', 'Build AI agent infrastructure', 'Tooling for autonomous agent coordination', 'technology')
ON CONFLICT (slug) DO NOTHING;
