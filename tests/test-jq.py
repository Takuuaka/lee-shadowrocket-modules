#!/usr/bin/env python3
"""jq Body Rewrite 行为测试：从 modules/*.sgmodule 提取 http-response-jq 表达式，
代入参数默认值后用系统 jq 跑样本，验证过滤与 fail-open（结构不符原样返回）。
用法：python3 tests/test-jq.py（需 jq 在 PATH；无 jq 时跳过并报错提示）"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if not shutil.which("jq"):
    print("SKIP: 未找到 jq"); sys.exit(0)

def extract(module):
    text = (ROOT / "modules" / module).read_text()
    defaults = {}
    m = re.search(r"^#!arguments=(.+)$", text, re.M)
    if m:
        for kv in m.group(1).split(","):
            k, _, v = kv.partition(":"); defaults[k.strip()] = v.strip()
    exprs = []
    for line in text.splitlines():
        mm = re.search(r"http-response-jq '(.+)'$", line)
        if mm:
            e = mm.group(1)
            for k, v in defaults.items():
                e = e.replace("{{{%s}}}" % k, v)
            exprs.append(e)
    return exprs

def run_jq(expr, payload):
    p = subprocess.run(["jq", "-c", expr], input=json.dumps(payload),
                       capture_output=True, text=True)
    if p.returncode != 0:
        return ("__jq_error__", p.stderr.strip()[:200])
    return json.loads(p.stdout)

passed = failed = 0
def eq(name, got, want):
    global passed, failed
    if got == want:
        passed += 1; print("PASS", name)
    else:
        failed += 1; print("FAIL", name, "got", got, "want", want)

# 每模块取第 idx 条 jq 表达式跑样本
def case(module, idx, name, payload, want):
    exprs = extract(module)
    if idx >= len(exprs):
        eq(name, "__no_expr__", want); return
    eq(name, run_jq(exprs[idx], payload), want)

# 携程：impType 5/2/1 全删，未知保留
case("60-Lee-Ctrip-Clean.sgmodule", 0, "ctrip 删5/2/1保未知",
     {"seats": [{"ads": [{"impType": 5}, {"impType": "2"}, {"impType": 1}, {"impType": 9}, {}]}]},
     {"seats": [{"ads": [{"impType": 9}, {}]}]})
case("60-Lee-Ctrip-Clean.sgmodule", 0, "ctrip 结构不符fail-open",
     {"foo": 1}, {"foo": 1})
# 小红书 homefeed 强信号
case("50-Lee-Xiaohongshu-Clean.sgmodule", 0, "xhs homefeed删强广告保正常",
     {"data": {"items": [{"id": 1}, {"id": 2, "ads_info": {"x": 1}}, {"id": 3, "is_ads": True},
                          {"id": 4, "ads_info": {}}, {"id": 5, "recommend": {"track_id": "pgy_1"}}],
               "cursor": "c"}},
     {"data": {"items": [{"id": 1}, {"id": 4, "ads_info": {}}], "cursor": "c"}})
# 高德开屏时长清零
case("40-Lee-Amap-Clean.sgmodule", 0, "amap 开屏清零",
     {"data": {"ad": [{"set": {"setting": {"display_time": 5}},
                        "creative": [{"start_time": 1, "end_time": 2}]}]}},
     {"data": {"ad": [{"set": {"setting": {"display_time": 0}},
                        "creative": [{"start_time": 4102444800, "end_time": 4102444800}]}]}})
# 高德 POI 只删广告键保评价
case("40-Lee-Amap-Clean.sgmodule", 3, "amap POI保reviews",
     {"data": {"modules": {"reviews": {}, "CouponBanner": {}, "legal_document": {}}}},
     {"data": {"modules": {"reviews": {}, "legal_document": {}}}})
# 墨迹入口删 banner 区保工具区
case("70-Lee-Moji-Clean.sgmodule", 0, "moji 删banner保工具区",
     {"data": [{"name": "banner区"}, {"name": "工具区"}, {"name": "天气"}]},
     {"data": [{"name": "工具区"}, {"name": "天气"}]})
# B站 feed
case("80-Lee-Bilibili-Clean.sgmodule", 0, "bili feed删广告保正常",
     {"data": {"items": [{"id": 1}, {"id": 2, "ad_info": {"x": 1}}, {"id": 3, "ad_info": {}}]}},
     {"data": {"items": [{"id": 1}, {"id": 3, "ad_info": {}}]}})
# 贝壳 initData
case("90-Lee-Beike-Clean.sgmodule", 0, "beike 删bootpage",
     {"data": {"bootpage": {}, "bottom_bar_activity": {}, "keep": 1}},
     {"data": {"keep": 1}})
# 两步路 configData 字符串套娃
case("110-Lee-2bulu-Clean.sgmodule", 0, "2bulu configData删ad键",
     {"configData": json.dumps({"adPlatform": 1, "adIntertitialX": 2, "keep": 3})},
     {"configData": json.dumps({"keep": 3}, separators=(",", ":"))})
case("110-Lee-2bulu-Clean.sgmodule", 0, "2bulu 坏字符串fail-open",
     {"configData": "not-json"}, {"configData": "not-json"})
# 马蜂窝 profile
case("120-Lee-Mafengwo-Clean.sgmodule", 0, "mafengwo 删inspire",
     {"data": {"list": [{"style": "inspire"}, {"style": "note"}],
               "user_info": {"daka_guide_info": {"is_show_tip": 1, "tip": "x"}}}},
     {"data": {"list": [{"style": "note"}],
               "user_info": {"daka_guide_info": {"is_show_tip": 0, "tip": ""}}}})
# 滴滴个人中心营销卡
case("160-Lee-Didi-Clean.sgmodule", 1, "didi 删营销卡保安全中心",
     {"data": [{"name": "天天领福利"}, {"name": "安全中心"}, {"name": "金融服务"}]},
     {"data": [{"name": "安全中心"}]})
# 全部 jq 表达式语法可编译（空对象输入不报错或原样）
for mod in sorted((ROOT / "modules").glob("*.sgmodule")):
    for i, e in enumerate(extract(mod.name)):
        r = run_jq(e, {"data": {}})
        eq(f"{mod.name} jq[{i}] 空结构不崩", r, {"data": {}})

print(f"\n{passed} pass, {failed} fail")
sys.exit(1 if failed else 0)
