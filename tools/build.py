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
6. 由分模块单一数据源生成融合版 dist/Lee-All-in-One.sgmodule（参数命名空间化防冲突，
   白名单规则最前，hostname 去重合并）；分模块版保留不删，融合版勿手改。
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

# --- 融合版 All-in-One 生成（单一数据源：分模块，勿手改融合产物）---
FUSION_NAME = "Lee-All-in-One.sgmodule"
# 文件名前缀 -> 参数命名空间（防 policy/home/splash 等同名参数冲突）
NAMESPACE = {
    "00": "whitelist", "10": "tracker", "20": "param", "30": "reddit",
    "40": "amap", "50": "xhs", "60": "ctrip", "70": "moji", "80": "bili",
    "90": "beike", "100": "umetrip", "110": "bulu", "120": "mafengwo",
    "130": "ireader", "140": "qqmusic", "150": "meituan", "160": "didi",
    "170": "qunar",
}
SECTION_ORDER = ["Rule", "URL Rewrite", "Map Local", "Body Rewrite", "Script"]

def module_sort_key(p):
    return int(p.name.split("-")[0])

def parse_module(text):
    """返回 (arguments dict, {section: [lines]}, [mitm hosts])，注释行保留在段内。"""
    args, sections, hosts, sec = {}, {}, [], None
    m = re.search(r"^#!arguments=(.+)$", text, re.M)
    if m:
        for kv in m.group(1).split(","):
            k, _, v = kv.partition(":"); args[k.strip()] = v.strip()
    for line in text.splitlines():
        sm = re.match(r"^\[(.+)\]\s*$", line)
        if sm:
            sec = sm.group(1); sections.setdefault(sec, []); continue
        if sec is None:
            continue
        if sec == "MITM":
            hm = re.match(r"^hostname\s*=\s*(.+)$", line)
            if hm:
                raw = hm.group(1).replace("%APPEND%", "").replace("%INSERT%", "")
                hosts += [h.strip() for h in raw.split(",") if h.strip()]
            continue
        sections[sec].append(line)
    # 去掉段首尾空行
    for k in sections:
        while sections[k] and not sections[k][0].strip(): sections[k].pop(0)
        while sections[k] and not sections[k][-1].strip(): sections[k].pop()
    return args, sections, hosts

