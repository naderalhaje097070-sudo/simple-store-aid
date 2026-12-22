/**
 * Compares src/integrations/supabase/types.ts with the types generated from the candidate
 * database, member by member (public schema). Exits 0 only if the difference is exactly the
 * reviewed list in types-known-differences.json: a new difference fails, and so does a listed
 * one that is gone. The members named in EXACT may never be on that list.
 * Only the public schema is compared; the platform's PostgREST version header is not.
 * usage: node tests/release/types-match.cjs GENERATED.ts RECEIPT.json [COMMITTED.ts] [KNOWN.json]
 */
const fs = require("node:fs");
const path = require("node:path");
const ts = require("typescript");

/** Used by the day close and the financial screens: these must match the database exactly. */
const EXACT = [
  "Functions.close_day_for_date",
  "Functions.close_day",
  "Functions.get_tenant_today_estimate",
  "Functions.settle_courier_orders",
  "Functions.update_courier_order_state",
  "Functions.delete_order_with_restore_stock",
  "Tables.day_closes",
  "Tables.orders",
  "Tables.order_items",
  "Tables.payments",
  "Tables.expenses",
  "Tables.products",
  "Views.day_close_profit_report.Row",
];
const name = (node, source) => node.name.getText(source).replace(/^['"]|['"]$/g, "");

/** {"Functions.close_day.Args.p_note?": "string", ...}: every leaf of Database.public. */
function leaves(file) {
  const source = ts.createSourceFile(
    file,
    fs.readFileSync(file, "utf8"),
    ts.ScriptTarget.Latest,
    true,
    ts.ScriptKind.TS,
  );
  if (source.parseDiagnostics.length) throw new Error(`${file} does not parse`);
  const root = source.statements.find(
    (n) => ts.isTypeAliasDeclaration(n) && n.name.text === "Database",
  );
  const schema = root?.type.members?.find((n) => name(n, source) === "public");
  if (!schema) throw new Error(`${file} has no public schema`);
  const out = {};
  const walk = (node, at) => {
    if (!ts.isTypeLiteralNode(node) || node.members.length === 0) {
      out[at] = node
        .getText(source)
        .replace(/[\s;]/g, "")
        .replace(/,([\]}])/g, "$1");
      return;
    }
    for (const member of node.members) {
      const key = ts.isPropertySignature(member)
        ? name(member, source) + (member.questionToken ? "?" : "")
        : member.getText(source).split(":")[0];
      walk(member.type, at ? `${at}.${key}` : key);
    }
  };
  walk(schema.type, "");
  if (Object.keys(out).length < 100) throw new Error(`${file} is not a full type file`);
  return out;
}

function compare(generatedFile, committedFile) {
  const generated = leaves(generatedFile);
  const committed = leaves(committedFile);
  const missing = EXACT.filter(
    (key) => !Object.keys(generated).some((k) => k.startsWith(key + ".")),
  );
  const differences = {};
  for (const key of [...new Set([...Object.keys(generated), ...Object.keys(committed)])].sort())
    if (generated[key] !== committed[key])
      differences[key] = { database: generated[key] ?? null, committed: committed[key] ?? null };
  return { differences, missing, compared: Object.keys(generated).length };
}

if (require.main === module) {
  const [generated, receipt, committed, known] = process.argv.slice(2);
  if (!generated || !receipt) throw new Error("usage: types-match.cjs GENERATED.ts RECEIPT.json");
  const result = compare(generated, committed ?? "src/integrations/supabase/types.ts");
  const list = JSON.parse(
    fs.readFileSync(known ?? path.join(__dirname, "types-known-differences.json"), "utf8"),
  ).differences;
  const same = (a, b) => a && b && a.database === b.database && a.committed === b.committed;
  const keys = Object.keys(result.differences);
  const report = {
    committed_file_identical_to_database: keys.length === 0,
    source_sha: process.env.EXPECTED_SOURCE ?? null,
    members_compared: result.compared,
    known_differences: keys.filter((k) => same(list[k], result.differences[k])).length,
    new_differences: keys.filter((k) => !same(list[k], result.differences[k])),
    stale_known_differences: Object.keys(list).filter((k) => !same(list[k], result.differences[k])),
    exact_members_missing: result.missing,
    exact_members_different: keys.filter((k) => EXACT.some((e) => k.startsWith(e + "."))),
  };
  report.passed =
    !report.new_differences.length &&
    !report.stale_known_differences.length &&
    !report.exact_members_missing.length &&
    !report.exact_members_different.length;
  fs.writeFileSync(receipt, JSON.stringify(report, null, 1) + "\n");
  console.log("TYPES_MATCH " + JSON.stringify(report));
  process.exit(report.passed ? 0 : 1);
}
module.exports = { compare };
