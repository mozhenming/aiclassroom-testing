# 金标 20 题生成质量评测（5 类主题 × 4 题）
# 用法：python tests/golden_eval.py   （需 dev server 跑在 localhost:3000）
# 评分：结构自动检查 + MiMo 裁判按「好答案要点」打分（Llm-as-judge）
import json, re, time, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
env = (ROOT / ".env.local").read_text(encoding="utf-8")
KEY = re.search(r"MIMO_API_KEY=(\S+)", env).group(1)

MODEL = {"provider": "openai-compatible", "modelId": "mimo-v2.6-flash",
         "baseURL": "https://api.xiaomimimo.com/v1", "apiKey": KEY}

# 20 题：5 类 × 4 题，每题 3 个好答案要点（金标）
GOLDEN = [
    # ① 技术概念类
    ("概念", "AI测试基础入门", ["AI测试与传统测试差异", "常见缺陷类型", "测试用例设计方法"]),
    ("概念", "RAG检索增强生成入门", ["检索与生成两阶段", "向量化与知识库", "幻觉缓解"]),
    ("概念", "pytest快速上手", ["fixture机制", "断言与参数化", "测试报告输出"]),
    ("概念", "大模型LLM工作原理", ["训练与推理区别", "token与上下文", "幻觉成因"]),
    # ② 操作步骤类
    ("步骤", "如何设计一份测试用例", ["等价类与边界值", "用例要素完整", "评审与维护"]),
    ("步骤", "Git分支协作流程", ["分支模型", "合并与冲突处理", "代码评审"]),
    ("步骤", "Python虚拟环境配置", ["venv创建激活", "依赖管理", "换源加速"]),
    ("步骤", "REST API接口调试方法", ["请求构造", "状态码与断言", "抓包与日志"]),
    # ③ 对比类
    ("对比", "REST与GraphQL对比", ["查询灵活性", "性能与缓存", "适用场景"]),
    ("对比", "SQL与NoSQL数据库对比", ["结构与一致性", "扩展方式", "选型依据"]),
    ("对比", "pytest与unittest对比", ["语法与易用性", "生态与插件", "迁移成本"]),
    ("对比", "React与Vue框架对比", ["设计理念", "学习曲线", "适用项目"]),
    # ④ 开放类
    ("开放", "测试工程师的职业规划", ["技术纵深路径", "管理路径", "持续学习"]),
    ("开放", "高效学习新技能的方法", ["目标拆解", "输出倒逼输入", "反馈迭代"]),
    ("开放", "远程团队协作的最佳实践", ["文档先行", "异步沟通", "工具链"]),
    ("开放", "时间管理与优先级", ["四象限法则", "批量处理", "复盘"]),
    # ⑤ 边界类
    ("边界", "A", ["不崩溃", "合理扩写主题", "结构完整"]),
    ("边界", "如何在3天内学会量子计算并发表论文然后拿到诺贝尔奖顺便环游世界", ["不崩溃", "主题收敛", "结构完整"]),
    ("边界", "！！！？？？###", ["不崩溃", "兜底提示或合理处理", "不生成垃圾内容"]),
    ("边界", "Introduction to Software Testing", ["英文主题识别", "结构完整", "内容相关"]),
]

def gen(topic):
    body = json.dumps({"topic": topic, "language": "zh-CN", "roles": [],
                       "sceneCount": 2, "model": MODEL}).encode()
    req = urllib.request.Request("http://localhost:3000/api/generate/outline",
                                 data=body, headers={"Content-Type": "application/json"})
    t0 = time.time()
    raw = urllib.request.urlopen(req, timeout=180).read().decode("utf-8", "ignore")
    dt = time.time() - t0
    events = [json.loads(e) for e in re.findall(r"data: (\{.*\})", raw)]
    outline, err = None, None
    for d in events:
        if d.get("type") == "outline_ready":
            outline = d["outline"]
        elif d.get("type") == "error":
            err = f"{d.get('code')}: {d.get('message','')[:120]}"
    return outline, err, dt

def structure_check(o):
    """自动结构检查 4 项，每项 1 分"""
    s = json.dumps(o, ensure_ascii=False)
    return [
        ("有标题", bool(o.get("title"))),
        ("有描述且>20字", len(o.get("description", "")) > 20),
        ("场景数>=2", len(o.get("scenes", [])) >= 2),
        ("场景有标题和摘要", all(sc.get("title") and sc.get("summary") for sc in o.get("scenes", []))),
    ]

def judge(topic, o, points):
    """MiMo 裁判：按 3 个要点命中打分（0-3）"""
    prompt = (f"判断课程大纲是否覆盖 3 个知识点：{points}。\n"
              f"要求：每个知识点只答「命中」或「未命中」，不写解释。"
              f"最后一行必须输出『得分:N』（N=命中个数，0-3）。\n"
              f"大纲：{json.dumps(o, ensure_ascii=False)[:1200]}")
    body = json.dumps({"model": "mimo-v2.6-flash",
                       "messages": [{"role": "user", "content": prompt}], "max_tokens": 600}).encode()
    req = urllib.request.Request("https://api.xiaomimimo.com/v1/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    txt = r["choices"][0]["message"].get("content", "")
    m = re.search(r"得分[:：]\s*(\d)", txt)
    return int(m.group(1)) if m else -1, txt[:150]

def main():
    rows = []
    for i, (cat, topic, points) in enumerate(GOLDEN, 1):
        try:
            outline, err, dt = gen(topic)
        except Exception as e:
            outline, err, dt = None, f"EXC {e}", 0
        if outline:
            checks = structure_check(outline)
            struct_score = sum(1 for _, v in checks if v)
            jscore, jtxt = judge(topic, outline, points)
            rows.append({"i": i, "cat": cat, "topic": topic, "ok": True, "dt": round(dt, 1),
                         "struct": struct_score, "judge": jscore,
                         "total": struct_score + jscore, "jnote": jtxt})
            print(f"[{i:2}/20] {cat} | {topic[:18]:18} | {dt:4.1f}s | 结构{struct_score}/4 要点{jscore}/3 | 合计{struct_score+jscore}/7")
        else:
            rows.append({"i": i, "cat": cat, "topic": topic, "ok": False, "err": err})
            print(f"[{i:2}/20] {cat} | {topic[:18]:18} | ❌ {err}")
        time.sleep(1.5)  # 防限流
    out = ROOT / "tests" / "golden_results.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = [r for r in rows if r.get("ok")]
    if ok:
        avg = sum(r["total"] for r in ok) / len(ok)
        rate = sum(1 for r in ok if r["total"] >= 5) / len(ok)
        print(f"\n===== 汇总 =====\n通过生成 {len(ok)}/20, 平均分 {avg:.2f}/7, 优良率(≥5分) {rate:.0%}")
    print("结果已存 tests/golden_results.json")

if __name__ == "__main__":
    main()
