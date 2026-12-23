# 变更日志

版本规则：模块各自语义化版本写在文件头 `# version:`；仓库发布打 tag `vYYYY.MM.DD`（托管后），dist/manifest.json 记录每模块版本与 sha256。

## 2026-12-23 融合版 All-in-One
- 新增 `dist/Lee-All-in-One.sgmodule`：18 模块融合单链接订阅，build.py 从分模块单一数据源生成（参数命名空间化、master jq 总开关、白名单最前、MitM 30 主机去重合并）。分模块版保留不删，二选一勿同时启用。
- tests/test-fusion.py：融合版规则/hostname/各段与分模块并集一致性校验。

## 2026-12-23 逐 App 模块 v0.1.0（40–170）
- 新增 14 个自写模块：高德/小红书/携程/墨迹/B站纯去广告/贝壳/航旅纵横开屏/两步路/马蜂窝/掌阅/QQ音乐Rule-only/美团/滴滴精简/去哪儿。全部样本回原仓审计后思想重写，纯 jq/Map Local/Rule，零远程脚本。
- 不加：YouTubeNoAds（付费解锁+外发 Worker+通配 MitM）、抖音 MitM 版（pinning fail-closed）、航旅深度精简。
- tests/test-jq.py 新增 jq 行为测试。

## 2026-12-23 骨架 v0.2.0
- 仓库骨架建立：modules/scripts/rules/docs/tools/tests/dist。
- 4 模板参数化升级：Whitelist policy、Tracker-Guard 双策略、Param-Clean sites 站点组、Reddit mode 开关。
- 白名单改单一数据源 rules/whitelist.txt，构建生成 Shadowrocket 模块 + SmartDNS 清单，防双层漏改。
- tools/build.py：元数据/[General]/MitM 通配/远程脚本/脚本 API 校验，种子表一致性，manifest，90% 缩水护栏。
- tests/test-scripts.js：7 项行为测试（清理、签名放弃、站点开关、POST 不改、删广告保 cursor、mode=off、坏 JSON fail-open）全过。
