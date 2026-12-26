"""生成《过山车页面改动结果汇总》Word 文档（标准库手写 docx）。"""
import pathlib
import sys
import zipfile
from xml.sax.saxutils import escape

out_path = pathlib.Path(sys.argv[1])
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
FONT = '<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>'


def run(text, bold=False):
    return f'<w:r><w:rPr>{FONT}{"<w:b/>" if bold else ""}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def para(text, bold=False, size=None):
    sz = f'<w:sz w:val="{size}"/>' if size else ''
    return f'<w:p><w:pPr>{FONT}{sz}<w:spacing w:after="120"/></w:pPr>{run(text, bold)}</w:p>'


def heading(text):
    return para(text, True, 32)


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
    out.append('</w:tbl>' + para(''))
    return ''.join(out)


b = [heading('过山车页面改动结果汇总（供交叉检查）'),
     para('整理人：ZCode（模型 GLM-5.4）。日期：2026-12-26。依据：任务书《画线过山车·阿尔卑斯典藏版视觉改造任务书》。'),
     para('读法：第二、三部分是我做了什么和测到什么；第四部分是我与任务书不一致的地方；第五部分是没修的 bug；第六部分是接下来建议改什么。第七部分列出了我没有验证过的东西。')]

b += [heading('一、文件位置'),
      table([
          ['项目', '路径 / 值'],
          ['交付文件', r'C:\Users\风声\.zcode\workspace\draft-424cf4d7-b853-4f27-9cab-c1ec56060dc5\coaster\page\index.html（2436 行）'],
          ['新增依赖', r'同目录 vendor\three-examples\ 下 7 个 three.js r128 官方文件（Reflector、EffectComposer、RenderPass、ShaderPass、UnrealBloomPass、CopyShader、LuminosityHighPassShader）'],
          ['未改动的原版', r'C:\Users\风声\.zcode\workspace\draft-27093c68-c789-4a2c-b7fb-9fbbb01d0bc3\coaster-review\page\index.html，sha256 前 16 位 5d3d22261718a4ac'],
          ['交付文件校验', 'sha256 前 16 位 a32a9e683a9f685a'],
          ['相对原版的改动量', '31 处，+241 行 / −40 行'],
          ['验证脚本与基线数据', r'coaster\tools\（不属于交付内容）'],
          ['本地预览', 'http://127.0.0.1:8899/（由 coaster\.venv 的 python -m http.server 8899 --bind 127.0.0.1 提供）'],
          ['提交状态', '此前未提交、未部署（任务书要求）。之后按用户要求在 coaster 目录新建本地 git 仓库并提交；远端推送因没有配置远程仓库而未完成。'],
      ])]

b += [heading('二、已完成的 7 项改动（行号均指交付文件）'),
      table([
          ['项', '位置', '改了什么', '用户能否直接看到'],
          ['P0 夜晚/黄昏黑剪影', '1061；366–367', '暗色主题不再挂环境贴图（scene.environment = null）；夜晚主光强度 1.0、半球光 0.9', '需切到黄昏或夜晚主题'],
          ['P1-1 水面倒影', '834–852；1769', '湖面加 Reflector 平面倒影，原波纹层改为半透明叠在上面；列车不进倒影（放在第 2 层）', '能，环绕视角看湖面'],
          ['P1-2 弯道横滚', '1344–1402', '只改 computeContinuousFrames：按水平转向曲率把标架绕切线滚转，上限 46°，陡坡和回环段不滚', '仅手画轨道'],
          ['P1-3 泪滴回环', '2123–2181', '预设回环改为两腿交叉的泪滴形，底部曲率半径 r、顶部 0.6r', '不明显'],
          ['P1-4 辉光', '291–296；561–571；1054；1987；2367', '接入后期管线：场景渲到带抗锯齿的 sRGB 缓冲，提取亮部模糊后叠加，最后一个直通 pass 上屏', '夜晚明显；白天、黄昏几乎看不出'],
          ['P1-5 画线预览', '1951–1978；1869；2071；2082；2095；2269–2283', '落笔时每 6 个点刷新一条半透明预览管；画线模式相机在落笔时平滑调整取景', '仅画线过程中'],
          ['P1-6 手画侧向摆动', '310–311；1243；1264–1293；2102', '手画笔迹中曲率半径小于 28 m 的急弯处，加 3~6 m 的侧向余弦窗偏移；与回环窗口错开', '仅手画轨道'],
      ]),
      para('总结：默认的白天全景画面，用户能直接看出来的只有水面倒影一项。所有“让景色变好看”的内容（树、地形、天空、配色、列车）都没有动。')]

