# Lee 自用 Shadowrocket 模块仓库（本地骨架）

记录人：J.A.R.V.I.S. · 建于 2026-12-23 · 状态：public 仓链接订阅版（dist/ 为订阅产物）

定位：只装 Lee 自己审计过的模块。两种订阅形态：**融合版一个链接**（`dist/Lee-All-in-One.sgmodule`，18 模块合并）或**分模块版 18 个链接**（逐个开关）；二选一，勿同时启用。域名大表与分流不在本仓（SmartDNS anti-AD + JARVIS-AdBlock 354k + 34 分类已覆盖），本仓补的是白名单、HTTPDNS 守卫、逐 App 第一方广告与参数清理——小而精、逐个可开关、脚本零外发。

## 模块索引

启用顺序即编号顺序：白名单必须最前（模块规则先于配置匹配）。

| 顺序 | 模块 | 层 | 用途 | MitM 主机 | 风险 | 版本 |
|---|---|---|---|---|---|---|
| 00 | Lee-Whitelist | L0 白名单 | 实测误杀放行，单一数据源生成 | 无 | 低 | generated |
| 10 | Lee-Tracker-Guard | L2 域名 | HTTPDNS 守卫迫使回退系统 DNS + Tier1 SDK 兜底 | 无 | 低-中 | 0.2.0 |
| 20 | Lee-Param-Clean | L4 脚本 | 限定域名清追踪参数（utm/fbclid/si/igsh） | www.youtube.com, youtu.be, x.com, www.instagram.com, open.spotify.com | 中 | 0.2.0 |
| 30 | Lee-Reddit-Feed-Clean | L4 脚本 | 删 Reddit 信息流广告节点，保 cursor | gql-fed.reddit.com | 中 | 0.2.0 |
| 40 | Lee-Amap-Clean | L3 | 高德开屏/首页/搜索/POI/导航 | m5.amap.com, oss.amap.com, sns.amap.com | 中 | 0.1.0 |
| 50 | Lee-Xiaohongshu-Clean | L3 | 小红书开屏/信息流强广告/弹窗 | edith/www/rec/so.xiaohongshu.com | 中 | 0.1.0 |
| 60 | Lee-Ctrip-Clean | L3 | 携程 tripAds 按 impType 过滤 | m.ctrip.com | 低-中 | 0.1.0 |
| 70 | Lee-Moji-Clean | L2+L3 | 墨迹开屏域名+入口推广区 | mme.api.moji.com | 低-中 | 0.1.0 |
| 80 | Lee-Bilibili-Clean | L3 | B站开屏/信息流/活动（纯去广告一期） | app.bilibili.com | 中 | 0.1.0 |
| 90 | Lee-Beike-Clean | L3 | 贝壳开屏/首页初始化 | apps.api.ke.com | 低 | 0.1.0 |
| 100 | Lee-Umetrip-Splash | L3 | 航旅纵横仅开屏层 | oss/startup/discardrp.umetrip.com | 低 | 0.1.0 |
| 110 | Lee-2bulu-Clean | L3 | 两步路开屏/弹窗/入口ad键（VIP含去广告，启用前确认） | helper.2bulu.com | 低-中 | 0.1.0 |
| 120 | Lee-Mafengwo-Clean | L2+L3 | 马蜂窝广告域/开屏/个人页推广 | mapi.mafengwo.cn | 低-中 | 0.1.0 |
| 130 | Lee-iReader-Clean | L3 | 掌阅三条广告路径 | ih2.ireader.com | 低 | 0.1.0 |
| 140 | Lee-QQMusic-Rules | L2 | QQ音乐专用广告域名（零MitM，免费听改DIRECT） | 无 | 低 | 0.1.0 |
| 150 | Lee-Meituan-Clean | L2+L3 | 美团外卖开屏配置+上报域 | wmapi.meituan.com | 中 | 0.1.0 |
| 160 | Lee-Didi-Clean | L3 | 滴滴活动/配置/营销卡精简版 | res.xiaojukeji.com, conf/common.diditaxi.com.cn | 中 | 0.1.0 |
| 170 | Lee-Qunar-Clean | L3 | 去哪儿开屏 | homefront/qde/client.qunar.com | 低 | 0.1.0 |

参数化：每个模块带 `#!arguments` 开关（策略/站点组/mode），改参数不改文件；`mode=off`、策略改 DIRECT 可单项关闭排障。

## 融合版 vs 分模块版

融合版订阅（一个链接，日常推荐）：

- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/Lee-All-in-One.sgmodule

由 `tools/build.py` 从分模块单一数据源生成（勿手改融合产物）：合并 18 模块的 [Rule]/[URL Rewrite]/[Map Local]/[Body Rewrite]/[Script]，白名单规则最前，MitM hostname 去重合并为全集 30 个主机 `%APPEND%`，参数按 App 命名空间化（`amap_splash`/`xhs_feed`/`whitelist_policy` 等，防同名冲突），`master` 总开关串联全部 jq 清理（`master:false` = jq 全直通；Rule 策略与 Rewrite/Map Local 无参数化开关，彻底关停用模块开关）。脚本 script-path 指向同仓 `scripts/` raw。

