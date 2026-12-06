/** Exercise actual parser/KaTeX integration with temporary synthetic documents. */
import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import process from "node:process";

const samples = [
    ["inline and display math", "Text $x^2$ here.\n\n$$\n\\frac{1}{2}\n$$\n", 0],
    ["literal code and currency", "Costs $150.\n\n```text\n$$\\notMath\n```\n", 0],
    ["unclosed display delimiter", "$$\nx + 1\n", 1],
    ["invalid math command", "Text $\\commandDoesNotExist{x}$ here.\n", 1],
    ["GitHub tables keep currency cells separate", "| Item | Cost |\n| --- | --- |\n| A | $50 |\n| B | $60 |\n", 0],
    ["GitHub math fence", "```math\n\\commandDoesNotExist{x}\n```\n", 1],
];

for (const [name, content, status] of samples) {
    test(name, () => {
        const folder = mkdtempSync(join(tmpdir(), "kinship-math-"));
        try {
            const file = join(folder, "README.md");
            writeFileSync(file, content);
            const result = spawnSync(process.execPath, [".config/diagrams/check-math.mjs", file], { encoding: "utf8" });
            assert.equal(result.status, status, result.stderr);
        } finally {
            rmSync(folder, { recursive: true, force: true });
        }
    });
}