b += [heading('三、我测到的数据'),
      table([
          ['内容', '改动前', '改动后'],
          ['夜晚/黄昏环绕视角纯黑像素占比', '44%', '0%'],
          ['经典预设：回环底部峰值 G / 回环顶点 G', '4.96 / 0.22', '4.35 / 1.34'],
          ['双回环预设 1 号回环：底部 / 顶点 G', '5.91 / 1.16', '5.25 / 2.84'],
          ['双回环预设 2 号回环：底部 / 顶点 G', '6.24 / 2.04', '6.11 / 4.10'],
          ['全程最大 / 最小 G（经典）', '8.07 / −4.65', '8.07 / −4.63'],
          ['全程最大 / 最小 G（双回环）', '7.61 / −8.20', '7.63 / −8.15'],
          ['回环识别个数（经典 / 双回环）', '1 / 2', '1 / 2'],
          ['非相邻轨道最小间距（经典 / 双回环）', '5.8 / 5.8 m', '5.81 / 5.78 m'],
          ['手画 S 波笔迹的 Z 范围', '0', '−5.4 ~ 5.6 m'],
          ['手画笔迹最大横滚角', '0', '35.5°'],
      ]),
      para('辉光：雪地最亮亮度实测约 0.92（白天）/ 0.88（黄昏）/ 0.78（夜晚），阈值定为 0.93 / 0.90 / 0.82。夜晚辉光开关前后 1.23% 像素有变化，白天、黄昏约 0.01%。'),
      para('画线预览：399 个笔迹点触发 64 次刷新，单次平均 1.43 ms、最大 3.7 ms；松手后全量重建 42 ms。'),
      para('帧耗时（1920×1080，环绕视角，同批次各 40 帧平均，共 3 轮）：'),
      table([
          ['配置', '每帧耗时'],
          ['原始管线（直接渲染，无倒影）', '1.99 ~ 2.11 ms'],
          ['后期缓冲 + 抗锯齿（无辉光、无倒影）', '2.31 ~ 3.18 ms'],
          ['再加倒影', '3.18 ~ 3.41 ms'],
          ['再加辉光（全部开启）', '3.22 ~ 3.41 ms'],
      ]),
      para('口径说明：全部开启比原始多约 1.3 ms，远低于 16.7 ms 的 60 fps 预算。任务书要求倒影“fps 下降 < 30%”：按未封顶 fps 折算倒影单项约 28%，按帧耗时算则超过 30%，在较慢的显卡上可能不达标。')]

b += [heading('四、与任务书不一致的地方'),
      table([
          ['#', '不一致处', '原因'],
          ['1', 'P0 的原因解释不同', '任务书说“夜晚环境光近黑”。我的实测是：这个 three.js 版本里只要环境贴图非空，暗色主题的标准材质就输出全黑；白天的环境贴图实际是全零，等于一直没有环境反射。修法（env=null）与任务书一致。'],
          ['2', '泪滴回环改成了两腿交叉的形状', '我推导出“入口出口水平、底部闭合”的曲线做不到底大顶小，真实泪滴回环必须两腿交叉。'],
          ['3', '预设里回环位置和相邻山丘起点被移动', '泪滴回环需要入口在平缓段，否则出现 11G 尖峰。经典：回环移到 x=−56，后段山丘从 −28 开始。双回环：1 号回环移到 x=−71，中间山丘右移 6 m，末段山丘右移 20 m。'],
          ['4', '辉光阈值按实测重新定', '初版夜晚阈值 0.6 导致整片雪原泛白。'],
          ['5', 'P1-5 多加了一处相机取景改动', '任务书没写。不加的话画得靠右或偏高时预览会被切出画面。可以撤掉。'],
          ['6', 'P1-6 只对手画笔迹生效', '若对预设也生效，预设里回环的过渡段会被侧向拉歪。'],
      ])]

