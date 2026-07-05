const fs = require("fs");
const path = require("path");

async function main() {
  const databaseUrl = process.env.DATABASE_URL;
  if (!databaseUrl) {
    console.error("DATABASE_URL is required. Copy .env.example to .env and set it.");
    process.exit(1);
  }

  const { Client } = require("pg");
  const client = new Client({ connectionString: databaseUrl });
  const dbDir = path.join(__dirname, "..", "db");
  const migrations = ["001_schema.sql", "002_seed_problems.sql"];

  try {
    await client.connect();
    for (const file of migrations) {
      const schemaPath = path.join(dbDir, file);
      if (!fs.existsSync(schemaPath)) continue;
      const sql = fs.readFileSync(schemaPath, "utf8");
      await client.query(sql);
      console.log(`Migration applied: db/${file}`);
    }
  } finally {
    await client.end();
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
