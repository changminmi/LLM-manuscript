# make_figures.py — generate all paper figures from the verified statistics.
# Figures: 图1 研究流程; 图2 总体评分(A)+临床可接受率(B); 图3 问题类别(A)+评价者职称(B)
import os
import io
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image

# ---- 字体：英文/数字 Times New Roman，中文回退到宋体（Songti SC）----
# 必须用真实字体名列表（而非通用族 "serif"）才能触发 matplotlib 的逐字形回退
import warnings
warnings.filterwarnings("ignore", message="Glyph .* missing from font")
plt.rcParams["font.family"] = ["Times New Roman", "Songti SC"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 11

OUT = os.path.dirname(os.path.abspath(__file__))
DB, DS = "#0072B2", "#E69F00"          # Okabe-Ito, colorblind-safe (Doubao / DeepSeek)
LDB, LDS = "Doubao", "DeepSeek"

def save(fig, name):
    base = os.path.splitext(name)[0]
    common = dict(bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT, base + ".pdf"), **common)                 # PDF 矢量（保持可缩放）
    # 先渲染到内存，统一转成 RGB（去掉 alpha 通道、合成到白底）——
    # 带 alpha 的位图（尤其 TIFF）在 Word 里常无法插入
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, **common)
    plt.close(fig)
    buf.seek(0)
    img = Image.open(buf).convert("RGB")
    img.save(os.path.join(OUT, base + ".png"), dpi=(300, 300))              # PNG 预览（RGB）
    img.save(os.path.join(OUT, base + ".tiff"), dpi=(300, 300),             # TIFF 投稿（RGB, Word 友好）
             compression="tiff_lzw")
    print("saved", base, "(png + pdf + tiff, RGB)")

# =========================================================================
# 图 1 研究流程图
# =========================================================================
def figure1():
    # 等比坐标系（86×110 对应 8.6×11.0 英寸），保证圆角与间距不被拉伸
    fig, ax = plt.subplots(figsize=(8.6, 11.0))
    ax.set_xlim(0, 86); ax.set_ylim(0, 110)
    ax.set_aspect("equal"); ax.axis("off")

    NAVY = "#2C3E50"

    def box(cx, cy, w, h, text, fc="#EAF2F8", ec=NAVY, fs=11):
        ax.add_patch(FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle="round,pad=0.3,rounding_size=1.2",
            linewidth=1.6, facecolor=fc, edgecolor=ec, zorder=2))
        ax.text(cx, cy, text, ha="center", va="center",
                fontsize=fs, color="#1A1A1A", zorder=3, linespacing=1.5)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=1,
                    arrowprops=dict(arrowstyle="-|>", mutation_scale=20,
                                    linewidth=1.7, color=NAVY,
                                    shrinkA=1, shrinkB=1))

    CX = 43
    # 指南金标准
    box(CX, 100, 78, 11,
        "《45 个问题》指南：45 个 Hp 临床问题\n"
        "（诊断 12 · 治疗 27 · 预防 6）＋ 专家解读（金标准）", fc="#D4E6F1")
    arrow(CX, 94.5, CX, 89)
    # 统一提问
    box(CX, 84, 64, 10,
        "统一中文提示词，逐题以「新建对话」提问\n（排除上下文记忆偏倚）", fc="#EAF2F8")
    arrow(CX, 79, 26, 71); arrow(CX, 79, 60, 71)
    # 两款模型并列
    box(26, 66, 30, 10, "Doubao-1.5-pro-32k\n（45 条回答）", fc="#D6EAF8", ec=DB)
    box(60, 66, 30, 10, "DeepSeek-V3\n（45 条回答）", fc="#FDEBD0", ec=DS)
    arrow(26, 61, CX, 53); arrow(60, 61, CX, 53)
    # 盲法评分
    box(CX, 47, 80, 12,
        "24 名医生盲法独立评分（高级职称 3 · 基层 21）\n"
        "四维度：准确性 1–5；全面性 / 可读性 / 可操作性 1–3", fc="#EAF2F8")
    arrow(CX, 41, CX, 35.5)
    # 配对数据
    box(CX, 31, 58, 9, "2160 条评分 ＝ 1080 个模型配对（数据无缺失）", fc="#D5F5E3")
    arrow(CX, 26.5, CX, 20)
    # 统计分析
    box(CX, 13, 82, 14,
        "统计分析\n· Wilcoxon 符号秩检验（模型间配对比较）\n"
        "· 亚组分析：问题类别 / 评价者职称\n· Kendall's W（评价者一致性）",
        fc="#EBF5FB", fs=10.5)

    save(fig, "figure1_flowchart.png")

