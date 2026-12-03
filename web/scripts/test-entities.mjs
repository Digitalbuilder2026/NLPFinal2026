// Runs the shared masking cases against web/src/entities.js with plain node. Exit code 1 on failure.
// Usage: node web/scripts/test-entities.mjs
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { deepStrictEqual } from "node:assert";
import { findEntities, mask, unmask } from "../src/entities.js";

const casesPath = fileURLToPath(new URL("../../scripts/mt/masking_cases.json", import.meta.url));
const cases = JSON.parse(readFileSync(casesPath, "utf-8"));
let failed = 0;
let total = 0;

function check(name, fn) {
  total += 1;
  try {
    fn();
  } catch (err) {
    failed += 1;
    console.error(`FAIL ${name}\n  ${String(err.message).split("\n").join("\n  ")}`);
  }
}

for (const c of cases.mask_cases) {
  check(`mask: ${c.name}`, () => {
    const { masked, mapping } = mask(c.text, cases.entries);
    deepStrictEqual(masked, c.masked);
    deepStrictEqual(findEntities(c.text, cases.entries), c.entities);
    deepStrictEqual(mapping.map((m) => m.text), c.entities.filter((e) => e.mask).map((e) => e.text));
    deepStrictEqual(mapping.map((m) => m.placeholder), mapping.map((_, i) => `XENT${i}X`));
  });
}
for (const c of cases.unmask_cases) {
  check(`unmask: ${c.name}`, () => {
    const r = unmask(c.text, c.mapping);
    deepStrictEqual(r.text, c.expected);
    deepStrictEqual(r.ok, c.ok);
    deepStrictEqual(r.missing, c.missing);
    deepStrictEqual(r.duplicated, c.duplicated);
  });
}

console.log(`${total - failed}/${total} entity-masking cases passed`);
process.exit(failed ? 1 : 0);
