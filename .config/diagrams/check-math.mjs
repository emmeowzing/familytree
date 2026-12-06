/** Validate GitHub-style math through parsed Markdown without evaluating code. */
import { readFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import process from "node:process";
import { unified } from "unified";
import remarkParse from "remark-parse";
import remarkMath from "remark-math";
import remarkGfm from "remark-gfm";
import katex from "katex";

const debug = process.argv.includes("--debug");
const requested = process.argv.slice(2).filter((argument) => argument !== "--debug");
const files = requested.length ? requested : execFileSync("git", ["ls-files", "-z", "--cached", "--others", "--exclude-standard"], { encoding: "utf8" }).split("\0").filter((name) => name.endsWith(".md"));
const parser = unified().use(remarkParse).use(remarkGfm).use(remarkMath);
let expressions = 0;
let failures = 0;
console.error("INFO Checking Markdown math syntax");

/** Visit parsed children; fenced and inline code are intentionally opaque. */
function visit(node, file) {
    if (node.type === "math" || node.type === "inlineMath" || (node.type === "code" && node.lang === "math")) {
        expressions += 1;
        if (debug) console.error(`DEBUG Math expression in ${file}:${node.position.start.line}`);
        try {
            katex.renderToString(node.value, { throwOnError: true, strict: "error", displayMode: node.type === "math", trust: false });
        } catch {
            failures += 1;
            console.error(`ERROR Invalid math in ${file}:${node.position.start.line}`);
        }
    }
    for (const child of node.children ?? []) {
        visit(child, file);
    }
}

for (const file of [...new Set(files)].sort()) {
    const source = await readFile(file, "utf8");
    const tree = parser.parse(source);
    for (const node of tree.children) {
        if (node.type === "math") {
            const block = source.slice(node.position.start.offset, node.position.end.offset);
            const lines = block.trimEnd().split("\n");
            const opening = lines[0].match(/^[ \t]*(\${2,})/);
            const closing = lines.at(-1).trim();
            if (lines.length < 2 || !opening || !/^\${2,}$/.test(closing) || closing.length < opening[1].length) {
                failures += 1;
                console.error(`ERROR Unclosed math delimiter in ${file}:${node.position.start.line}`);
            }
        }
    }
    visit(tree, file);
    if (debug) console.error(`DEBUG Checked ${file}`);
}
console.error(`INFO Markdown math completed: ${files.length} files, ${expressions} expressions, ${failures} failures`);
process.exitCode = failures ? 1 : 0;
