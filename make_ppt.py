# -*- coding: utf-8 -*-
"""生成期末展示 PPT（8 分钟，约 11 页），每页备注即讲稿。

用 anaconda3 的 python-pptx；素材图来自 figures/（miniconda3 matplotlib 产物）。
风格：白底学术风，深蓝标题 #1F4E79、橙色强调 #C55A11。
"""
import re

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn

HERE = r"C:\Users\34098\Desktop\两资产组合分析"
OUT = HERE + r"\期末Project展示_B7两资产配置.pptx"

BLUE = RGBColor(0x1F, 0x4E, 0x79)
ORANGE = RGBColor(0xC5, 0x5A, 0x11)
DARK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x7F, 0x7F, 0x7F)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def set_run(run, text, size=18, bold=False, color=DARK, name="微软雅黑"):
    run.text = text
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = color
    f.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        e = rPr.find(qn(tag))
        if e is None:
            e = rPr.makeelement(qn(tag), {})
            rPr.append(e)
        e.set("typeface", name)


def set_baseline(run, val):
    """PowerPoint 真上标/下标：baseline 30000=上标，-25000=下标"""
    rPr = run._r.get_or_add_rPr()
    rPr.set("baseline", str(val))


def add_rich(p, text, size, bold, color):
    """把 text 拆成 run 序列：~x~ 为下标、^x^ 为上标，其余为普通文本"""
    for tok in re.split(r"(\^[^~]+?\^|~[^^]+?~)", text):
        if not tok:
            continue
        if tok.startswith("^") and tok.endswith("^") and len(tok) > 2:
            run = p.add_run()
            set_run(run, tok[1:-1], size, bold, color)
            set_baseline(run, 30000)
        elif tok.startswith("~") and tok.endswith("~") and len(tok) > 2:
            run = p.add_run()
            set_run(run, tok[1:-1], size, bold, color)
            set_baseline(run, -25000)
        else:
            set_run(p.add_run(), tok, size, bold, color)