# =========================================================================
# 图 2  A 总体评分(mean±SD)   B 临床可接受率(%, Wilson CI)
# =========================================================================
def figure2():
    dims = ["准确性", "全面性", "可读性", "可操作性"]
    db_m = [3.06, 1.66, 1.70, 1.66];  db_sd = [1.04, 0.64, 0.65, 0.66]
    ds_m = [3.50, 1.98, 1.91, 1.94];  ds_sd = [1.08, 0.65, 0.69, 0.68]
    x = np.arange(len(dims)); w = 0.38

    fig, (axA, axB) = plt.subplots(1, 2, figsize=(11.5, 4.8))

    # ---- A ----
    axA.bar(x - w/2, db_m, w, yerr=db_sd, capsize=4, color=DB, label=LDB,
            error_kw=dict(elinewidth=1, ecolor="#555"))
    axA.bar(x + w/2, ds_m, w, yerr=ds_sd, capsize=4, color=DS, label=LDS,
            error_kw=dict(elinewidth=1, ecolor="#555"))
    for i in range(len(dims)):
        axA.text(x[i]-w/2, db_m[i]+db_sd[i]+0.08, f"{db_m[i]:.2f}", ha="center", fontsize=8.5)
        axA.text(x[i]+w/2, ds_m[i]+ds_sd[i]+0.08, f"{ds_m[i]:.2f}", ha="center", fontsize=8.5)
        top = max(db_m[i]+db_sd[i], ds_m[i]+ds_sd[i]) + 0.45
        axA.plot([x[i]-w/2, x[i]+w/2], [top, top], color="#333", lw=1)
        axA.text(x[i], top+0.02, "***", ha="center", va="bottom", fontsize=12)
    axA.set_xticks(x); axA.set_xticklabels(dims)
    axA.set_ylabel("平均得分（mean ± SD）"); axA.set_ylim(0, 5.4)
    axA.set_title("A  四维度总体评分", loc="left", fontsize=12, fontweight="bold")
    axA.legend(frameon=False, loc="upper right")
    axA.spines[["top", "right"]].set_visible(False)

    # ---- B ----
    db_r = [34.1, 57.1, 59.0, 55.5]
    ds_r = [55.5, 77.7, 71.4, 73.9]
    db_lo = [31.3, 54.2, 56.0, 52.5]; db_hi = [37.0, 60.1, 61.9, 58.4]
    ds_lo = [52.5, 75.1, 68.6, 71.2]; ds_hi = [58.4, 80.1, 74.0, 76.4]
    db_err = [np.subtract(db_r, db_lo), np.subtract(db_hi, db_r)]
    ds_err = [np.subtract(ds_r, ds_lo), np.subtract(ds_hi, ds_r)]
    axB.bar(x - w/2, db_r, w, yerr=db_err, capsize=4, color=DB, label=LDB,
            error_kw=dict(elinewidth=1, ecolor="#555"))
    axB.bar(x + w/2, ds_r, w, yerr=ds_err, capsize=4, color=DS, label=LDS,
            error_kw=dict(elinewidth=1, ecolor="#555"))
    for i in range(len(dims)):
        axB.text(x[i]-w/2, db_hi[i]+1.2, f"{db_r[i]:.1f}", ha="center", fontsize=8.5)
        axB.text(x[i]+w/2, ds_hi[i]+1.2, f"{ds_r[i]:.1f}", ha="center", fontsize=8.5)
    axB.set_xticks(x); axB.set_xticklabels(
        ["准确性\n(≥4)", "全面性\n(≥2)", "可读性\n(≥2)", "可操作性\n(≥2)"])
    axB.set_ylabel("临床可接受率（%）"); axB.set_ylim(0, 100)
    axB.set_title("B  临床可接受率（Wilson 95% CI）", loc="left", fontsize=12, fontweight="bold")
    axB.legend(frameon=False, loc="upper left")
    axB.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()
    save(fig, "figure2_scores.png")

