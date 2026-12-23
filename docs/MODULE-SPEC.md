# 模块规范

## 文件头元数据（每个 .sgmodule 必备，构建校验）

```
#!name=Lee-<Name>                 显示名，Lee- 前缀
#!desc=<一句话用途 + MitM 范围 + 安全声明>
#!author=J.A.R.V.I.S.
#!arguments=<key:default,...>     可开关项；无参数可省
#!arguments-desc=<每参数说明>
# version: x.y.z (YYYY-MM-DD, 变更摘要)
# layer: L0-L5 | mitm: <主机清单或 none> | risk: low/medium/high
```

参数占位符 `{{{key}}}`，声明与使用必须一一对应（构建校验）。参数只用于策略、站点组、mode 开关这类安全值；禁止把证书、Token、密码做成参数。

## 分层与编号

| 层 | 内容 | MitM | 编号段 |
|---|---|---|---|
| L0 | 白名单放行（最高优先） | 无 | 00 |
| L1 | SmartDNS anti-AD（不在本仓，盒子侧） | 无 | — |
| L2 | 客户端域名 REJECT（HTTPDNS 守卫、SDK 兜底） | 无 | 10 |
| L3 | URL/Body Rewrite（jq 优先，逐 App 开屏/弹窗接口） | 精确主机 | 20 起逐 App |
| L4 | Script（信息流混排、参数清理） | 精确主机 | 20/30 现有，逐 App 续编 |
| L5 | Safari Content Blocker（不在本仓） | 无 | — |

启用顺序 = 编号升序。L3 优先于 L4：能 jq Body Rewrite 解决不用 JS，能 URL Rewrite 解决不用改响应体。

## 规则写法纪律

- 域名优先 DOMAIN / DOMAIN-SUFFIX；KEYWORD 误杀最高，新增须注明理由。
- REJECT 家族：域名层 REJECT；App 白屏/重试才用 reject-200/dict/array/img，且精确到接口路径。
- 回退迫使：REJECT HTTPDNS/TCP 网关/UDP443 迫使回退系统 DNS/HTTPS/TCP，逐 App 验证 fail-open（回退失败不能卡启动）。
- 白名单只收实测误杀，逐条日期+原因，进 rules/whitelist.txt 单一数据源，不直接改生成模块。
- 自有域名（evertrail.top 等）永不进拦截表。
