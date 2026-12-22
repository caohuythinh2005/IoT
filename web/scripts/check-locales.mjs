// Fails when a locale file is missing keys of the fallback locale, has extra keys,
// uses different {placeholders}, or is not registered in languages.json.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const dir = join(dirname(fileURLToPath(import.meta.url)), "../src/i18n");
const config = JSON.parse(readFileSync(join(dir, "languages.json"), "utf8"));
const read = (code) => JSON.parse(readFileSync(join(dir, "locales", `${code}.json`), "utf8"));

function flatten(node, prefix = "", out = new Map()) {
  for (const [key, value] of Object.entries(node)) {
    const path = prefix + key;
    if (typeof value === "string") out.set(path, value);
    else flatten(value, `${path}.`, out);
  }
  return out;
}
const placeholders = (text) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");

const reference = flatten(read(config.fallback));
const files = readdirSync(join(dir, "locales")).filter((f) => f.endsWith(".json")).map((f) => f.slice(0, -5));
const problems = [];
for (const code of files) {
  if (!config.languages.some((l) => l.code === code)) problems.push(`${code}.json is not registered in languages.json`);
}
for (const { code } of config.languages) {
  if (!files.includes(code)) { problems.push(`languages.json lists ${code} but locales/${code}.json is missing`); continue; }
  const messages = flatten(read(code));
  for (const [key, text] of reference) {
    if (!messages.has(key)) problems.push(`${code}: missing ${key}`);
    else if (placeholders(messages.get(key)) !== placeholders(text)) problems.push(`${code}: placeholders differ in ${key}`);
  }
  for (const key of messages.keys()) if (!reference.has(key)) problems.push(`${code}: unknown key ${key}`);
}
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log(`Locales OK: ${config.languages.map((l) => l.code).join(", ")} (${reference.size} keys)`);
