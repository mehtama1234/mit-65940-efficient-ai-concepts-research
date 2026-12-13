import { build } from "esbuild";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const testsDir = path.join(rootDir, "tests");

function collectTestFiles(dir) {
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  const files = [];
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...collectTestFiles(fullPath));
    } else if (entry.isFile() && entry.name.endsWith(".test.ts")) {
      files.push(fullPath);
    }
  }
  return files.sort();
}

const testFiles = collectTestFiles(testsDir);
if (testFiles.length === 0) {
  console.error("No *.test.ts files found in", testsDir);
  process.exit(1);
}

const outDir = fs.mkdtempSync(path.join(os.tmpdir(), "rooflineos-frontend-tests-"));

try {
  const builtFiles = [];
  for (const testFile of testFiles) {
    const relName = path.relative(testsDir, testFile).replace(/\.ts$/, ".mjs");
    const outFile = path.join(outDir, relName);
    fs.mkdirSync(path.dirname(outFile), { recursive: true });
    await build({
      entryPoints: [testFile],
      outfile: outFile,
      bundle: true,
      format: "esm",
      platform: "node",
      target: "node22",
      packages: "external",
      sourcemap: "inline",
    });
    builtFiles.push(outFile);
  }

  const result = spawnSync(process.execPath, ["--test", ...builtFiles], {
    cwd: rootDir,
    stdio: "inherit",
  });

  if (result.error) {
    console.error(result.error);
    process.exit(1);
  }
  process.exit(result.status ?? 1);
} finally {
  fs.rmSync(outDir, { recursive: true, force: true });
}
