# 供应链与安全规范

## 脚本
- 只用本仓 scripts/ 本地文件，固定版本随模块一起发布；禁止远程 script-path（构建校验拦截 http 开头）。
- 零外发：禁 $httpClient/fetch/XMLHttpRequest；禁读 Cookie；禁写持久存储（构建校验）。
- fail-open：任何异常 $done({}) 原样放行；解析失败不改响应；分页 cursor/签名/OAuth 参数不动。
- 带登录态的接口（Reddit 等）脚本永不远程订阅。

## MitM
- hostname 精确清单，永不 `*`、永不 `*.` 通配（构建校验）；`%APPEND%` 追加不覆盖。
- 金融/支付/工作/邮箱域名永不纳入；新 App 只加其广告接口主机，不加主站全域（除非样本证明必须且 Lee 确认）。
- 排除解密用 `-域名` + `%APPEND%`，证书模块放模块列表最下方、本地自建，ca-p12 与密码永不进仓、永不做模块参数。
- 开 MitM 前先问：这个 App 的广告收益值不值解密面？无 MitM 方案（L0/L2）永远先上。

## 禁止类（整类不进仓）
绕过付费/会员解锁/本地状态改写、Cookie 捕获与签到、Token/凭证注入、直播源、改登录方式、Script-Hub/BoxJs 类远程脚本执行前置件、懒人配置整套替换、合集整包订阅。

## 外部样本使用
- ShadowStore/First 只当索引：检索到样本后回原仓，固定 commit 审计 [General]/[MITM]/[Script] 三段（见 AUDIT-CHECKLIST.md）。
- 上游多无许可证：只学手法、思想重写，不整段复制；自写后按本仓规范加参数化与测试。
- 一键安装链接不用；远程订阅模块不用（随上游 main 静默更新无哈希）。

## 变更审计流程
1. 改动先进本地骨架，跑 `python3 tools/build.py` + `node tests/test-scripts.js`。
2. 新模块/新主机：README 索引表登记 MitM 主机与风险，CHANGELOG 记版本。
3. 启用纪律：逐个模块启用、观察一周；冷启动/登录/支付/深链逐项过；日志核 REJECT 是否含正常业务域名。
4. 误杀处理：先定位命中规则，再加白名单（单一数据源）置于拦截之前，不删整套模块。
5. 回滚：dist/manifest.json 对照 sha256；缩水护栏触发即停发布查上游。
