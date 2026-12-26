// 调试页运行时辅助（只注入到浏览器运行时，不写入任何交付文件）。
// 由 make_debug.py 同目录下的调用方在每次取证开头幂等安装到 window.__h。
window.__h = {
  // 在 rAF 内（应用 animate 之后、同一帧内）把 WebGL 画布画到 2D 画布读像素
  grab() {
    return new Promise(res => requestAnimationFrame(() => {
      const src = document.querySelector('#app canvas');
      const c = document.createElement('canvas');
      c.width = src.width; c.height = src.height;
      const g = c.getContext('2d');
      g.drawImage(src, 0, 0);
      res(g.getImageData(0, 0, c.width, c.height));
    }));
  },
  px(x, y) {
    return this.grab().then(img => { const i = (y * img.width + x) * 4; return [img.data[i], img.data[i + 1], img.data[i + 2]]; });
  },
  // 画面统计（排除顶部 70px / 底部 140px 的 HUD 带）：纯黑像素占比、平均亮度
  stats() {
    return this.grab().then(img => {
      const w = img.width, h = img.height, d = img.data;
      let n = 0, black = 0, lum = 0;
      for (let y = 70; y < h - 140; y++) for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4, r = d[i], g = d[i + 1], b = d[i + 2];
        n++; if (r + g + b <= 6) black++; lum += 0.2126 * r + 0.7152 * g + 0.0722 * b;
      }
      return { blackPct: +(100 * black / n).toFixed(1), avgLum: +(lum / n).toFixed(1) };
    });
  },
  fps(ms) {
    return new Promise(res => {
      let n = 0; const t0 = performance.now();
      const f = () => { n++; if (performance.now() - t0 < ms) requestAnimationFrame(f); else res(+(n * 1000 / (performance.now() - t0)).toFixed(1)); };
      requestAnimationFrame(f);
    });
  },
  // 真实帧成本：渲染一次并 readPixels 强制 GPU 同步（毫秒）
  frameCost(n = 30) {
    const d = window.__dbg, THREE = d.THREE, r = d.renderer, gl = r.getContext();
    const w = r.domElement.width, h = r.domElement.height;
    if (!window.__perfRT || window.__perfRT.width !== w || window.__perfRT.height !== h) {
      if (window.__perfRT) window.__perfRT.dispose();
      const rt = new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, format: THREE.RGBAFormat, encoding: THREE.sRGBEncoding, depthBuffer: true, stencilBuffer: false });
      rt.samples = 4;
      window.__perfRT = rt;
    }
    const px = new Uint8Array(4), prev = r.getRenderTarget();
    for (let i = 0; i < 5; i++) { this.renderTo(window.__perfRT); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }
    const t0 = performance.now();
    for (let i = 0; i < n; i++) { this.renderTo(window.__perfRT); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }
    const ms = (performance.now() - t0) / n;
    const out = { ms: +ms.toFixed(2), calls: r.info.render.calls, tris: r.info.render.triangles, size: [w, h] };
    r.setRenderTarget(prev);
    return out;
  },
  // 把当前帧（含后期）画到指定 RT。composer 存在时让它渲到内部缓冲，再把解析后的纹理原样拷到 rt
  renderTo(rt, noBloom) {
    const d = window.__dbg, THREE = d.THREE, r = d.renderer, c = d.composer;
    if (!c) { r.setRenderTarget(rt); r.setScissorTest(false); r.setViewport(0, 0, rt.width, rt.height); r.render(d.scene, d.camera); return 'direct'; }
    if (!window.__blit) {
      const sc = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
      const mat = new THREE.MeshBasicMaterial({ toneMapped: false, depthTest: false, depthWrite: false });
      sc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
      window.__blit = { sc, cam, mat, empty: new THREE.Scene(), cam2: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) };
    }
    const B = window.__blit, bp = d.bloomPass, prevScreen = c.renderToScreen, prevBloom = bp ? bp.enabled : true;
    c.renderToScreen = false; if (bp) bp.enabled = !noBloom;
    c.render();
    if (bp) bp.enabled = prevBloom;
    // 末级输出落在 c.readBuffer（可能是多重采样 RT）：在它上面做一次不清屏的空渲染触发 r128 的 MSAA 解析，再把纹理画到 rt
    const prevAuto = r.autoClear; r.autoClear = false;
    r.setRenderTarget(c.readBuffer); r.render(B.empty, B.cam2);
    r.autoClear = prevAuto;
    B.mat.map = c.readBuffer.texture; B.mat.needsUpdate = true;
    r.setRenderTarget(rt); r.setScissorTest(false); r.setViewport(0, 0, rt.width, rt.height); r.render(B.sc, B.cam);
    c.renderToScreen = prevScreen; r.setRenderTarget(null);
    return 'composer';
  },
  // bloom 的输入（不含辉光）亮度分布：各阈值以上的像素数与范围（GL 坐标，左下为原点），用于调阈值
  lumaAbove(thresholds) {
    const rt = this.__shotTarget(), d = window.__dbg, r = d.renderer, gl = r.getContext(), prev = r.getRenderTarget();
    this.renderTo(rt, true);
    const w = rt.width, h = rt.height, buf = new Uint8Array(w * h * 4);
    r.setRenderTarget(rt); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, buf); r.setRenderTarget(prev);
    const out = {};
    for (const th of thresholds) {
      let n = 0, minX = 1e9, maxX = -1, minY = 1e9, maxY = -1;
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4, L = (0.299 * buf[i] + 0.587 * buf[i + 1] + 0.114 * buf[i + 2]) / 255;
        if (L >= th) { n++; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; }
      }
      out[th] = { px: n, box: n ? [minX, minY, maxX, maxY] : null };
    }
    return out;
  },
  // 回读当前 PMREM 环境贴图（半浮点）的数值统计
  readEnv() {
    const d = window.__dbg, r = d.renderer, rt = d.currentEnvRT, gl = r.getContext();
    if (!rt) return { error: 'no currentEnvRT' };
    const w = rt.width, h = rt.height;
    gl.getExtension('EXT_color_buffer_float'); gl.getExtension('EXT_color_buffer_half_float');
    const half = new Uint16Array(w * h * 4);
    r.setRenderTarget(rt); gl.getError();
    let err = null;
    try { gl.readPixels(0, 0, w, h, gl.RGBA, gl.HALF_FLOAT, half); } catch (e) { err = String(e); }
    const glErr = gl.getError(); r.setRenderTarget(null);
    const h2f = (H) => { const s = (H & 0x8000) ? -1 : 1, e = (H >> 10) & 0x1f, f = H & 0x3ff;
      if (e === 0) return s * Math.pow(2, -14) * (f / 1024); if (e === 31) return f ? NaN : s * Infinity; return s * Math.pow(2, e - 15) * (1 + f / 1024); };
    let nan = 0, inf = 0, neg = 0, zero = 0, min = 1e9, max = -1e9, sum = 0, absMax = 0, n = 0;
    const hist = [0, 0, 0, 0, 0, 0];
    for (let i = 0; i < w * h; i++) for (let c = 0; c < 3; c++) {
      const v = h2f(half[i * 4 + c]); n++;
      if (Number.isNaN(v)) nan++; else if (!Number.isFinite(v)) inf++; else {
        if (v < 0) neg++; if (v === 0) zero++; if (v < min) min = v; if (v > max) max = v; if (Math.abs(v) > absMax) absMax = Math.abs(v); sum += v;
        const a = Math.abs(v); hist[a === 0 ? 0 : a < 0.01 ? 1 : a < 0.1 ? 2 : a < 1 ? 3 : a < 10 ? 4 : 5]++;
      }
    }
    return { size: [w, h], err, glErr, nan, inf, neg, negPct: +(100 * neg / n).toFixed(2), zeroPct: +(100 * zero / n).toFixed(1),
      min: +min.toFixed(5), max: +max.toFixed(4), mean: +(sum / n).toFixed(5), absMax, hist };
  },
  terrain() { return window.__dbg.scene.children.find(o => o.isMesh && o.material.isMeshStandardMaterial && o.material.vertexColors); },
  // 轨道标架回归指标：正交性 / 相邻帧最大转角 / 非相邻段最小间距（穿模）/ 横滚角
  trackMetrics() {
    const d = window.__dbg, { frames, trackLen, loopCount } = d.track;
    if (!frames || !frames.length) return { error: 'no frames' };
    const deg = 180 / Math.PI;
    let ortho = 0, st = [0, 0, 0], minClear = 1e9, clearAt = null, maxRoll = 0, rollSum = 0, rollN = 0, minY = 1e9, maxY = -1e9, minZ = 1e9, maxZ = -1e9;
    for (let i = 0; i < frames.length; i++) {
      const f = frames[i];
      ortho = Math.max(ortho, Math.abs(f.t.length() - 1), Math.abs(f.n.length() - 1), Math.abs(f.b.length() - 1), Math.abs(f.t.dot(f.n)), Math.abs(f.t.dot(f.b)), Math.abs(f.n.dot(f.b)));
      if (i > 0) { const p = frames[i - 1]; st[0] = Math.max(st[0], p.t.angleTo(f.t)); st[1] = Math.max(st[1], p.n.angleTo(f.n)); st[2] = Math.max(st[2], p.b.angleTo(f.b)); }
      for (let j = i + 24; j < frames.length; j++) { const dd = f.pos.distanceTo(frames[j].pos); if (dd < minClear) { minClear = dd; clearAt = [i, j]; } }
      if (Math.abs(f.t.y) < 0.35) { const r = Math.abs(Math.atan2(-f.b.y, f.n.y)); maxRoll = Math.max(maxRoll, r); rollSum += r; rollN++; }
      minY = Math.min(minY, f.pos.y); maxY = Math.max(maxY, f.pos.y); minZ = Math.min(minZ, f.pos.z); maxZ = Math.max(maxZ, f.pos.z);
    }
    return { frames: frames.length, len: Math.round(trackLen), loops: loopCount, ortho: +ortho.toExponential(1), maxStepDeg: st.map(v => +(v * deg).toFixed(2)), minClear: +minClear.toFixed(2), clearAt, maxRollDeg: +(maxRoll * deg).toFixed(1), meanRollDeg: +(rollSum / Math.max(1, rollN) * deg).toFixed(2), y: [+minY.toFixed(1), +maxY.toFixed(1)], z: [+minZ.toFixed(1), +maxZ.toFixed(1)] };
  },
  // 整趟 G 力曲线：从发车正向跑到掉头为止，返回全程/各回环（顶点附近连通的高于 floorY 的段）的 G 值统计
  gProfile(floorY) {
    const d = window.__dbg, fr = d.track.frames, L = d.track.trackLen, n = fr.length;
    d.expose(['smoothG', 's', 'dir']);
    d.setModes('ride', 'fpv'); d.set({ s: 12, dir: 1, paused: false, pauseTimer: 0, smoothG: 1 });
    const samples = []; let steps = 0, prevS = -1;
    while (steps++ < 20000) {
      d.step(1 / 120); if (d.dir !== 1 || d.s < prevS - 1) break; prevS = d.s;
      samples.push([d.s, d.smoothG, +(document.getElementById('speedVal') || {}).textContent || 0]);
    }
    d.set({ paused: false });
    let maxG = -1e9, minG = 1e9, maxAt = 0, minAt = 0;
    for (const [s, g] of samples) { if (g > maxG) { maxG = g; maxAt = s; } if (g < minG) { minG = g; minAt = s; } }
    // 回环：局部最高点（y>25）且向两侧延伸时 y 一直高于 floorY 的帧段
    const loops = [];
    for (let i = 2; i < n - 2; i++) {
      const f = fr[i];
      if (f.pos.y > 25 && f.pos.y > fr[i - 2].pos.y && f.pos.y >= fr[i + 2].pos.y) {
        let a = i, b = i; while (a > 0 && fr[a - 1].pos.y > floorY) a--; while (b < n - 1 && fr[b + 1].pos.y > floorY) b++;
        const s0 = a / (n - 1) * L, s1 = b / (n - 1) * L, sTop = i / (n - 1) * L;
        const inLoop = samples.filter(x => x[0] >= s0 && x[0] <= s1);
        if (!inLoop.length) { loops.push({ apex: [i, +f.pos.y.toFixed(1)], note: 'not traversed' }); continue; }
        let lmax = -1e9, lmin = 1e9, lmaxAt = 0, lminAt = 0;
        for (const [s, g] of inLoop) { if (g > lmax) { lmax = g; lmaxAt = s; } if (g < lmin) { lmin = g; lminAt = s; } }
        const top = inLoop.reduce((best, x) => Math.abs(x[0] - sTop) < Math.abs(best[0] - sTop) ? x : best, inLoop[0]);
        loops.push({ apexY: +f.pos.y.toFixed(1), sRange: [+s0.toFixed(0), +s1.toFixed(0)], apex: { s: +top[0].toFixed(1), G: +top[1].toFixed(2), kmh: top[2] }, maxG: [+lmax.toFixed(2), +lmaxAt.toFixed(0)], minG: [+lmin.toFixed(2), +lminAt.toFixed(0)] });
      }
    }
    return { samples: samples.length, maxG: +maxG.toFixed(2), maxAt: +maxAt.toFixed(1), minG: +minG.toFixed(2), minAt: +minAt.toFixed(1), loops };
  },
  // 用"无横滚"的原算法（改动前的 computeContinuousFrames）重算基础标架，度量 banking 引入的滚转角
  bankStats() {
    const d = window.__dbg, { curve, frames } = d.track, V = d.THREE.Vector3;
    if (!frames || !frames.length) return { error: 'no frames' };
    let prevB = new V(0, 0, 1), maxR = 0, sum = 0, cnt = 0, maxDiff = 0;
    for (let i = 0; i < frames.length; i++) {
      const u = i / (frames.length - 1), t = curve.getTangentAt(u).normalize();
      const nRaw = new V(-t.y, t.x, 0); let b;
      if (nRaw.lengthSq() < 0.08) b = prevB.clone();
      else { nRaw.normalize(); b = new V().crossVectors(t, nRaw); if (b.lengthSq() < 0.05) b = prevB.clone(); else b.normalize(); if (b.dot(prevB) < 0) b.negate(); }
      const n = new V().crossVectors(b, t).normalize();
      prevB.copy(b);
      const f = frames[i];
      const r = Math.atan2(f.n.dot(b), f.n.dot(n));
      maxR = Math.max(maxR, Math.abs(r)); sum += Math.abs(r); cnt++;
      // 原算法下 n/b 本身的逐帧转角（用于区分"原算法自身翻转"与"banking 新引入"）
      maxDiff = Math.max(maxDiff, f.n.angleTo(n));
    }
    const deg = 180 / Math.PI;
    return { maxBankDeg: +(maxR * deg).toFixed(1), meanBankDeg: +(sum / Math.max(1, cnt) * deg).toFixed(2), maxFrameDiffDeg: +(maxDiff * deg).toFixed(1) };
  },
  // 构建合成测试轨道（直接走 buildTrack），kind: slalom(缓) | tight(急) | loop(平面回环)
  buildTest(kind) {
    const d = window.__dbg, pts = [];
    if (kind === 'slalom' || kind === 'tight') {
      const A = kind === 'slalom' ? 18 : 14, L = kind === 'slalom' ? 28 : 16;
      for (let x = -150; x <= 150; x += 4) pts.push(new d.THREE.Vector3(x, 12, A * Math.sin(x / L)));
    } else if (kind === 'loop') {
      for (let x = -120; x <= -40; x += 4) pts.push(new d.THREE.Vector3(x, 10, 0));
      const r = 15.5, cx = -40, cy = 10 + r;
      for (let a = 0; a <= Math.PI * 2 + 1e-4; a += Math.PI * 2 / 26) pts.push(new d.THREE.Vector3(cx + r * Math.sin(a), cy - r * Math.cos(a), 0));
      for (let x = -36; x <= 120; x += 4) pts.push(new d.THREE.Vector3(x, 10, 0));
    }
    d.buildTrack(pts, 0);
    return pts.length;
  },
  ensure() {
    if (typeof window.__dbg !== 'object') return 'no __dbg';
    window.__dbg.expose(['currentEnvRT', 'pmremGenerator', 'skyShaderMat', 'sunLight', 'hemiLight', 'headLightBeam', 'tailLightBeam', 'composer', 'bloomPass', 'waterReflector']);
    return 'ok';
  },
  // 离屏“虚拟截图”共用的 sRGB RT（按需创建）
  __shotTarget() {
    const d = window.__dbg, THREE = d.THREE, r = d.renderer;
    const w = r.domElement.width, h = r.domElement.height;
    if (!window.__shotRT || window.__shotRT.width !== w || window.__shotRT.height !== h) {
      if (window.__shotRT) window.__shotRT.dispose();
      window.__shotRT = new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, format: THREE.RGBAFormat, encoding: THREE.sRGBEncoding, depthBuffer: true, stencilBuffer: false });
    }
    return window.__shotRT;
  },
  // 离屏“虚拟截图”：手动推进 steps 帧（dt 秒/帧）→ 渲染到 sRGB RT → readPixels → 页内编码 PNG dataURL。
  // 与画布走同一套着色器（ACES + sRGB），不依赖 rAF / 面板可见性。scale<1 时先缩小再编码以减小体积。
  shot(steps = 2, dt = 1 / 60, scale = 1) {
    const d = window.__dbg, r = d.renderer;
    for (let i = 0; i < steps; i++) d.step(dt);
    const rt = this.__shotTarget(), w = rt.width, h = rt.height, gl = r.getContext();
    const prev = r.getRenderTarget(), prevSc = r.getScissorTest();
    this.renderTo(rt);
    const buf = new Uint8Array(w * h * 4);
    r.setRenderTarget(rt); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, buf);
    r.setRenderTarget(prev); r.setScissorTest(prevSc);
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); const img = g.createImageData(w, h); const row = w * 4;
    for (let y = 0; y < h; y++) img.data.set(buf.subarray((h - 1 - y) * row, (h - y) * row), y * row);
    g.putImageData(img, 0, 0);
    if (scale < 1) { const s = document.createElement('canvas'); s.width = Math.round(w * scale); s.height = Math.round(h * scale); s.getContext('2d').drawImage(c, 0, 0, s.width, s.height); return s.toDataURL('image/jpeg', 0.9); }
    return c.toDataURL('image/jpeg', 0.9);
  },
  // 同上，但返回 2D 像素统计（不给图）
  shotStats(steps = 0, dt = 1 / 60) {
    const d = window.__dbg, r = d.renderer;
    for (let i = 0; i < steps; i++) d.step(dt);
    const rt = this.__shotTarget(), w = rt.width, h = rt.height, gl = r.getContext();
    const prev = r.getRenderTarget();
    this.renderTo(rt);
    const buf = new Uint8Array(w * h * 4);
    r.setRenderTarget(rt); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, buf);
    r.setRenderTarget(prev);
    let n = 0, black = 0, lum = 0;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4, R = buf[i], G = buf[i + 1], B = buf[i + 2]; n++; if (R + G + B <= 6) black++; lum += 0.2126 * R + 0.7152 * G + 0.0722 * B; }
    // GL 原点在左下；px(x,y) 用屏幕坐标（左上原点）
    const px = (x, y) => { const i = ((h - 1 - y) * w + x) * 4; return [buf[i], buf[i + 1], buf[i + 2]]; };
    return { blackPct: +(100 * black / n).toFixed(1), avgLum: +(lum / n).toFixed(1), px };
  }
};
