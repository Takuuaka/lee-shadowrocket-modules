// 本地行为测试：node tests/test-scripts.js
// 模拟 Shadowrocket 的 $request/$response/$argument/$done，验证 fail-open 与参数化开关。
const fs = require("fs"), vm = require("vm"), path = require("path");
const root = path.join(__dirname, "..");
let pass = 0, fail = 0;
function run(file, globals) {
  let result = "__no_done__";
  const ctx = { ...globals, URL, console, $done: (v) => { result = v; } };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(root, "scripts", file), "utf8"), ctx);
  return result;
}
function eq(name, got, want) {
  const g = JSON.stringify(got), w = JSON.stringify(want);
  if (g === w) { pass++; console.log("PASS", name); }
  else { fail++; console.log("FAIL", name, "got", g, "want", w); }
}
// Param-Clean
eq("youtube 清 utm+si",
  run("param-clean.js", { $request: { method: "GET", url: "https://www.youtube.com/watch?v=abc&utm_source=x&si=tok" } }),
  { url: "https://www.youtube.com/watch?v=abc" });
eq("含签名参数整条放弃",
  run("param-clean.js", { $request: { method: "GET", url: "https://www.youtube.com/watch?v=abc&signature=s&utm_source=x" } }), {});
eq("sites 关 youtube 后 si 保留、utm 仍清",
  run("param-clean.js", { $argument: "sites=x", $request: { method: "GET", url: "https://www.youtube.com/watch?v=abc&si=tok&utm_source=x" } }),
  { url: "https://www.youtube.com/watch?v=abc&si=tok" });
eq("POST 不改",
  run("param-clean.js", { $request: { method: "POST", url: "https://x.com/a?utm_source=x" } }), {});
// Reddit
const feed = JSON.stringify({ data: { edges: [
  { node: { __typename: "Post", id: "1" }, cursor: "c1" },
  { node: { __typename: "AdPost", adPayload: {} }, cursor: "c2" },
] } });
const cleaned = run("reddit-feed-clean.js", { $response: { body: feed } });
eq("reddit 删广告保 cursor",
  JSON.parse(cleaned.body).data.edges.map(e => e.cursor), ["c1"]);
eq("reddit mode=off 直通",
  run("reddit-feed-clean.js", { $argument: "mode=off", $response: { body: feed } }), {});
eq("reddit 坏 JSON fail-open",
  run("reddit-feed-clean.js", { $response: { body: "not-json" } }), {});
console.log(`\n${pass} pass, ${fail} fail`);
process.exit(fail ? 1 : 0);
