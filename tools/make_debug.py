"""从 page/index.html 生成 page/__debug.html。

唯一差异：在「启动」段之前注入一行 window.__dbg 调试句柄，把 IIFE 闭包内的
renderer/scene 等暴露出来，供本地取证（像素取值、帧耗时、运行时实验）。
交付文件 index.html 本身不含任何调试代码。
"""
import pathlib

root = pathlib.Path(__file__).resolve().parent.parent
src_path = root / "page" / "index.html"
dst_path = root / "page" / "__debug.html"

raw = src_path.read_bytes()
nl = b"\r\n" if b"\r\n" in raw else b"\n"
marker_text = "  // ===================== 启动 ====================="
marker = marker_text.encode("utf-8") + nl
count = raw.count(marker)
assert count == 1, f"启动 marker 出现 {count} 次，应为 1 次"

inject_lines = [
    "  window.__dbg = { THREE, renderer, scene, camera, skyUniforms, waterUniforms, waterMesh, THEMES, applyTheme, orbit, getPreset2D, process2DTo3D, buildTrack,",
    "    get track() { return { curve, frames, trackLen, trackGroup, loopCount, cars }; },",
    "    // 手动推进一帧逻辑（不含渲染），供离屏取证在 rAF 被节流时使用",
    "    step(dt) { const t = performance.now() * 0.001; skyUniforms.uTime.value = t; waterUniforms.uTime.value = t; updateMotion(dt); updateCameraAndTelemetry(dt); },",
    "    // 与 animate() 相同的最终渲染调用（后续接入 composer 时自动走 composer）",
    "    renderFrame() { try { if (composer) return composer.render(); } catch (e) {} renderer.render(scene, camera); },",
    "    // 程序化切换模式：app ∈ draw|ride，view ∈ fpv|chase|orbit",
    "    setModes(app, view) { appMode = app; viewMode = view; transitionT = 1; syncUI(); },",
    "    // 直接写入 IIFE 内的运动状态（s/dir/paused 等均为 let 声明），用于把列车摆到指定弧长处取证",
    "    set(vars) { for (const k in vars) { const v = vars[k]; eval(k + ' = v'); } },",
    "    expose(names) { for (const n of names) { Object.defineProperty(window.__dbg, n, { configurable: true, get: () => { try { return eval(n); } catch (e) { return '<undefined: ' + e.message + '>'; } } }); } } };",
]
inject = nl.join(line.encode("utf-8") for line in inject_lines) + nl

out = raw.replace(marker, inject + marker)
dst_path.write_bytes(out)
print(f"written: {dst_path}")
print(f"bytes:   {len(raw)} -> {len(out)}   newline={'CRLF' if nl == b'\\r\\n' else 'LF'}")
