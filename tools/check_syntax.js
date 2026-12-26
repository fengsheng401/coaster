// 对 page/index.html 的内联主脚本做语法检查（不改任何文件）。
// 用法：node tools/check_syntax.js
const fs = require("fs");
const path = require("path");
const os = require("os");
const { execFileSync } = require("child_process");

const htmlPath = path.join(__dirname, "..", "page", "index.html");
const html = fs.readFileSync(htmlPath, "utf8");
const re = /<script>([\s\S]*?)<\/script>/g;
let m, n = 0, lastErr = null;
while ((m = re.exec(html)) !== null) {
  n++;
  const tmp = path.join(os.tmpdir(), `coaster_inline_${n}.js`);
  fs.writeFileSync(tmp, m[1]);
  try {
    execFileSync(process.execPath, ["--check", tmp], { stdio: "pipe" });
    console.log(`inline script #${n}: syntax OK (${m[1].split("\n").length} lines)`);
  } catch (e) {
    lastErr = e.stderr.toString();
    console.log(`inline script #${n}: SYNTAX ERROR\n${lastErr}`);
  } finally {
    fs.unlinkSync(tmp);
  }
}
process.exit(lastErr ? 1 : 0);