def build_fusion():
    """合并全部分模块为一个 .sgmodule 文本（dist 订阅版，script-path 同仓 raw）。
    返回 (text, stats)。参数全部命名空间化；master 总开关作用于全部 jq 开关；
    Rule 策略参数与 URL Rewrite/Map Local 无参数化开关，靠模块总启停（见 README）。"""
    RAW = "https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/scripts/"
    all_args = {"master": "true"}
    merged = {s: [] for s in SECTION_ORDER}
    hosts, seen_lines = [], set()
    stats = {"modules": 0, "rules": 0, "hosts": 0, "scripts": 0, "dup_dropped": 0}
    for p in sorted(MOD.glob("*.sgmodule"), key=module_sort_key):
        ns = NAMESPACE.get(p.name.split("-")[0])
        if not ns:
            err(f"融合版：{p.name} 缺参数命名空间映射"); continue
        args, sections, mhosts = parse_module(p.read_text())
        stats["modules"] += 1
        for k, v in args.items():
            all_args[f"{ns}_{k}"] = v
        for sec in SECTION_ORDER:
            lines = sections.get(sec, [])
            if not lines: continue
            merged[sec].append(f"# --- {p.name} ---")
            for line in lines:
                out = line
                for k in args:
                    out = out.replace("{{{%s}}}" % k, "{{{%s_%s}}}" % (ns, k))
                if sec == "Body Rewrite":
                    # master 总开关串联每个 jq 布尔开关：if {{{x}}} -> if {{{master}}} and {{{x}}}
                    out = re.sub(r"\bif (\{\{\{\w+\}\}\})", r"if {{{master}}} and \1", out, count=1)
                if sec == "Script":
                    out = out.replace("script-path=Scripts/", "script-path=" + RAW)
                    if out.strip() and not out.startswith("#"): stats["scripts"] += 1
                key = (sec, out.strip())
                if out.strip() and not out.startswith("#") and key in seen_lines:
                    stats["dup_dropped"] += 1; continue
                seen_lines.add(key)
                merged[sec].append(out)
        for h in mhosts:
            if h not in hosts: hosts.append(h)
    stats["hosts"] = len(hosts)
    stats["rules"] = sum(1 for l in merged["Rule"]
                          if re.match(r"^(DOMAIN|DOMAIN-SUFFIX|DOMAIN-KEYWORD|RULE-SET),", l))
    header = [
        "#!name=Lee-All-in-One",
        "#!desc=18 个自用模块融合版：一个链接订阅全部。白名单规则最前；参数按 App 命名空间化（amap_splash 等），master 总开关控制全部 jq 清理。MitM 主机为全集，解密面比分模块逐个启用大；误杀排障时切回分模块版逐个对照。本文件由 tools/build.py 从分模块生成，勿手改。分模块版保留不删，勿与融合版同时启用（规则重复）。",
        "#!author=J.A.R.V.I.S.",
        "#!arguments=" + ",".join(f"{k}:{v}" for k, v in all_args.items()),
        "#!arguments-desc=master: jq 清理总开关（false=全部 jq 直通，Rule/Rewrite/MapLocal 不受影响，彻底关停用模块开关）；其余参数为各 App 子开关/策略，命名空间前缀见 README，语义同分模块版。",
        "# version: generated (源: modules/*.sgmodule 单一数据源)",
        "# layer: L0-L4 融合 | mitm: 全集主机见 [MITM] | risk: medium",
        "",
    ]
    out = header
    for sec in SECTION_ORDER:
        if not merged[sec]: continue
        out.append(f"[{sec}]"); out += merged[sec]; out.append("")
    out.append("[MITM]")
    out.append("hostname = %APPEND% " + ", ".join(hosts))
    text = "\n".join(out) + "\n"
    # 融合版自校验：无 [General]、参数声明/使用对应、hostname 无通配无重复
    if re.search(r"^\[General\]", text, re.M): err("融合版：禁止 [General]")
    used = set(re.findall(r"\{\{\{(\w+)\}\}\}", text))
    if used - set(all_args): err(f"融合版：占位符未声明 {used - set(all_args)}")
    if set(all_args) - used: err(f"融合版：参数声明未使用 {set(all_args) - used}")
    if len(hosts) != len(set(hosts)): err("融合版：hostname 重复")
    for h in hosts:
        if h == "*" or h.startswith("*."): err(f"融合版：MitM 通配主机禁止 {h}")
    return text, stats, hosts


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
    fusion_text, fstats, fhosts = build_fusion()
    if errors:
        print("校验失败："); [print(" -", e) for e in errors]; sys.exit(1)
    if fstats["rules"] != count:
        print(f"融合版规则数 {fstats['rules']} != 分模块并集 {count}，拒绝构建。"); sys.exit(1)
    if check_only:
        print(f"校验通过：{len(texts)} 模块，规则 {count} 条，白名单 {len(rows)} 条；"
              f"融合版 {fstats['modules']} 模块合并，规则 {fstats['rules']} 条，"
              f"MitM 主机 {fstats['hosts']} 个，脚本 {fstats['scripts']} 个，去重丢弃 {fstats['dup_dropped']} 条。"); return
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
    (DIST/FUSION_NAME).write_text(fusion_text)
    manifest["modules"][FUSION_NAME] = {
        "version": "generated",
        "sha256": hashlib.sha256(fusion_text.encode()).hexdigest(),
        "mitm_hosts": fhosts,
        "fusion_of": fstats["modules"],
    }
    for p in sorted(SCRIPTS.glob("*.js")):
        shutil.copy(p, DIST/p.name)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"构建完成：{len(texts)} 模块，规则 {count} 条，白名单 {len(rows)} 条 -> dist/ + manifest.json；"
          f"融合版 {FUSION_NAME}：规则 {fstats['rules']} 条，MitM 主机 {fstats['hosts']} 个，脚本 {fstats['scripts']} 个。")

if __name__ == "__main__":
    main()
