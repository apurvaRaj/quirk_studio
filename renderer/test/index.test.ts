import { strict as assert } from "node:assert";
import { test } from "node:test";

import { NODE_MAJOR, RUNTIME_VERSION } from "../src/index.js";

test("runs on the pinned Node major", () => {
  assert.equal(Number(process.versions.node.split(".")[0]), NODE_MAJOR);
});

test("runtime version is semver", () => {
  assert.match(RUNTIME_VERSION, /^\d+\.\d+\.\d+$/);
});
