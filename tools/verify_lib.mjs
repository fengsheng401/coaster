// 取证公共库（仅在 node_repl 调用里 import；不进入交付目录）。
// 注意：本模块运行在 REPL 沙箱之外，拿不到浏览器桥与 nodeRepl，所以浏览器引导必须在调用处内联完成，
// 这里只提供与桥无关的辅助，nodeRepl 由调用方通过 create(nodeRepl) 传入。
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";

export const ROOT = "C:/Users/风声/.zcode/workspace/draft-424cf4d7-b853-4f27-9cab-c1ec56060dc5/coaster";
export const TAB_ID = "iab-tab:0d1dce9c-07f9-4a81-8c26-90a8f2885f7b";
export const URL_BASE = "http://127.0.0.1:8899/";

export function create(nodeRepl) {
  const out = (s) => nodeRepl.write(s);

  // 重新生成调试页（从最新 index.html）
  function regen() {
    return execFileSync(ROOT + "/.venv/Scripts/python.exe", [ROOT + "/tools/make_debug.py"], { encoding: "utf8" }).trim();
  }

  // 安装运行时辅助（幂等）
  async function installHelpers(tab) {
    const helpers = readFileSync(ROOT + "/tools/page_helpers.js", "utf8");
    return tab.playwright.evaluate((src) => { (0, eval)(src); return window.__h.ensure(); }, helpers);
  }

  // 重新生成调试页 → 重新加载 → 安装辅助；返回 tab（调用方须先在独立调用里核对过 tabs.list()）
  async function loadDebug(tab) {
    out(regen() + "\n");
    await tab.goto(URL_BASE + "__debug.html?t=" + Date.now());
    await tab.playwright.waitForLoadState({ state: "domcontentloaded" });
    await tab.playwright.waitForTimeout(1800);
    out("helpers: " + (await installHelpers(tab)) + "\n");
    return tab;
  }

  // 虚拟截图：离屏渲染并作为图片块输出（不依赖 rAF / 面板可见性）
  async function shot(tab, steps = 2, dt = 1 / 60, scale = 1) {
    const dataUrl = await tab.playwright.evaluate(([s, d, sc]) => window.__h.shot(s, d, sc), [steps, dt, scale]);
    nodeRepl.emitImage(Buffer.from(String(dataUrl).split(",")[1], "base64"));
  }

  // 虚拟截图的像素统计：stats + 指定屏幕坐标像素
  async function shotStats(tab, steps = 0, dt = 1 / 60, pts = []) {
    return tab.playwright.evaluate(([s, d, p]) => {
      const r = window.__h.shotStats(s, d);
      return { blackPct: r.blackPct, avgLum: r.avgLum, px: p.map(([x, y]) => r.px(x, y)) };
    }, [steps, dt, pts]);
  }

  function log(tag, r) {
    out(`${tag.padEnd(30, "　")} ${JSON.stringify(r)}\n`);
  }

  return { regen, installHelpers, loadDebug, shot, shotStats, log, out };
}
