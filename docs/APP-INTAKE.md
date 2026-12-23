# 逐 App 模块接入流程（等 Lee 常用 App 清单）

每个 App 一次只做一个，顺序：无 MitM 先行 → jq Rewrite → 本地 JS。

1. **确认广告形态**：第三方 SDK 域名（L2 可解）/ 第一方开屏接口（L3）/ 信息流混排（L4）。先看 Shadowrocket 日志与 DNS 日志定位，不猜。
2. **找样本**：ShadowStore 检索该 App → 回原仓固定 commit → 按 AUDIT-CHECKLIST 审三段。
3. **抽子集自写**：只取广告接口主机与过滤逻辑，思想重写；参数化开关（开屏/弹窗/信息流分开）；MitM 主机最小化。
4. **本地验证**：build.py 校验 + 脚本行为测试（正常/广告/坏数据三组样本）；开屏类注意缓存素材需清一次 App 缓存。
5. **试点一周**：单独启用，冷启动/登录/支付/深链/推送逐项过；误杀进白名单单一数据源。
6. **登记**：README 索引 + CHANGELOG + 版本号；证书固定 App 无解，不做 pinning 绕过，记录放弃。

## 已定取舍
- **YouTube**：不加（2026-12-23 审计实锤：Maasea/iab0x00 版 PiP/后台/下载无开关解锁、initplayback 外发作者 Cloudflare Worker、*.googlevideo.com 通配 MitM、master 远程脚本；裁剪等于维护 protobuf fork，不做）。
- **X**：暂缓。原生无成熟模块、维护重；Param-Clean 已覆盖 x.com 参数清理，信息流广告先用网页版或接受。
- **Safari**：不用 Shadowrocket MitM 注入做元素隐藏，换 Content Blocker（AdGuard for Safari / Wipr 2 / 1Blocker），与本仓分工。
- **Reddit**：已自写（30 号），试点验证后决定是否长期开 MitM 单主机。
- **抖音**：不加 MitM 版（通配主 API 域、证书固定可能 fail-closed、只拦独立广告接口收益不完整）；域名子集与 JARVIS-AdBlock 比对后只补缺失精确域。
- **待办**：B站二期（api/live 主机、gRPC 不做）；贝壳 feed 黑名单（待抓包 cardType）；墨迹 advertising_goods 精确主机与 fcard/vdo 等域名证实；QQ音乐开屏 MitM 二档（确认开屏仍在再开，免费听兼容）；小红书 rec/so 与 QUIC 规则按设备实测；高德打车/aocs/profile 激进项、info.amap.com 抓包确认；航旅深度精简不做；美团 brand_material/marketing_push 默认关项实测；滴滴 dynamic_conf/feeds 默认关项。
