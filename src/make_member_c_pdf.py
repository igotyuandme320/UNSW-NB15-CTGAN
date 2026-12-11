"""Create the measured, six-page Member C handoff and standalone figures."""
import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / 'results'
OUT = ROOT / 'output/pdf'
FIG = ROOT / 'output/figures'
URL = 'https://github.com/igotyuandme320/UNSW-NB15-CTGAN'
RELEASE = URL + '/releases/tag/member-c-handoff-v2'
NAVY = colors.HexColor('#17324d')
TEAL = colors.HexColor('#167b83')
PALE = colors.HexColor('#eef4f7')
GRAY = colors.HexColor('#53616e')
WIDTH = A4[0] - 84

def read(name):
    with open(R / name, newline='') as f:
        return list(csv.DictReader(f))

def js(name):
    return json.loads((R / name).read_text())

def pct(value, digits=2):
    return f'{float(value)*100:.{digits}f}'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    font = Path('/Library/Fonts/Arial Unicode.ttf')
    if not font.exists():
        font = Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf')
    pdfmetrics.registerFont(TTFont('CJK', str(font)))
    pdfmetrics.registerFontFamily('CJK', normal='CJK', bold='CJK', italic='CJK', boldItalic='CJK')
    styles = {
        'body': ParagraphStyle('body', fontName='CJK', fontSize=9.5, leading=15, wordWrap='CJK', spaceAfter=8, textColor=NAVY),
        'small': ParagraphStyle('small', fontName='CJK', fontSize=8, leading=12, wordWrap='CJK', spaceAfter=6, textColor=GRAY),
        'title': ParagraphStyle('title', fontName='CJK', fontSize=23, leading=31, spaceAfter=12, textColor=NAVY),
        'h1': ParagraphStyle('h1', fontName='CJK', fontSize=17, leading=24, spaceAfter=13, textColor=NAVY),
        'h2': ParagraphStyle('h2', fontName='CJK', fontSize=12, leading=18, spaceBefore=9, spaceAfter=8, textColor=TEAL),
        'cell': ParagraphStyle('cell', fontName='CJK', fontSize=8, leading=11, wordWrap='CJK', textColor=NAVY),
        'th': ParagraphStyle('th', fontName='CJK', fontSize=8, leading=11, wordWrap='CJK', textColor=colors.white),
        'code': ParagraphStyle('code', fontName='Courier', fontSize=7.5, leading=11, textColor=NAVY),
    }
    story = []
    def p(text, style='body'):
        return Paragraph(text, styles[style])
    def add(text, style='body'):
        story.append(p(text, style))
    def table(rows, widths=None):
        cells = [[p(escape(str(x)), 'th' if i == 0 else 'cell') for x in row] for i, row in enumerate(rows)]
        t = Table(cells, colWidths=widths or [WIDTH/len(rows[0])]*len(rows[0]), repeatRows=1, hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,0),.6,NAVY),('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#ced9e0'))]))
        story.extend([t, Spacer(1,9)])
    def next_page(title):
        story.append(PageBreak())
        add(title, 'h1')

    comparison = read('four_method_comparison.csv')
    ct = next(row for row in comparison if row['Method']=='CTGAN')
    per = read('per_class_comparison.csv')
    own = [row for row in per if row['method']=='CTGAN']
    classes = [row['attack_cat'] for row in own]
    targets = ['Analysis','Backdoor','Shellcode','Worms']
    generation, sampling, timing = js('generation_status.json'), js('sampling.json'), js('timings.json')
    assert generation['quota_complete'] and generation['actual_synthetic_rows']==3992
    distribution = {r['attack_cat']: r for r in read('class_distribution.csv')}
    delta = read('ctgan_deltas.csv')
    by_delta = {r['baseline']: r for r in delta}
    worm = next(r for r in own if r['attack_cat']=='Worms')

    add('CTGAN 全配额实验交接', 'title')
    add('UNSW-NB15-CTGAN  |  MEMBER B - MEMBER C  |  v2  |  2026-12-12', 'small')
    add(f"四类新增配额已全部完成。CTGAN 的十类 Macro-F1 为 <b>{pct(ct['Macro F1'],4)}%</b>，高于 Original 和 SMOTENC，仍低于 Class Weight。四目标类平均 F1 为 {pct(ct['Target Four Mean F1'],4)}%，Worms 命中 {worm['hits']}/22。")
    cards = [[p('十类 Macro-F1','small'),p('Accuracy','small'),p('四目标平均 F1','small'),p('Worms 命中','small')], [p(f"<font size='21'>{pct(ct['Macro F1'])}%</font>"),p(f"<font size='21'>{pct(ct['Accuracy'])}%</font>"),p(f"<font size='21'>{pct(ct['Target Four Mean F1'])}%</font>"),p(f"<font size='21'>{worm['hits']}/22</font>")]]
    card = Table(cards,colWidths=[WIDTH/4]*4)
    card.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PALE),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    story.extend([card,Spacer(1,13)])
    add('01  配额与数据接口', 'h2')
    table([['类别','真实训练行','新增行','增强后行数']]+[[c,distribution[c]['Original'],distribution[c]['Synthetic'],distribution[c]['Augmented']] for c in targets], [145,120,120,WIDTH-385])
    add('合成表为 3,992 × 44；增强训练表为 144,166 × 44。全部原训练行按原序保留为 CSV 字节前缀，其余六类数量不变。42 个输入特征之外，仅有 attack_cat 和由实际类别派生的 label。')
    add('02  四方法统一评估（%）', 'h2')
    metrics = ['Accuracy','Macro Precision','Macro Recall','Macro F1','Weighted F1','Macro FPR']
    table([['方法','Acc.','Macro P','Macro R','Macro F1','Weight F1','Macro FPR']]+[[r['Method']]+[pct(r[k]) for k in metrics] for r in comparison],[91]+[(WIDTH-91)/6]*6)
    add(f"十类 Macro-F1 的未舍入差值：对 Original {float(by_delta['Original']['macro_f1_delta_percentage_points']):+.4f} pp；对 Class Weight {float(by_delta['Class Weight']['macro_f1_delta_percentage_points']):+.4f} pp；对 SMOTENC {float(by_delta['SMOTENC']['macro_f1_delta_percentage_points']):+.4f} pp。",'small')
    add('同一分组划分、同一预处理器、同一 RF；仅比较这一个固定种子。完整精度、召回率、F1、支持数和混淆矩阵见后页。', 'small')

    next_page('03  各类表现与四个目标类的得失')
    table([['类别','Precision %','Recall %','F1 %','支持数','命中数']]+[[r['attack_cat'],pct(r['precision']),pct(r['recall']),pct(r['f1-score']),int(float(r['support'])),r['hits']] for r in own],[133,76,76,76,75,WIDTH-436])
    add('目标类 F1 相对三组基线的变化（百分点）', 'h2')
    class_delta = read('target_class_deltas.csv')
    dlookup = {(r['attack_cat'],r['baseline']):float(r['f1_delta_pp']) for r in class_delta}
    table([['类别','对 Original','对 Class Weight','对 SMOTENC']]+[[c]+[f'{dlookup[c,b]:+.4f}' for b in ['Original','Class Weight','SMOTENC']] for c in targets],[139]+[(WIDTH-139)/3]*3)
    add('四目标类的等权平均 F1 提高，不代表十类 Macro-F1 必然超过类别权重方法。Worms 只有 22 个验证样本，一个命中改变 Recall 约 4.55 个百分点，需同时阅读误报、漏报和 F1。')
    add('A 的三组基线已用原保存的逐行预测重算，核对原始行序、摘要、十类指标、混淆矩阵与 comparison 表；本次没有替换 A 的基线训练结果。', 'small')

    cm_rows=read('ctgan/confusion_matrix.csv')
    matrix=np.array([[int(r[c]) for c in classes] for r in cm_rows])
    fig,ax=plt.subplots(figsize=(8.8,7.2),layout='constrained')
    ax.set_facecolor('#f1f4f6')
    im=ax.imshow(np.ma.masked_equal(matrix,0),cmap='Blues',norm=LogNorm(vmin=1,vmax=int(matrix.max())))
    ax.set_xticks(range(10),classes,rotation=45,ha='right',fontsize=8)
    ax.set_yticks(range(10),classes,fontsize=8)
    ax.set_xlabel('Predicted category');ax.set_ylabel('Actual category')
    for i in range(10):
        for j in range(10):
            ax.text(j,i,str(matrix[i,j]),ha='center',va='center',fontsize=7.3,color='white' if matrix[i,j]>500 else '#17324d')
    fig.colorbar(im,ax=ax,label='Count (log color scale)',shrink=.75)
    fig.savefig(FIG/'confusion_matrix_v2.png',dpi=190)
    fig.savefig(FIG/'confusion_matrix_v2.svg')
    svg=FIG/'confusion_matrix_v2.svg'
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    plt.close(fig)
    next_page('04  十类混淆矩阵')
    add('验证集 35,167 行，沿用 A 的原始行序。格内为真实计数；颜色使用对数刻度，便于同时显示常见类与稀有类。零值格仍标 0。','small')
    story.append(Image(str(FIG/'confusion_matrix_v2.png'),width=WIDTH,height=WIDTH*7.2/8.8))
    table([['真实目标类','命中 / 支持数','最常见误判类别','该误判行数']]+[[c,f"{int(matrix[classes.index(c),classes.index(c)])}/{int(matrix[classes.index(c)].sum())}",classes[int(np.argmax(np.where(np.arange(10)==classes.index(c),-1,matrix[classes.index(c)])))],int(np.max(np.where(np.arange(10)==classes.index(c),-1,matrix[classes.index(c)])))] for c in targets],[129,106,157,WIDTH-392])
    add('Macro FPR 按十类 one-vs-rest 计算：每类 FPR = FP / (FP + TN)，再对十类等权平均。它不是单个二分类正常流量误报率。','small')

    next_page('05  采样与样本质量')
    table([['类别','候选数 / 上限','标签命中','命中率 %','最终接收']]+[[r['attack_cat'],f"{r['candidates']:,} / {r['candidate_cap']:,}",r['label_hits'],f"{100*r['label_hits']/r['candidates']:.3f}",r['accepted']] for r in sampling['classes']],[106,150,78,85,WIDTH-419])
    add('接收依据始终是模型实际输出的 attack_cat。其他类别被拒收，不改成目标标签。数值字段先按预先规则修复，再补采；没有以验证预测好坏筛选合成行。','small')
    q=read('quality.csv')
    def aggregate(method,stage,key):
        return sum(int(r[key]) for r in q if r['method']==method and r['stage']==stage)
    groups=[('CTGAN 修复前','CTGAN','before_repair_paired_to_accepted'),('CTGAN 最终','CTGAN','after_repair_evaluated'),('SMOTENC 原样','SMOTENC','original_evaluated_by_A')]
    table([['样本','负包数/字节行','非整数行','内部重复余量','匹配真实训练行']]+[[label]+[aggregate(m,s,k) for k in ['negative_packet_byte_rows','noninteger_rows','synthetic_duplicate_excess','real_training_exact_matches']] for label,m,s in groups],[130,99,86,99,WIDTH-414])
    repair_rows=aggregate('CTGAN','before_repair_paired_to_accepted','semantic_bounds_violation_rows')
    add(f'最终 CTGAN 的缺失、非有限值、非法类别、负值、非整数计数检查均通过；但修复前 {repair_rows:,}/3,992 行存在语义越界，后处理影响不能忽略。整数检查容差 1e-6。内部重复和真实匹配仅比较 42 列输入。is_ftp_login 的训练取值 2、4 保留，经验最大值不当作字段定义上限。')
    freq=read('quality_distribution_distance.csv')
    tv={(r['method'],r['attack_cat'],r['feature']):float(r['total_variation_distance']) for r in freq}
    table([['类别','方法','Proto TV','Service TV','State TV']]+[[c,m]+[f'{tv[m,c,f]:.3f}' for f in ['proto','service','state']] for c in targets for m in ['CTGAN after','SMOTENC original']],[100,127]+[(WIDTH-227)/3]*3)
    add('TV 为同类真实训练数据与合成数据的频率总变差距离：0 相同，1 无重叠。包数和字节数的完整分位数见 quality_quantiles.csv。合法性通过并不能证明联合流量关系真实；SMOTENC 的后处理对照仅用于质检，未改变其基线分数。','small')

    next_page('06  复现接口与 Member C 接入')
    add(f'<a href="{RELEASE}" color="#167b83">下载 v2 Release：交接 ZIP、SHA256SUMS 和本 PDF</a>')
    table([['文件 / 目录','用途']]+[['payload/ctgan_synthetic.csv','3,992 × 44，直接交接的合成表'],['payload/ctgan_before_repair.csv','与接收样本逐行对应的修复前表'],['payload/predictions.csv','35,167 行：validation_row、Actual、Predicted'],['results/ 与 docs/','四方法对照、按类指标、质量、计时与方法说明'],['MANIFEST.csv / SHA256SUMS','包内文件哈希 / 整个下载包哈希']],[236,WIDTH-236])
    add('C 用 A 原包重建真实训练行前缀，并复用 A 的 feature_preprocessor.joblib；42 列输入转换为同序的 194 列。只需重跑 RF，无需重训 GAN。增强训练表、真实行和模型仍保存在本地，不在 Release 中。')
    command='''gh repo clone igotyuandme320/UNSW-NB15-CTGAN
cd UNSW-NB15-CTGAN
gh release download member-c-handoff-v2 \\
  --dir local/member_c_handoff
uv venv --python 3.12 .venv-eval
uv pip install --python .venv-eval/bin/python \\
  -r requirements-eval.lock
.venv-eval/bin/python src/member_c_handoff.py verify
.venv-eval/bin/python src/member_c_handoff.py evaluate \\
  --archive /path/to/GAN_NIDS_Member_A.zip'''
    story.extend([Preformatted(command,styles['code']),Spacer(1,12)])
    add('English method note', 'h2')
    add('One joint CTGAN was fitted on all 140,174 grouped training rows using 42 raw features plus the discrete attack class; the binary label was excluded. We retained the original seed-42, 50-epoch checkpoint (batch 500, pac 10). A verified generation-only adapter corrects CTGAN 0.12.1 named-condition offsets. Actual returned classes are filtered, field repairs are recorded, and all four fixed augmentation quotas are filled. The original fitted preprocessor produces 194 classifier features. A 100-tree random forest uses random_state=42, class_weight=None and n_jobs=-1. Metrics use the unchanged 35,167-row validation order. No official test data or validation-based model selection is used.','small')

    next_page('07  执行记录、修正说明与局限')
    add('采样修正与旧版保留', 'h2')
    add('CTGAN 0.12.1 的命名条件函数原先使用全零 matrix-start 数组。本模型 attack_cat 的条件块从 161 开始，旧函数却激活 proto 区域。训练采样函数使用正确 conditional-start 数组，因此保留原 50 轮权重；仅修正生成条件索引。回归测试先复现失败，再验证后续离散列、首列和训练条件不变。')
    add('修正后 20,000 个 Worms 候选得到 69 行。为完成本次要求，最终采样前将最低候选上限固定为 100,000；未按验证分数挑选预算、模型或样本。v1 原数据、指标和 Release 均保留为被替代版本；本 PDF 和 v2 Release 对应全配额最终结果。')
    table([['阶段','实测秒数']]+[[{'gan_training_seconds':'GAN 训练（原 50 轮）','sampling_seconds':'最终采样','quality_seconds':'质检与分布统计','transform_seconds':'下游特征转换','rf_training_seconds':'RF 训练','prediction_seconds':'RF 预测'}[k],f'{v:.4f}'] for k,v in timing.items()],[330,WIDTH-330])
    add('边界与局限', 'h2')
    audit=js('input_audit.json')
    add(f"训练/验证为 140,174 / 35,167 行，十类齐全，42 特征完全相同行交集为 0。训练中保留 {audit['train']['conflicting_label_groups']:,} 个标签冲突特征组（{audit['train']['rows_in_conflicting_label_groups']:,} 行），验证中保留 {audit['validation']['conflicting_label_groups']:,} 个（{audit['validation']['rows_in_conflicting_label_groups']:,} 行）。相同输入标签冲突限制可辨识性。")
    add('只有一个随机种子和一套固定配置，未估计置信区间；大量后处理及分布偏移限制样本代表性。Worms 支持数只有 22。MPS 与不同软件版本可能产生数值差异。四目标平均 F1 与十类 Macro-F1 应分别报告。')
    add('输入完整性（SHA-256）', 'h2')
    hashes=audit['hashes']
    story.append(Preformatted(f"train.csv\n{hashes['train']}\nvalidation.csv\n{hashes['validation']}",styles['code']))
    add('检查记录：results/verification.json、conditioning_audit.json；C 的独立重建与预测复核记录见 handoff/member_c/evaluation_check.json。所有行级文件均在本地或指定合成交接资产中，通过清单核验。','small')
    add(f'<a href="{URL}/blob/main/handoff/member_c/README.md" color="#167b83">交接文档与全部机器可读结果</a>','small')

    def decorate(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica',8)
        canvas.setFillColor(GRAY)
        canvas.drawString(42,A4[1]-28,'UNSW-NB15-CTGAN  |  MEMBER B - MEMBER C  |  v2')
        canvas.setStrokeColor(colors.HexColor('#ced9e0'))
        canvas.line(42,38,A4[0]-42,38)
        canvas.setFont('CJK',8)
        canvas.drawString(42,24,'2026-12-12  |  全配额实测交接  |  仅验证集评估')
        canvas.drawRightString(A4[0]-42,24,str(doc.page))
        canvas.restoreState()
    path=OUT/'Member_B_to_Member_C_CTGAN_v2.pdf'
    doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=49,bottomMargin=49,title='UNSW-NB15-CTGAN: Member B to Member C v2',author='Member B',subject='Full-quota measured CTGAN control and reproducible Member C handoff')
    doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
    print(path)

if __name__=='__main__':
    main()
