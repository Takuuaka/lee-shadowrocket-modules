// version: 0.2.0 | Lee-Param-Clean: 限定域名追踪参数清理。零网络、零日志、fail-open。
// 含签名/OAuth 参数整条放弃；ref/tag 联盟参数默认不删（Amazon 归因可能要用）。
const GLOBAL = [/^utm_/, /^mtm_/, /^fbclid$/, /^gclid$/, /^dclid$/, /^gbraid$/, /^wbraid$/,
  /^gad_source$/, /^msclkid$/, /^twclid$/, /^ttclid$/, /^yclid$/, /^li_fat_id$/, /^epik$/,
  /^mc_cid$/, /^mc_eid$/, /^_hsenc$/, /^_hsmi$/, /^__hstc$/, /^mkt_tok$/, /^vero_id$/,
  /^_ga$/, /^_gl$/, /^srsltid$/, /^spm$/, /^_openstat$/];
const SITE = {
  "youtube.com": [/^si$/, /^feature$/], "youtu.be": [/^si$/, /^feature$/],
  "x.com": [/^s$/, /^t$/], "instagram.com": [/^igsh/, /^igshid$/],
  "open.spotify.com": [/^si$/]
};
// $argument 形如 sites=youtube+x（模块参数化）；缺省全开。关站即跳过该站专属参数。
const ARG = (typeof $argument === "string") ? $argument : "";
const SITES_ON = (() => { const m = ARG.match(/sites=([a-z+]+)/); return m ? m[1].split("+") : ["youtube","x","instagram","spotify"]; })();
const SITE_GROUP = { "youtube.com":"youtube", "youtu.be":"youtube", "x.com":"x", "instagram.com":"instagram", "open.spotify.com":"spotify" };
const NEVER_TOUCH = [/signature/i, /^sig$/, /^token$/, /^expires$/, /^code$/, /^state$/];
try {
  const req = $request;
  if ((req.method || "GET") !== "GET") { $done({}); }
  else {
    const u = new URL(req.url);
    if (/(auth|checkout|payment|oauth)/i.test(u.pathname)) { $done({}); }
    else {
      const keys = [...u.searchParams.keys()];
      if (keys.some(k => NEVER_TOUCH.some(r => r.test(k)))) { $done({}); }
      else {
        const host = u.hostname.replace(/^www\./, "");
        const pats = GLOBAL.concat(SITES_ON.includes(SITE_GROUP[host]) ? (SITE[host] || []) : []);
        let changed = false;
        for (const k of keys) if (pats.some(r => r.test(k))) { u.searchParams.delete(k); changed = true; }
        $done(changed ? { url: u.toString() } : {});
      }
    }
  }
} catch (e) { $done({}); }
