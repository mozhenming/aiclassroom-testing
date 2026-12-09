# 演示录屏素材采集：走 UI 流程截取演示动线关键帧 → 供合成演示视频
# 用法：BossHunter venv python tests/run_demo_capture.py   （需 dev server 跑在 localhost:3000）
import time, pathlib
from patchright.sync_api import sync_playwright

OUT = pathlib.Path(r"E:\doubaowoke\简历优化投递面试站\04-面试\项目资料\AIClassRoom\演示截图")
OUT.mkdir(exist_ok=True)

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.goto("http://localhost:3000", wait_until="domcontentloaded")
        time.sleep(3)

        # 01 首页全貌
        pg.screenshot(path=str(OUT / "01_首页.png"), full_page=True)
        print("01 首页 ✅")

        # 02 输入主题
        pg.fill("textarea", "AI测试基础入门")
        time.sleep(1)
        pg.screenshot(path=str(OUT / "02_输入主题.png"))
        print("02 输入主题 ✅")

        # 03 点生成按钮（滚到底找）
        btn = pg.locator("button:has-text('生成')").first
        btn.scroll_into_view_if_needed()
        time.sleep(0.5)
        pg.screenshot(path=str(OUT / "03_生成前.png"))
        btn.click()
        time.sleep(10)
        pg.screenshot(path=str(OUT / "04_生成进度.png"))
        print("03/04 生成中 ✅")

        # 05 大纲/进度中段
        time.sleep(45)
        pg.screenshot(path=str(OUT / "05_流水线进度.png"))
        print("05 流水线进度 ✅")

        # 06 课堂页或生成完成态（渐进式跳转）
        time.sleep(90)
        pg.screenshot(path=str(OUT / "06_课堂或完成.png"))
        print(f"06 ✅ URL: {pg.url}")

        # 07 GitHub 仓库（收尾甩链接）
        pg.goto("https://github.com/mozhenming/aiclassroom-testing", wait_until="domcontentloaded")
        time.sleep(4)
        pg.screenshot(path=str(OUT / "07_GitHub仓库.png"))
        print("07 GitHub ✅")

        b.close()
    print("全部截图完成:", OUT)

if __name__ == "__main__":
    main()
