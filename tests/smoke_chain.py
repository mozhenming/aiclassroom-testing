# 三连冒烟：outline → scene → action 完整链路验证
# 用法：python tests/smoke_chain.py   （需 dev server 跑在 localhost:3000）
import json, re, time, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
env = (ROOT / ".env.local").read_text(encoding="utf-8")
KEY = re.search(r"API_KEY=(\S+)", env).group(1)
MODEL = {"provider": "openai-compatible", "modelId": "mimo-v2.6-flash",
         "baseURL": "https://api.xiaomimimo.com/v1", "apiKey": KEY}

# 默认角色（与 apps/web/src/lib/gen/roles.ts 一致）
ROLES = [
    {"id": "role-teacher", "name": "林老师", "kind": "teacher", "avatarUrl": "🧑‍🏫",
     "personality": "耐心、严谨、善于用生活化比喻把复杂概念讲清楚",
     "bio": "十年 AI 科普教学经验，擅长启发式提问",
     "voice": {"provider": "web-speech", "lang": "zh-CN"},
     "promptPersona": "你是一位严谨而亲切的中学老师，讲解清晰、循序渐进，多用类比与例子。",
     "color": "#2563eb"},
    {"id": "role-student", "name": "小明", "kind": "student", "avatarUrl": "🧑‍🎓",
     "personality": "好奇、爱追问、偶尔会答错", "bio": "喜欢问「为什么」的初中生",
     "voice": {"provider": "web-speech", "lang": "zh-CN"},
     "promptPersona": "你是一个爱提问的中学生，会顺着老师的讲解提出自己的疑问。",
     "color": "#16a34a"},
]

def post(path, body):
    req = urllib.request.Request("http://localhost:3000" + path,
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    raw = urllib.request.urlopen(req, timeout=240).read().decode("utf-8", "ignore")
    dt = time.time() - t0
    events = [json.loads(e) for e in re.findall(r"data: (\{.*\})", raw)]
    out, err = None, None
    for d in events:
        t = d.get("type")
        if t.endswith("_ready"):
            out = d
        elif t == "error":
            err = f"{d.get('code')}: {d.get('message','')[:150]}"
    return out, err, dt

def main():
    print("① outline…")
    o, err, dt = post("/api/generate/outline",
                      {"topic": "pytest快速上手", "language": "zh-CN", "roles": ROLES,
                       "sceneCount": 2, "model": MODEL})
    assert o and not err, f"outline 失败: {err}"
    outline = o["outline"]
    brief = {**outline["scenes"][0], "index": 0}
    print(f"   ✅ {dt:.1f}s 大纲《{outline['title']}》场景数 {len(outline['scenes'])}")

    print("② scene…")
    s, err, dt = post("/api/generate/scene",
                      {"topic": "pytest快速上手", "language": "zh-CN", "roles": ROLES,
                       "scene": brief, "model": MODEL})
    assert s and not err, f"scene 失败: {err}"
    scene = s["output"]
    print(f"   ✅ {dt:.1f}s 场景生成，键: {list(scene.keys())[:8]}")

    print("③ action…")
    slide = scene["slide"]
    script = scene.get("script", "")
    full_scene = {
        "id": "scene-smoke-0", "index": 0,
        "title": brief.get("title", "冒烟场景"), "summary": brief.get("summary", ""),
        "learningGoals": brief.get("learningGoals", []),
        "slide": slide, "actions": [], "status": "generating",
    }
    a, err, dt = post("/api/generate/action",
                      {"lessonTitle": outline["title"], "language": "zh-CN", "roles": ROLES,
                       "scene": full_scene, "slide": slide, "script": script,
                       "knownSlideIds": [slide["id"]], "model": MODEL})
    assert a and not err, f"action 失败: {err}"
    print(f"   ✅ {dt:.1f}s 教学动作生成，键: {list(a.keys())[:8]}")
    print("\n===== 三连冒烟全通 =====")

if __name__ == "__main__":
    main()