# =========================================================================
# 图 3  按问题类别(总分)    （评价者职称维度见图 4）
# =========================================================================
def figure3():
    fig, ax = plt.subplots(figsize=(7.0, 4.8))
    cats = ["诊断\n(n=12)", "治疗\n(n=27)", "预防\n(n=6)"]
    cdb_m = [8.10, 7.98, 8.46]; cdb_sd = [2.56, 2.50, 2.27]
    cds_m = [9.38, 9.21, 9.69]; cds_sd = [2.67, 2.46, 2.10]
    x = np.arange(len(cats)); w = 0.38
    ax.bar(x - w/2, cdb_m, w, yerr=cdb_sd, capsize=4, color=DB, label=LDB,
           error_kw=dict(elinewidth=1, ecolor="#555"))
    ax.bar(x + w/2, cds_m, w, yerr=cds_sd, capsize=4, color=DS, label=LDS,
           error_kw=dict(elinewidth=1, ecolor="#555"))
    for i in range(len(cats)):
        ax.text(x[i]-w/2, cdb_m[i]+cdb_sd[i]+0.15, f"{cdb_m[i]:.2f}", ha="center", fontsize=8.5)
        ax.text(x[i]+w/2, cds_m[i]+cds_sd[i]+0.15, f"{cds_m[i]:.2f}", ha="center", fontsize=8.5)
        top = max(cdb_m[i]+cdb_sd[i], cds_m[i]+cds_sd[i]) + 0.9
        ax.plot([x[i]-w/2, x[i]+w/2], [top, top], color="#333", lw=1)
        ax.text(x[i], top+0.05, "**", ha="center", va="bottom", fontsize=12)
    ax.set_xticks(x); ax.set_xticklabels(cats)
    ax.set_ylabel("总分（mean ± SD，4–14）"); ax.set_ylim(0, 15.5)
    ax.legend(frameon=False, loc="upper center", ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "figure3_category.png")

# =========================================================================
# 图 4  按评价者职称分层的四维度评分  A 高级职称  B 基层医生
# =========================================================================
def figure4():
    dims = ["准确性", "全面性", "可读性", "可操作性"]
    # 高级职称 (n=3, 135 配对)
    s_db_m = [2.84, 1.39, 1.50, 1.35]; s_db_sd = [0.92, 0.52, 0.53, 0.49]
    s_ds_m = [3.51, 1.89, 1.59, 1.63]; s_ds_sd = [1.15, 0.63, 0.70, 0.67]
    s_sig = ["***", "***", "ns", "***"]
    # 基层医生 (n=21, 945 配对)
    p_db_m = [3.09, 1.70, 1.72, 1.70]; p_db_sd = [1.05, 0.65, 0.66, 0.67]
    p_ds_m = [3.49, 1.99, 1.96, 1.98]; p_ds_sd = [1.07, 0.65, 0.68, 0.67]
    p_sig = ["***", "***", "***", "***"]
    x = np.arange(len(dims)); w = 0.38

    fig, (axA, axB) = plt.subplots(1, 2, figsize=(11.5, 4.8), sharey=True)

    def panel(ax, db_m, db_sd, ds_m, ds_sd, sig, title):
        ax.bar(x - w/2, db_m, w, yerr=db_sd, capsize=4, color=DB, label=LDB,
               error_kw=dict(elinewidth=1, ecolor="#555"))
        ax.bar(x + w/2, ds_m, w, yerr=ds_sd, capsize=4, color=DS, label=LDS,
               error_kw=dict(elinewidth=1, ecolor="#555"))
        for i in range(len(dims)):
            ax.text(x[i]-w/2, db_m[i]+db_sd[i]+0.07, f"{db_m[i]:.2f}", ha="center", fontsize=8)
            ax.text(x[i]+w/2, ds_m[i]+ds_sd[i]+0.07, f"{ds_m[i]:.2f}", ha="center", fontsize=8)
            top = max(db_m[i]+db_sd[i], ds_m[i]+ds_sd[i]) + 0.42
            ax.plot([x[i]-w/2, x[i]+w/2], [top, top], color="#333", lw=1)
            if sig[i] == "ns":
                ax.text(x[i], top+0.10, "ns", ha="center", va="bottom", fontsize=9)
            else:
                ax.text(x[i], top+0.02, sig[i], ha="center", va="bottom", fontsize=12)
        ax.set_xticks(x); ax.set_xticklabels(dims)
        ax.set_ylim(0, 5.7)
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
        ax.legend(frameon=False, loc="upper right")
        ax.spines[["top", "right"]].set_visible(False)

    panel(axA, s_db_m, s_db_sd, s_ds_m, s_ds_sd, s_sig, "A  高级职称医师（n = 3）")
    panel(axB, p_db_m, p_db_sd, p_ds_m, p_ds_sd, p_sig, "B  基层医生（n = 21）")
    axA.set_ylabel("平均得分（mean ± SD）")
    fig.tight_layout()
    save(fig, "figure4_byrole_dims.png")


if __name__ == "__main__":
    figure1(); figure2(); figure3(); figure4()
    print("done")