def add_text(slide, x, y, w, h, items, align=PP_ALIGN.LEFT):
    """items: list of (text, size, bold, color, level, space_before)；text 支持 ~下标~ ^上标^"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        text, size, bold, color = it[:4]
        level = it[4] if len(it) > 4 else 0
        sp = it[5] if len(it) > 5 else None
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.level = level
        if sp:
            p.space_before = Pt(sp)
        add_rich(p, text, size, bold, color)
    return tb


def add_title_bar(slide, title, subtitle=None):
    """内容页标题：深蓝粗标题 + 橙色短线 + 可选副标题"""
    add_text(slide, 0.7, 0.35, 11.9, 0.8, [(title, 30, True, BLUE)])
    line = slide.shapes.add_shape(1, Inches(0.72), Inches(1.12), Inches(1.6), Pt(2.5))
    line.fill.solid(); line.fill.fore_color.rgb = ORANGE; line.line.fill.background()
    if subtitle:
        add_text(slide, 0.7, 1.25, 11.9, 0.5, [(subtitle, 14, False, GRAY)])


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def page_num(slide, n):
    add_text(slide, 12.4, 7.05, 0.8, 0.4, [(str(n), 11, False, GRAY)], align=PP_ALIGN.RIGHT)


# ---------- P1 封面 ----------
s = prs.slides.add_slide(BLANK)
add_text(s, 1.2, 1.9, 10.9, 1.6,
         [("鸡蛋别放一个篮子：", 40, True, BLUE),
          ("两样资产怎么搭配更稳？", 40, True, BLUE)], align=PP_ALIGN.CENTER)
line = s.shapes.add_shape(1, Inches(5.45), Inches(3.35), Inches(2.4), Pt(3))
line.fill.solid(); line.fill.fore_color.rgb = ORANGE; line.line.fill.background()
add_text(s, 1.2, 3.6, 10.9, 0.6,
         [("基于沪深300与上证国债指数 21 年数据的均值—方差分析", 18, False, DARK)],
         align=PP_ALIGN.CENTER)
add_text(s, 1.2, 5.2, 10.9, 1.0,
         [("组员：顾奕辰（2233210083）、陈卓然（2234210299）", 16, False, GRAY),
          ("概率论与数理统计 期末 Project · 选题 B7", 14, False, GRAY)],
         align=PP_ALIGN.CENTER)
add_notes(s, "开场30秒：一句话问题 + 今天用21年真实数据回答'分散投资到底值多少'。")

# ---------- P2 问题与背景 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "问题：相关性低，能把风险分散掉多少？")
add_text(s, 0.7, 1.7, 11.9, 1.6,
         [("给定股票与国债的历史收益，按什么比例 w 配置，才能在实现目标收益的同时把年化波动降到最低？",
           24, True, BLUE)], align=PP_ALIGN.CENTER)
add_text(s, 0.9, 3.7, 11.5, 3.0,
         [("▸ 投资者的钱主要去两个地方：股票（高收益高波动） vs 债券（低收益低波动）", 18, False, DARK, 0, 10),
          ("▸ “鸡蛋别放一个篮子”是常识，但篮子之间的距离——相关系数 ρ——才决定分散的效果", 18, False, DARK, 0, 10),
          ("▸ 2008 金融危机、2015 股灾：A 股大跌、国债走强 → 负相关是组合配置的基石", 18, False, DARK, 0, 10),
          ("▸ 本报告把“分散投资”翻译成可计算、可检验的期望与方差问题", 18, True, ORANGE, 0, 10)])
add_notes(s, "45秒：先讲故事再给公式。强调核心问题是'给定目标收益，最小化波动'。")
page_num(s, 2)

# ---------- P3 概率化表述 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "概率化表述：随机试验 → 随机向量 → 决策")
add_text(s, 0.9, 1.7, 11.5, 3.4,
         [("随机试验：从 2006–2026 全部交易日 Ω 中随机抽一天 ω，观测两指数日收益率 r~t~ = P~t~/P~t−1~ − 1",
           17, False, DARK, 0, 8),
          ("随机变量：X(ω) = (R~s~(ω), R~b~(ω))；组合收益  R~p~(w) = wR~s~ + (1−w)R~b~，w ∈ [0,1]",
           17, False, DARK, 0, 8),
          ("待估计：μ~s~, μ~b~, σ~s~, σ~b~, ρ（期望·标准差·相关系数，§4 随机向量）",
           17, False, DARK, 0, 8),
          ("决策：在 E[R~p~(w)] ≥ r~0~ 约束下求 σ~p~(w) = √Var(R~p~(w)) 最小点（§5.1）",
           17, False, DARK, 0, 8),
          ("数据：新浪财经公开指数，n = 5089 个交易日，脚本与种子公开可复现（§6.3 置信区间）",
           17, True, ORANGE, 0, 8)])
add_notes(s, "1分钟：把故事翻译成概率语言。强调5089个交易日样本、公开可复现。")
page_num(s, 3)

# ---------- P4 模型与方法 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "模型：两条公式 + 一个最优解")
add_text(s, 0.9, 1.65, 11.5, 3.6,
         [("① 组合期望（期望线性性）：  E[R~p~(w)] = w·μ~s~ + (1−w)·μ~b~", 20, True, BLUE, 0, 6),
          ("② 组合方差（协方差展开）：  Var(R~p~) = w^2^σ~s~^2^ + (1−w)^2^σ~b~^2^ + 2w(1−w)·ρ·σ~s~·σ~b~", 20, True, BLUE, 0, 6),
          ("③ 最小方差解：  w* = (σ~b~^2^ − ρσ~s~σ~b~) / (σ~s~^2^ + σ~b~^2^ − 2ρσ~s~σ~b~)", 20, True, BLUE, 0, 6),
          ("④ 分散化的数学来源：Var(R~p~) ≤ (wσ~s~+(1−w)σ~b~)^2^，ρ<1 时严格小于；ρ=−1 时存在 w 使方差为 0",
           17, False, DARK, 0, 6),
          ("方法：样本估计 → bootstrap 重采样 B=10000（95% CI）→ 蒙特卡洛 20 万次验证公式 → ρ=0 / ρ=0.9 反事实",
           17, False, DARK, 0, 6)])
add_notes(s, "1分钟：公式②是核心——交叉项 2w(1−w)ρσ_sσ_b 就是'篮子距离'的数学体现。")
page_num(s, 4)

# ---------- P5 假设清单 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "假设清单：每条都是可攻击的（提问靶子）")
add_text(s, 0.9, 1.7, 11.5, 4.8,
         [("H1  日收益独立同分布 —— 实际有波动聚集与厚尾（2008/2015/2020）", 18, False, DARK, 0, 10),
          ("H2  历史分布代表未来（平稳性）—— 子样本参数漂移较大", 18, False, DARK, 0, 10),
          ("H3  ρ 不随时间变化 —— 252 日滚动相关在 −0.41 ~ +0.21 间摆动 ← 最强假设", 18, True, ORANGE, 0, 10),
          ("H4  价格指数收益 ≈ 总收益 —— 未计股息与利息再投资，股票收益被低估", 18, False, DARK, 0, 10),
          ("H5  无交易成本税费、可任意比例、不可做空（w ∈ [0,1]）", 18, False, DARK, 0, 10)])
add_notes(s, "30秒主动亮靶子：老师最常问'你的假设什么情况下不成立'——答案就是 H1/H2/H3。")
page_num(s, 5)

# ---------- P6 参数估计 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "结果①：21 年的参数估计（95% bootstrap CI）")
add_text(s, 0.9, 1.8, 11.5, 3.8,
         [("沪深300（股票）：年化收益 10.33%  [−0.55%, 21.25%]　·　年化波动 25.12%", 20, True, BLUE, 0, 12),
          ("上证国债（债券）：年化收益  3.77%  [3.38%, 4.18%]　·　年化波动  0.91%", 20, True, DARK, 0, 12),
          ("相关系数：ρ^^^ = −0.064  [−0.102, −0.024] —— CI 不含 0，显著非正相关", 20, True, ORANGE, 0, 12),
          ("注意：股票收益 CI 极宽（近十年 A 股走平）——这是结论不确定性的主要来源", 16, False, GRAY, 0, 12)])
add_notes(s, "45秒：报数字带精度。诚实指出股票收益CI很宽——这会在结论页呼应。")
page_num(s, 6)

# ---------- P7 主图 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "结果②：均值—方差前沿（主图）")
s.shapes.add_picture(HERE + r"\figures\fig_frontier.png", Inches(1.35), Inches(1.35), width=Inches(8.6))
add_text(s, 10.15, 1.8, 2.6, 4.8,
         [("读图：", 16, True, BLUE, 0, 0),
          ("目标 7% → w = 0.492", 14, False, DARK, 0, 8),
          ("波动 12.35%", 14, True, ORANGE, 0, 4),
          ("比纯股低 50.8%", 14, True, ORANGE, 0, 4),
          ("收益仅少 31.7%", 14, True, ORANGE, 0, 4),
          ("反事实：高相关篮子 24.48%，几乎没分散", 13, False, GRAY, 0, 10)])
add_notes(s, "1分钟：主图三句话——前沿曲线、7%目标组合、反事实三角。")
page_num(s, 7)

# ---------- P8 反事实对比 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "结果③：同样 50/50，“篮子”选对了没有？")
add_text(s, 0.9, 1.8, 11.5, 4.4,
         [("实际股债 50/50（ρ^^^ = −0.064）：波动 12.54% —— 比纯股降了一半", 20, True, BLUE, 0, 12),
          ("假设 ρ = 0 的 50/50：波动 12.57% —— 负相关只额外贡献 0.03 个百分点", 20, False, DARK, 0, 12),
          ("换入高相关同类资产（ρ = 0.9）的 50/50：波动 24.48% —— 几乎等于没分散", 20, True, ORANGE, 0, 12),
          ("分散化收益主要来自低波动资产本身；篮子的低相关是必要条件（公式验证：MC 相对误差 0.57%）",
           17, False, GRAY, 0, 14)])
add_notes(s, "45秒：三个数字对比讲清楚'为什么必须是低相关篮子'。")
page_num(s, 8)

# ---------- P9 意外结果与局限 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "意外结果（如实报告）与局限")
add_text(s, 0.9, 1.6, 6.4, 4.8,
         [("▸ 最小方差组合 w* = 0.004 几乎全债：债券波动过低，最优解贴近边界、对参数极敏感", 15, False, DARK, 0, 8),
          ("▸ 2016–2026 子样本：股票 2.45% < 债券 3.92%，ρ^^^ = −0.125 —— 结论对窗口敏感（H2 受挑战）", 15, False, DARK, 0, 8),
          ("▸ 滚动 ρ 在 −0.41（2008）~ +0.21 间摆动，最新 +0.049 —— ρ 并非常数（H3 受挑战）", 15, False, DARK, 0, 8)])
s.shapes.add_picture(HERE + r"\figures\fig_rolling_corr.png", Inches(7.3), Inches(1.9), width=Inches(5.6))
add_notes(s, "45秒：主动承认'意外'——这是展示的加分点，说明结论是数据给的而不是编的。")
page_num(s, 9)

# ---------- P10 结论 ----------
s = prs.slides.add_slide(BLANK)
add_title_bar(s, "结论（三条，均可证伪）")
add_text(s, 0.9, 1.8, 11.5, 4.6,
         [("①  21 年股债日收益 ρ^^^ = −0.064，95% CI [−0.102, −0.024] 不含 0 —— 股债组合存在真实的分散化收益",
           18, True, BLUE, 0, 14),
          ("②  目标收益 7%：49.2% 股票 + 50.8% 国债 → 波动 12.35%，比全股低 50.8%，收益仅少 31.7%",
           18, True, BLUE, 0, 14),
          ("③  同样 50/50 换高相关资产（ρ=0.9）波动仍 24.48% —— “多买几样”≠分散，低相关才是关键",
           18, True, BLUE, 0, 14),
          ("模型何时失效：厚尾波动聚集（H1）、参数跨期漂移（H2）、ρ 时变（H3）——三者均已在数据中观察到",
           16, False, GRAY, 0, 14)])
add_notes(s, "45秒：三条结论各一句话，然后主动把'失效条件'摆出来，挡住一半提问。")
page_num(s, 10)

# ---------- P11 提问页 ----------
s = prs.slides.add_slide(BLANK)
add_text(s, 1.2, 2.3, 10.9, 1.2, [("谢谢，请提问", 44, True, BLUE)], align=PP_ALIGN.CENTER)
add_text(s, 1.2, 3.8, 10.9, 1.6,
         [("代码仓库：github.com/Gustar99/probability-final-b7（脚本 + 固定种子，可复现）", 16, False, GRAY),
          ("预备答案：H1（厚尾）→ 可用 t 分布重估；H2/H3（时变）→ 滚动估计或缩短窗口",
           16, False, GRAY)], align=PP_ALIGN.CENTER)
add_notes(s, "预留1分钟缓冲。若被问假设失效：H1→重尾改用t分布；H2/H3→参数时变是最大软肋，答案已备好。")
page_num(s, 11)

prs.save(OUT)
print("已生成", OUT)
print("页数:", len(prs.slides.__iter__.__self__._sldIdLst))
