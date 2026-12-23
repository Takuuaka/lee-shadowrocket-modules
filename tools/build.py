#!/usr/bin/env python3
"""Lee 自用模块仓库构建工具（本地骨架版，不推送、不改现网）。

职责：
1. 由 rules/whitelist.txt（单一数据源）生成 modules/00-Lee-Whitelist.sgmodule
   与 dist/smartdns-whitelist.txt（纯域名清单，SmartDNS 侧语法部署前在盒子上核对）。
2. 校验全部模块：头部元数据、禁 [General]、禁 hostname=* / 通配 MitM、
   禁远程 script-path、脚本禁网络 API 与 Cookie 读取。
3. 校验 Tracker-Guard 内嵌种子表与 rules/*.list 一致（防手抄漂移）。
4. 生成 dist/ 发布副本 + manifest.json（sha256/版本/MitM 主机）。
5. last-good / 缩水护栏：新 dist 规则总数 < 上次 manifest 的 90% 时拒绝覆盖并报错。
用法：python3 tools/build.py [--check-only]
"""
import hashlib, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD, RULES, SCRIPTS, DIST = ROOT/"modules", ROOT/"rules", ROOT/"scripts", ROOT/"dist"
errors = []

def err(m): errors.append(m)

def parse_whitelist():
    rows = []
    for line in (RULES/"whitelist.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 4 or parts[1] not in ("suffix", "domain"):
            err(f"whitelist 格式错误: {line}"); continue
        rows.append(parts)
    return rows

def gen_whitelist(rows):
    lines = [
        "#!name=Lee-Whitelist",
        "#!desc=最高优先级误杀放行表。必须排在所有去广告模块之前（模块规则先于配置匹配）。本文件由 tools/build.py 从 rules/whitelist.txt 生成，勿手改。",
        "#!author=J.A.R.V.I.S.",
        "#!arguments=policy:DIRECT",
        "#!arguments-desc=policy: 放行策略，默认 DIRECT；如需走代理改 PROXY（全表统一）。",
        "# version: generated (源: rules/whitelist.txt)",
        "# layer: L0 白名单 | mitm: none | risk: low",
        "",
        "[Rule]",
    ]
    for domain, match, date, reason in rows:
        kind = "DOMAIN-SUFFIX" if match == "suffix" else "DOMAIN"
        lines.append(f"# {date} {reason}")
        lines.append(f"{kind},{domain},{{{{{{policy}}}}}}")
    (MOD/"00-Lee-Whitelist.sgmodule").write_text("\n".join(lines) + "\n")
    DIST.mkdir(exist_ok=True)
    (DIST/"smartdns-whitelist.txt").write_text(
        "# SmartDNS 侧白名单域名清单（与 Shadowrocket 侧同源生成，防双层漏改）\n"
        "# 部署前在 Malibu 上核对 override 语法后逐条写入，勿整表盲贴。\n"
        + "\n".join(r[0] for r in rows) + "\n")

def validate_module(path):
    text = path.read_text()
    for meta in ("#!name=", "#!desc=", "#!author="):
        if meta not in text: err(f"{path.name}: 缺 {meta}")
    if "# version:" not in text: err(f"{path.name}: 缺 version 注释")
    if re.search(r"^\[General\]", text, re.M): err(f"{path.name}: 禁止 [General]（防悄悄改 DNS）")
    for m in re.finditer(r"^hostname\s*=\s*(.+)$", text, re.M):
        hosts = m.group(1).replace("%APPEND%", "").replace("%INSERT%", "")
        for h in [x.strip() for x in hosts.split(",") if x.strip()]:
            if h == "*" or h.startswith("*.") or h.startswith("-*."):
                err(f"{path.name}: MitM 通配主机禁止: {h}")
    for m in re.finditer(r"script-path=([^,\s]+)", text):
        if m.group(1).startswith("http"):
            err(f"{path.name}: 禁止远程 script-path: {m.group(1)}")
    # arguments 声明与占位符对应
    decl = re.search(r"^#!arguments=(.+)$", text, re.M)
    declared = set()
    if decl:
        declared = {kv.split(":")[0].strip() for kv in decl.group(1).split(",")}
    used = set(re.findall(r"\{\{\{(\w+)\}\}\}", text))
    if used - declared: err(f"{path.name}: 占位符未声明: {used-declared}")
    if declared - used: err(f"{path.name}: 参数声明未使用: {declared-used}")
    return text

def validate_scripts():
    banned = [r"\$httpClient", r"\bfetch\s*\(", r"XMLHttpRequest", r"Cookie", r"\$persistentStore\.write"]
    for p in SCRIPTS.glob("*.js"):
        text = p.read_text()
        for pat in banned:
            if re.search(pat, text): err(f"{p.name}: 禁止模式 {pat}（零外发/不抓 Cookie）")
        if "$done" not in text: err(f"{p.name}: 缺 $done（fail-open 出口）")

def check_seed_sync(tracker_text):
    for listname in ("httpdns.list", "tier1-sdk.list"):
        for line in (RULES/listname).read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and line not in tracker_text:
                err(f"Tracker-Guard 与 rules/{listname} 漂移，缺: {line}")

def rule_count():
    n = 0
    for p in MOD.glob("*.sgmodule"):
        n += len(re.findall(r"^(DOMAIN|DOMAIN-SUFFIX|DOMAIN-KEYWORD|RULE-SET),", p.read_text(), re.M))
    return n

def main():
    check_only = "--check-only" in sys.argv
    rows = parse_whitelist()
    if not check_only: gen_whitelist(rows)
    texts = {p.name: validate_module(p) for p in sorted(MOD.glob("*.sgmodule"))}
    validate_scripts()
    if "10-Lee-Tracker-Guard.sgmodule" in texts:
        check_seed_sync(texts["10-Lee-Tracker-Guard.sgmodule"])
    if errors:
        print("校验失败："); [print(" -", e) for e in errors]; sys.exit(1)
    count = rule_count()
    manifest_path = DIST/"manifest.json"
    if manifest_path.exists():
        prev = json.loads(manifest_path.read_text())
        if count < prev.get("rule_count", 0) * 0.9:
            print(f"缩水护栏触发：规则 {prev['rule_count']} -> {count}（<90%），拒绝覆盖 dist，last-good 保留。")
            sys.exit(2)
    if check_only:
        print(f"校验通过：{len(texts)} 模块，规则 {count} 条，白名单 {len(rows)} 条。"); return
    DIST.mkdir(exist_ok=True)
    manifest = {"rule_count": count, "modules": {}}
    RAW = "https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/scripts/"
    for p in sorted(MOD.glob("*.sgmodule")):
        text = p.read_text()
        # dist 订阅版：script-path 改同仓 raw 链接（public 拉取，源模块保持本地路径）
        dist_text = re.sub(r"script-path=Scripts/", "script-path=" + RAW, text)
        (DIST/p.name).write_text(dist_text)
        ver = re.search(r"# version: (\S+)", text)
        hosts = re.findall(r"^hostname\s*=\s*%APPEND%\s*(.+)$", text, re.M)
        manifest["modules"][p.name] = {
            "version": ver.group(1) if ver else "?",
            "sha256": hashlib.sha256(dist_text.encode()).hexdigest(),
            "mitm_hosts": [h.strip() for h in hosts[0].split(",")] if hosts else [],
        }
    for p in sorted(SCRIPTS.glob("*.js")):
        shutil.copy(p, DIST/p.name)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"构建完成：{len(texts)} 模块，规则 {count} 条，白名单 {len(rows)} 条 -> dist/ + manifest.json")

if __name__ == "__main__":
    main()
