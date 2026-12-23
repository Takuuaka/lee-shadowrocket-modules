# Lee 自用 Shadowrocket 模块仓库（本地骨架）

记录人：J.A.R.V.I.S. · 建于 2026-12-23 · 状态：public 仓链接订阅版（dist/ 为订阅产物）

定位：只装 Lee 自己审计过的模块。域名大表与分流不在本仓（SmartDNS anti-AD + JARVIS-AdBlock 354k + 34 分类已覆盖），本仓补的是白名单、HTTPDNS 守卫、逐 App 第一方广告与参数清理——小而精、逐个可开关、脚本零外发。

## 模块索引

启用顺序即编号顺序：白名单必须最前（模块规则先于配置匹配）。

| 顺序 | 模块 | 层 | 用途 | MitM 主机 | 风险 | 版本 |
|---|---|---|---|---|---|---|
| 00 | Lee-Whitelist | L0 白名单 | 实测误杀放行，单一数据源生成 | 无 | 低 | generated |
| 10 | Lee-Tracker-Guard | L2 域名 | HTTPDNS 守卫迫使回退系统 DNS + Tier1 SDK 兜底 | 无 | 低-中 | 0.2.0 |
| 20 | Lee-Param-Clean | L4 脚本 | 限定域名清追踪参数（utm/fbclid/si/igsh） | www.youtube.com, youtu.be, x.com, www.instagram.com, open.spotify.com | 中 | 0.2.0 |
| 30 | Lee-Reddit-Feed-Clean | L4 脚本 | 删 Reddit 信息流广告节点，保 cursor | gql-fed.reddit.com | 中 | 0.2.0 |

参数化：每个模块带 `#!arguments` 开关（策略/站点组/mode），改参数不改文件；`mode=off`、策略改 DIRECT 可单项关闭排障。

## 目录

```
modules/   .sgmodule 源文件（00 白名单由工具生成，勿手改）
scripts/   本地 JS（固定版本、零网络、fail-open；禁止远程 script-path）
rules/     whitelist.txt（单一数据源）/ httpdns.list / tier1-sdk.list
docs/      模块规范、安全规范、审计清单、逐 App 接入流程
tools/     build.py（生成+校验+manifest+缩水护栏）
tests/     test-scripts.js（行为测试，node 直接跑）
dist/      构建产物（发布副本 + manifest.json + SmartDNS 白名单清单）
```

## 构建与验证

```bash
python3 tools/build.py            # 生成白名单、校验、产出 dist/ 与 manifest
python3 tools/build.py --check-only
node tests/test-scripts.js        # 脚本行为测试（fail-open/参数开关）
```

护栏：新构建规则总数 < 上次 manifest 的 90% 时拒绝覆盖 dist（last-good 保留）；校验禁 [General]、禁 MitM 通配、禁远程脚本、禁脚本网络/Cookie API、参数声明与占位符必须对应、Tracker-Guard 种子表与 rules/*.list 必须一致。

## 红线（详见 docs/SECURITY.md）

无远程 JS、无 Cookie 捕获、无绕过付费/会员解锁、无 Token 注入；MitM 主机精确清单、永不通配；金融/支付/工作域名永不纳入；证书模块本地自建、永不进仓；外部样本只学手法思想重写（上游多无许可证）。

## 订阅链接（Shadowrocket 配置 → 模块 → + 粘贴）

按编号顺序添加，00 白名单必须最前：

- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/00-Lee-Whitelist.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/10-Lee-Tracker-Guard.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/20-Lee-Param-Clean.sgmodule （MitM 5 主机）
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/30-Lee-Reddit-Feed-Clean.sgmodule （MitM 单主机）

脚本由模块内 script-path 同仓 raw 拉取（scripts/），无第三方远程脚本。版本策略：main 为滚动版，manifest.json 记录 sha256；重大变更打 tag，订阅可把 main 换成 tag 固定版本。

MitM 说明：20/30 需在 Shadowrocket 开 MitM 并信任自建证书；hostname 精确清单、%APPEND% 追加不覆盖；证书永不进仓。

逐 App 模块等常用 App 清单；YouTube/X/Safari 取舍见方案。
