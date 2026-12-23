# 变更日志

版本规则：模块各自语义化版本写在文件头 `# version:`；仓库发布打 tag `vYYYY.MM.DD`（托管后），dist/manifest.json 记录每模块版本与 sha256。

## 2026-12-23 骨架 v0.2.0
- 仓库骨架建立：modules/scripts/rules/docs/tools/tests/dist。
- 4 模板参数化升级：Whitelist policy、Tracker-Guard 双策略、Param-Clean sites 站点组、Reddit mode 开关。
- 白名单改单一数据源 rules/whitelist.txt，构建生成 Shadowrocket 模块 + SmartDNS 清单，防双层漏改。
- tools/build.py：元数据/[General]/MitM 通配/远程脚本/脚本 API 校验，种子表一致性，manifest，90% 缩水护栏。
- tests/test-scripts.js：7 项行为测试（清理、签名放弃、站点开关、POST 不改、删广告保 cursor、mode=off、坏 JSON fail-open）全过。
