// version: 0.2.0 | Lee-Reddit-Feed-Clean: 删 GraphQL 广告节点。零网络、fail-open、保留 cursor。
// 判定依据服务端显式字段：adPayload / AdPost / AdMetadataCell / isCreatedFromAdsUi。
function isAd(node) {
  if (!node || typeof node !== "object") return false;
  if (node.adPayload) return true;
  if (node.__typename === "AdPost") return true;
  if (node.isCreatedFromAdsUi === true) return true;
  const cells = node.cells || node.adMetadataCells;
  if (Array.isArray(cells) && cells.some(c => c && c.__typename === "AdMetadataCell")) return true;
  return false;
}
function walk(obj) {
  if (Array.isArray(obj)) {
    for (let i = obj.length - 1; i >= 0; i--) {
      const item = obj[i];
      const node = item && (item.node || item);
      if (isAd(node)) obj.splice(i, 1); else walk(item);
    }
  } else if (obj && typeof obj === "object") {
    if (Array.isArray(obj.adPosts)) obj.adPosts = [];
    for (const k of Object.keys(obj)) {
      if (k === "cursor" || k === "endCursor" || k === "startCursor") continue; // 分页不动
      walk(obj[k]);
    }
  }
}
try {
  if (typeof $argument === "string" && /(^|;)mode=off(;|$)/.test($argument)) { $done({}); }
  else {
  const body = $response.body;
  if (!body) { $done({}); }
  else {
    const json = JSON.parse(body);
    walk(json);
    $done({ body: JSON.stringify(json) });
  }
  }
} catch (e) { $done({}); } // 解析失败原样放行
