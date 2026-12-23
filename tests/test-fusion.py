#!/usr/bin/env python3
"""融合版校验：dist/Lee-All-in-One.sgmodule 与分模块并集一致。
规则数/hostname/各段行数 = 分模块并集（去重后）；白名单规则最前；
参数命名空间无冲突、声明与占位符对应；无 [General]、无通配 MitM；
script-path 指向同仓 scripts/ raw；jq 表达式代入默认值后语法可跑（需 jq）。
用法：python3 tests/test-fusion.py（先跑 tools/build.py）"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD, DIST = ROOT / "modules", ROOT / "dist"
SECTIONS = ["Rule", "URL Rewrite", "Map Local", "Body Rewrite", "Script"]
passed = failed = 0

def eq(name, got, want):
    global passed, failed
    if got == want:
        passed += 1; print("PASS", name)
    else:
        failed += 1; print("FAIL", name, "got", got, "want", want)

def parse(text):
    args, sections, hosts, sec = {}, {}, [], None
    m = re.search(r"^#!arguments=(.+)$", text, re.M)
    if m:
        for kv in m.group(1).split(","):
            k, _, v = kv.partition(":"); args[k.strip()] = v.strip()
    for line in text.splitlines():
        sm = re.match(r"^\[(.+)\]\s*$", line)
        if sm:
            sec = sm.group(1); sections.setdefault(sec, []); continue
        if sec is None or not line.strip() or line.startswith("#"):
            continue
        if sec == "MITM":
            raw = line.split("=", 1)[1].replace("%APPEND%", "").replace("%INSERT%", "")
            hosts += [h.strip() for h in raw.split(",") if h.strip()]
        else:
            sections[sec].append(line.strip())
    return args, sections, hosts

fusion = (DIST / "Lee-All-in-One.sgmodule").read_text()
fargs, fsec, fhosts = parse(fusion)

# 分模块并集（行做参数名归一化后比对：{{{ns_arg}}} -> {{{arg}}}，master 串联剥离）
def norm(line):
    line = re.sub(r"\{\{\{master\}\}\} and ", "", line)
    line = re.sub(r"\{\{\{[a-z0-9]+_(\w+)\}\}\}", r"{{{\1}}}", line)
    line = line.replace(
        "script-path=https://raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/scripts/",
        "script-path=Scripts/")
    return line

union = {s: set() for s in SECTIONS}
uhosts = set()
mod_files = sorted(MOD.glob("*.sgmodule"), key=lambda p: int(p.name.split("-")[0]))
for p in mod_files:
    _, secs, hosts = parse(p.read_text())
    for s in SECTIONS:
        union[s] |= set(secs.get(s, []))
    uhosts |= set(hosts)

eq("模块数 18", len(mod_files), 18)
for s in SECTIONS:
    eq(f"[{s}] 行数=并集", len(fsec.get(s, [])), len(union[s]))
    eq(f"[{s}] 内容=并集", {norm(l) for l in fsec.get(s, [])}, union[s])
eq("hostname 数=并集", len(fhosts), len(uhosts))
eq("hostname 内容=并集", set(fhosts), uhosts)
eq("hostname 无重复", len(fhosts), len(set(fhosts)))
eq("无通配 hostname", [h for h in fhosts if h == "*" or h.startswith("*.")], [])
eq("无 [General]", bool(re.search(r"^\[General\]", fusion, re.M)), False)
eq("白名单规则最前", fsec["Rule"][0].startswith("DOMAIN-SUFFIX,gleam.io"), True)
used = set(re.findall(r"\{\{\{(\w+)\}\}\}", fusion))
eq("参数声明=使用", set(fargs), used)
eq("master 总开关存在", fargs.get("master"), "true")
eq("同名参数已命名空间化", {"whitelist_policy", "qqmusic_policy", "amap_home", "beike_home"} <= set(fargs), True)
scripts = [l for l in fsec["Script"] if "script-path=" in l]
eq("脚本 2 个同仓 raw", len(scripts), 2)
eq("script-path 全同仓", all("raw.githubusercontent.com/Takuuaka/lee-shadowrocket-modules/main/scripts/" in l for l in scripts), True)

# jq 语法：代入默认值逐条跑空对象，不应报错（fail-open 结构）
if shutil.which("jq"):
    exprs = []
    for line in fsec["Body Rewrite"]:
        m = re.search(r"http-response-jq '(.+)'$", line)
        if m:
            e = m.group(1)
            for k, v in fargs.items():
                e = e.replace("{{{%s}}}" % k, v)
            exprs.append(e)
    bad = []
    for e in exprs:
        p = subprocess.run(["jq", "-c", e], input="{}", capture_output=True, text=True)
        if p.returncode != 0:
            bad.append(p.stderr.strip()[:120])
    eq(f"jq 表达式 {len(exprs)} 条语法可跑", bad, [])
else:
    print("SKIP jq 语法（无 jq）")

print(f"\n{passed} pass / {failed} fail")
sys.exit(1 if failed else 0)
