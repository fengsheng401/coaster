"""生成《内置浏览器操作问题汇总》Word 文档（仅用标准库手写 docx，不依赖第三方包）。"""
import pathlib
import sys
import zipfile
from xml.sax.saxutils import escape

out_path = pathlib.Path(sys.argv[1])

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
RUN_FONT = '<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>'


def run(text, bold=False):
    b = '<w:b/>' if bold else ''
    return f'<w:r><w:rPr>{RUN_FONT}{b}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def para(text, bold=False, size=None):
    sz = f'<w:sz w:val="{size}"/>' if size else ''
    return f'<w:p><w:pPr>{RUN_FONT}{sz}<w:spacing w:after="120"/></w:pPr>{run(text, bold)}</w:p>'


def heading(text):
    return para(text, bold=True, size=32)


def table(rows):
    border = ''.join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
                     for s in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
    out = [f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{border}</w:tblBorders></w:tblPr>']
    for r, row in enumerate(rows):
        out.append('<w:tr>')
        for cell in row:
            shade = '<w:shd w:val="clear" w:fill="EEEEEE"/>' if r == 0 else ''
            out.append(f'<w:tc><w:tcPr>{shade}</w:tcPr><w:p>{run(cell, r == 0)}</w:p></w:tc>')
        out.append('</w:tr>')
    out.append('</w:tbl>')
    out.append(para(''))
    return ''.join(out)


body = []
body.append(heading('ZCode 内置浏览器操作问题汇总'))
body.append(para('用途：交给另一位 agent 排查。整理人：ZCode（模型 GLM-5.4）。日期：2026-12-26。'))
body.append(para('说明：本文只记录“现象、实测证据、我的绕法、我不理解的点”。标“未确认”的都是推测，没有验证过。'))

body.append(heading('一、背景环境'))
body.append(table([
    ['项目', '内容'],
    ['宿主', 'ZCode 桌面端，Windows 11（10.0.26200），中文用户名路径'],
    ['浏览器', '设置里“默认浏览器”为“内置浏览器”；插件 browser-use@zcode-plugins-official 0.5.3'],
    ['控制方式', '通过 node_repl 工具内联加载插件脚本 browser-client.mjs，再用 agent.browsers.getForUrl() 拿到 browser 对象操作标签页'],
    ['被测页面', 'http://127.0.0.1:8899/ 本地静态页，单文件 three.js r128 过山车页面，带 WebGL2 渲染'],
    ['标签页信息', 'tabs.list() 返回 viewport 1280×720、active:true；页面内 window.innerWidth/Height 为 1280×720，devicePixelRatio 约 1.5'],
    ['本机内核', '页面内测到 WebGL 版本字符串 "WebGL 2.0 (OpenGL ES 3.0 Chromium)"'],
]))

body.append(heading('二、浏览器工具本身的问题'))
body.append(table([
    ['#', '现象', '我掌握的证据', '我的绕法', '性质'],
    ['1', '页面认为自己处于隐藏状态，画面刷新被大幅降低',
     'document.visibilityState === "hidden"；rAF 实测约 1.2 帧/秒；tabs.list() 却显示 active:true',
     '不等页面自己刷新，手动一帧一帧调用页面逻辑推进', '根子问题，原因未确认'],
    ['2', '常规截图命令 tab.screenshot() 失败',
     '报错 "timed out after 30000ms"',
     '在页面里离屏渲染一帧，读像素拼成 JPEG 再传出', '根子问题，疑为由第 1 条引起'],
    ['3', '按元素定位点击失败',
     'Playwright 风格的 locator.click()、getByRole().click() 在这个页面上一直超时；tab.cua.click({x,y}) 按坐标点击可用',
     '最后改成直接调用页面内部函数切换主题和视角', '未确认；不清楚是页面特性还是工具问题'],
    ['4', 'node_repl 里用 import() 加载我写的 ES 模块后，模块拿不到浏览器连接和 nodeRepl',
     '报错 "Browser runtime bridge is unavailable"',
     '每次调用都把初始化代码内联重写，模块只接收 nodeRepl 作参数', '我对工具机制不了解'],
    ['5', '给 tabs.get() 传了函数而不是标签页 ID', '报错', '改用固定 ID', '我的失误'],
]))

body.append(heading('三、读 WebGL 画面时遇到的问题'))
body.append(table([
    ['#', '现象', '原因', '性质'],
    ['6', '直接从画布 readPixels 读出全 0', '带抗锯齿的默认帧缓冲不允许这样读', '我不懂该限制'],
    ['7', '用 HALF_FLOAT/FLOAT 读 PMREM 渲染目标，报 GL 错误 1282，数据不可信', '该格式不能直接读回', '我不懂该限制'],
    ['8', '诊断着色器里对向量用了 ||，着色器编译失败，整张图为 0，那轮数据作废', 'GLSL ES 不支持', '我的失误'],
    ['9', '挂钩 gl.shaderSource 什么都没拦到', '程序有缓存', '方法选错'],
    ['10', '读取纹理层级参数返回 "?"', '未知', '未确认'],
    ['11', '截图 PNG 太大（0.5 缩放约 1.1MB，三张全尺寸约 10MB），传回时报 "Connection closed"', '图片未压缩', '我的失误'],
    ['12', '接入后期辉光后，我的截图全黑', '我为触发抗锯齿合成做的一次“空渲染”把目标清成了黑色（autoClear 默认开着）', '我的失误，查了几轮才找到'],
    ['13', '辉光缓冲比画布小（1280×720 对 1920×1080），高分屏会糊', 'three.js r128 的 EffectComposer 在传入自定义渲染目标时像素比默认为 1', '库的行为，我没预料到'],
]))

body.append(heading('四、我自己的脚本错误'))
body.append(table([
    ['#', '现象', '原因'],
    ['14', '取轨道长度时变量写错得到 NaN，页面在取第 1716 行的 pos 时报错', '写错变量名'],
    ['15', '一个临时缓冲尚未创建就使用，报错', '顺序写错'],
    ['16', '同一变量声明两次，语法错误（犯了两次）', '改代码没删干净'],
    ['17', '页面返回的对象到我这边变成空对象', '返回方式写错，应改成在页面内转成字符串'],
    ['18', '衡量“车厢倾斜角”的指标把回环顶部的倒挂也算成倾斜', '指标设计错'],
    ['19', '泪滴回环前两版不对：一版造成 7G 尖峰，一版在预设里造成 11G 尖峰', '几何设计错，第三版才对'],
]))

body.append(heading('五、浏览器之外的工具问题'))
body.append(table([
    ['#', '现象', '性质'],
    ['20', '命令行查行尾符把 LF 文件误报成 CRLF；搜索工具报“超出复杂度限制”', '工具误报，改用脚本'],
    ['21', '某种语法检查写法在 Windows 上不能用', '换了做法'],
    ['22', '通配符没匹配到文件，误报一个文件“语法失败”', '逐个重查后确认正常'],
    ['23', '一次精确文本替换没匹配上', '重查原文后成功'],
    ['24', '终端里中文显示成乱码', '仅显示问题，文件本身正常'],
]))

body.append(heading('六、我不理解、希望对方查清的点'))
for t in [
    '为什么内置浏览器里的页面在我控制它时是 hidden 状态，而 tabs.list() 显示 active:true？是面板当时没显示，还是控制通道本身不触发可见性？',
    'tab.screenshot() 超时的确切原因是什么？是等待页面自己出帧而页面被节流，还是别的原因？有没有不依赖页面刷新的截图方式？',
    '按元素定位点击为什么在这个页面上超时，而按坐标点击可用？',
    '有没有办法让内置浏览器在被 agent 控制时不被节流（开关、参数、或需要用户把面板保持在前台）？',
    '把“默认浏览器”改成外部 Chrome 是否能解决第 1、2 条？改了会弹独立窗口，用户不希望被打扰；插件是否支持无界面（headless）方式，既不弹窗又正常？',
    'node_repl 里 import 的 ES 模块为什么拿不到浏览器桥？正确的模块化写法是什么？',
    '设置页写该选项“让新会话可以通过浏览器访问”，是否意味着改设置必须新开会话才生效？',
]:
    body.append(para('• ' + t))

body.append(heading('七、对耗时的影响'))
body.append(para('整个会话约一小时。搭截图绕行办法约 20 分钟，泪滴回环走错两版约 20 分钟，过度细致的数值验证约 15 分钟，真正写业务代码不到 10 分钟。第一、二类问题是主要耗时来源，其中约一半是我自己的失误。'))

document = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<w:document {NS}><w:body>' + ''.join(body) + '<w:sectPr/></w:body></w:document>'
)
content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                 '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                 '<Default Extension="xml" ContentType="application/xml"/>'
                 '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                 '</Types>')
rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>')

out_path.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', content_types)
    z.writestr('_rels/.rels', rels)
    z.writestr('word/document.xml', document)

# 自检：重新打开，校验 XML 可解析、结构完整、无占位符
import xml.dom.minidom as md
with zipfile.ZipFile(out_path) as z:
    assert z.testzip() is None
    doc = z.read('word/document.xml').decode('utf-8')
    md.parseString(doc)
    paras = doc.count('<w:p>')
    tables = doc.count('<w:tbl>')
    assert paras > 40 and tables == 5, (paras, tables)
    assert 'TODO' not in doc and 'XXX' not in doc
print(f'written: {out_path}')
print(f'size: {out_path.stat().st_size} bytes; paragraphs: {paras}; tables: {tables}')
