# 外部模块审计清单（回原仓审三段）

来源：ShadowStore 检索 → 原仓固定 commit → 逐段审 → 抽子集自写。任何一段红线命中即整模块放弃，只学手法。

## [General]
- [ ] 是否改 dns-server / hijack-dns / skip-proxy 等全局项？（改 = 悄悄绕开 SmartDNS，红线）
- [ ] 是否改 udp-policy、block-quic 等与现网冲突项？

## [MITM]
- [ ] hostname 清单逐个列出：精确还是通配？含金融/支付/工作/邮箱？
- [ ] 是否 %APPEND%？排除项 `-域名` 是否合理？
- [ ] 解密面与去广告收益是否成比例？

## [Script] / [URL Rewrite] / [Body Rewrite]
- [ ] script-path 远程还是本地？远程域名是谁、是否固定 commit？
- [ ] 脚本是否发网络请求、读 Cookie、写持久存储、带登录态外发？
- [ ] 是否改会员/付费/配额等状态字段？（红线）
- [ ] fail-open 还是 fail-closed？解析失败会不会白屏卡启动？
- [ ] 能否用 jq Body Rewrite 替代 JS？能 URL Rewrite 就不改响应体。

## [Rule]
- [ ] 误杀面：getui/推送、崩溃上报、风控指纹、深链归因、共用域名（graph.* 类）是否整域拦？
- [ ] KEYWORD 占比？与 JARVIS-AdBlock 35 万是否重复叠表？
- [ ] 回退迫使类（HTTPDNS/网关/UDP443）回退失败时 App 是否可用？

## 结论三选一
- 学手法自写（默认）：思想重写 + 参数化 + 本地脚本 + 测试后进仓。
- 只收藏索引：样本留链接，不进仓。
- 排除：红线类（付费绕过/Cookie/Token/直播源/整包合集）。