b += [heading('五、已知但没修的 bug'),
      table([
          ['#', '现象', '我掌握的情况', '怀疑对象'],
          ['1', '拉远视角时画面闪白光', '用户看到并描述。我没有复现过：我的验证全是单帧截图，截不到闪烁，所以此前“验证通过”对它不成立', '按可能性排：①辉光阈值只比雪地亮度高 0.01（白天 0.93 对 0.92），拉远后雪原占满画面，某些角度越过阈值就整片泛白；②水面波纹层的太阳反光在拉远后像素间跳动；③辉光与抗锯齿缓冲组合的已知偶发问题。第一条是我这次引入的，嫌疑最大'],
          ['2', '手画的小圆圈回环，两趟轨道只隔约 3.2 m', '实测 minClear 3.2 m（改动前后相同）。我只保证了我的新改动没有让它更糟（加了互斥余量后为 3.17 m），没有修它本身', 'process2DTo3D 里回环的 Z 向错层是余弦渐变，在回环底部附近间距还很小；另外 Taubin 平滑会把小圆圈明显缩小'],
          ['3', '双回环预设中间山丘有约 −8 G 失重，经典预设驼峰约 −4.6 G', '原有问题，与本次改动无关，未处理', '山丘的原始参数'],
      ]),
      para('对 bug 1 我向用户提过两个问题，尚未得到回答：闪白是白天最明显还是黄昏/夜晚也有；是拉远过程中一直闪，还是停到某个距离后固定闪。')]

b += [heading('六、接下来建议改什么（P2 及补充，均未动手）'),
      table([
          ['方向', '具体做什么', '观感变化', '代价', '我的建议']),
      ])]
b[-1] = table([
    ['方向', '具体做什么', '观感变化', '代价', '我的建议'],
    ['A. 配色修正', '不升级 three.js，只把全部颜色按正确方式做色彩空间转换', '整体对比度和饱和度提升，影响最大。当前版本里颜色都没做转换，场景偏亮偏灰', '中；夜晚补光要重调，需整体回归', '先做'],
    ['B. 树和森林', '加 2~3 种针叶树变体，湖边放几棵近景大树', '近景不再全是同款锥体', '低', '第二步'],
    ['C. 列车', '底盘倒角，每节加 3~4 个低模乘客', '近景和追尾视角明显', '中', '第二步'],
    ['D. 地形', '湖岸近景加细节', '环绕时岸边不再是大块平面', '中高，要防穿地回归', '看情况'],
    ['E. 白天光照', '加强太阳和阴影对比，天空和云更通透', '白天第一眼更透', '低到中，主要靠调参', '先做'],
    ['F. 升级 three.js 到 r160+ 并开启色彩管理', '任务书 P2-4 原条目', '同 A，且是根治', '高；接口全部迁移，全部回归重做', '单独立项，不与 A 同做'],
    ['G. 小瑕疵', '热气球加缆绳，帆船帆加弧度', '细节', '低', '可做'],
])
b += [para('我的建议顺序：先修第五部分的 bug 1 和 bug 2，再做 A 和 E，然后 B、C。景色风格需要用户先定方向（偏写实通透，还是偏鲜艳卡通），或给参考图。')]

b += [heading('七、我没有验证过的东西（请交叉检查时重点看）'),
      table([
          ['#', '未验证项', '原因'],
          ['1', '跨帧的闪烁、抖动', '只有单帧截图'],
          ['2', 'HUD、按钮、提示气泡等界面层的效果', '截图只含 3D 画面'],
          ['3', '真实的鼠标拖动画线流程', '按元素点击超时，我改成直接往页面里灌笔迹数据并调用内部函数'],
          ['4', '窗口缩放后的表现', '只确认了尺寸跟着变，没实际拖动窗口'],
          ['5', '手机和较慢显卡上的帧率', '只在本机测过'],
          ['6', 'WebGL1 环境下的兼容性', '本机是 WebGL2'],
          ['7', '实际观感好坏', '我只能判断“没坏、数值合理”，不能替用户判断好不好看'],
      ])]

doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
       f'<w:document {NS}><w:body>' + ''.join(b) + '<w:sectPr/></w:body></w:document>')
ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', ct)
    z.writestr('_rels/.rels', rels)
    z.writestr('word/document.xml', doc)
import xml.dom.minidom as md
with zipfile.ZipFile(out_path) as z:
    assert z.testzip() is None
    d = z.read('word/document.xml').decode('utf-8')
    md.parseString(d)
    p, t = d.count('<w:p>'), d.count('<w:tbl>')
    assert p > 60 and t == 9, (p, t)
print(f'written: {out_path}\nsize: {out_path.stat().st_size} bytes; paragraphs: {p}; tables: {t}')