| | 融合版 | 分模块版 |
|---|---|---|
| 订阅 | 1 个链接，更新一次到位 | 18 个链接，逐个添加 |
| 开关 | 参数子开关（各 App jq/策略）；整模块一键启停 | 每 App 独立模块开关 |
| MitM 解密面 | 30 主机全集一次全开 | 只开启用模块的主机，可逐个加 |
| 误杀排障 | 难定位到 App，靠关子开关二分 | 关单个模块即对照，定位快 |
| 适用 | 日常稳定使用 | 首次逐个验证、排障、只用其中几个 App |

建议用法：先用分模块版逐个启用验证一周（或至少逐 App 冷启动/登录/下单过一遍），稳定后切融合版日常用；出误杀时关融合版、开分模块逐个对照定位。**融合版与分模块版不要同时启用**（规则与 MitM 重复）。两步路 VIP 含去广告、QQ音乐免费听改 `qqmusic_policy:DIRECT` 等注意事项同分模块版。


## 目录

```
modules/   .sgmodule 源文件（00 白名单由工具生成，勿手改）
scripts/   本地 JS（固定版本、零网络、fail-open；禁止远程 script-path）
rules/     whitelist.txt（单一数据源）/ httpdns.list / tier1-sdk.list
docs/      模块规范、安全规范、审计清单、逐 App 接入流程
tools/     build.py（生成+校验+manifest+缩水护栏）
tests/     test-scripts.js / test-jq.py / test-fusion.py（融合版与分模块并集一致性）
dist/      构建产物（发布副本 + manifest.json + SmartDNS 白名单清单）
```

## 构建与验证

```bash
python3 tools/build.py            # 生成白名单、校验、产出 dist/ 与 manifest
python3 tools/build.py --check-only
node tests/test-scripts.js        # 脚本行为测试（fail-open/参数开关）
python3 tests/test-jq.py          # jq 行为测试（过滤/fail-open，需系统 jq）
python3 tests/test-fusion.py      # 融合版校验（规则/hostname 与分模块并集一致）
```

护栏：新构建规则总数 < 上次 manifest 的 90% 时拒绝覆盖 dist（last-good 保留）；校验禁 [General]、禁 MitM 通配、禁远程脚本、禁脚本网络/Cookie API、参数声明与占位符必须对应、Tracker-Guard 种子表与 rules/*.list 必须一致。

## 红线（详见 docs/SECURITY.md）

无远程 JS、无 Cookie 捕获、无绕过付费/会员解锁、无 Token 注入；MitM 主机精确清单、永不通配；金融/支付/工作域名永不纳入；证书模块本地自建、永不进仓；外部样本只学手法思想重写（上游多无许可证）。

## 分模块订阅链接（Shadowrocket 配置 → 模块 → + 粘贴）

与融合版二选一。按编号顺序添加，00 白名单必须最前：

- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/00-Lee-Whitelist.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/10-Lee-Tracker-Guard.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/20-Lee-Param-Clean.sgmodule （MitM 5 主机）
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/30-Lee-Reddit-Feed-Clean.sgmodule （MitM 单主机）
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/40-Lee-Amap-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/50-Lee-Xiaohongshu-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/60-Lee-Ctrip-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/70-Lee-Moji-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/80-Lee-Bilibili-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/90-Lee-Beike-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/100-Lee-Umetrip-Splash.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/110-Lee-2bulu-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/120-Lee-Mafengwo-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/130-Lee-iReader-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/140-Lee-QQMusic-Rules.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/150-Lee-Meituan-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/160-Lee-Didi-Clean.sgmodule
- https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/dist/170-Lee-Qunar-Clean.sgmodule

脚本由模块内 script-path 同仓 raw 拉取（scripts/），无第三方远程脚本。版本策略：main 为滚动版，manifest.json 记录 sha256；重大变更打 tag，订阅可把 main 换成 tag 固定版本。

MitM 说明：20/30 需在 Shadowrocket 开 MitM 并信任自建证书；hostname 精确清单、%APPEND% 追加不覆盖；证书永不进仓。

逐 App 启用纪律：逐个启用观察，冷启动/登录/下单逐项过；开屏类清一次 App 缓存验证；与现有合集同 App 模块不要叠加——启用自写版后关掉对应合集模块对照。
未加：YouTubeNoAds（PiP/后台/下载无开关解锁+initplayback外发第三方Worker+通配MitM，四红线，不加）；抖音MitM版（通配主API域+证书固定可能fail-closed，不加，域名子集与现有大表比对后再议）；航旅纵横深度精简（protobuf+值机同网关，不做）；B站gRPC/会员/皮肤/空降助手、QQ音乐开屏MitM二档、贝壳feed、墨迹未证实域名等列待办，见 docs/APP-INTAKE.md。
