"""Seven-page report-writer handoff, generated only from measured Session 7 tables."""
import csv,json,os
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer,PageBreak,Image,Preformatted

S=Path(__file__).resolve().parents[1]
R=S/'results';OUT=S/'output';FIG=OUT/'figures'
METHODS=json.loads((S/'config/protocol.json').read_text())['methods']
NAVY=colors.HexColor('#17324d');TEAL=colors.HexColor('#137f83');LIGHT=colors.HexColor('#eff4f7');W=A4[0]-84

def read(name):
    with open(R/name,newline='') as f:return list(csv.DictReader(f))
def js(name):return json.loads((R/name).read_text())
def main():
    OUT.mkdir(exist_ok=True);FIG.mkdir(exist_ok=True)
    font=Path(os.environ.get('SESSION7_CJK_FONT','/Library/Fonts/Arial Unicode.ttf'))
    if not font.is_file():
        raise FileNotFoundError('Set SESSION7_CJK_FONT to a local Chinese TrueType font before building the PDF.')
    pdfmetrics.registerFont(TTFont('S7CJK',str(font)))
    pdfmetrics.registerFontFamily('S7CJK',normal='S7CJK',bold='S7CJK',italic='S7CJK',boldItalic='S7CJK')
    styles={k:ParagraphStyle(k,fontName='S7CJK',fontSize=size,leading=lead,textColor=NAVY,wordWrap='CJK',spaceAfter=gap) for k,size,lead,gap in [('body',9.2,14,8),('small',7.8,11.5,6),('title',22,29,14),('h1',16,22,13),('h2',11.5,17,9),('cell',7.7,11,0),('th',7.7,11,0)]}
    styles['h2'].textColor=TEAL;styles['th'].textColor=colors.white
    story=[]
    def p(text,style='body'):return Paragraph(text,styles[style])
    def add(text,style='body'):story.append(p(text,style))
    def nextpage(title):story.append(PageBreak());add(title,'h1')
    def table(rows,widths=None):
        t=Table([[p(escape(str(c)),'th' if i==0 else 'cell') for c in row] for i,row in enumerate(rows)],colWidths=widths or [W/len(rows[0])]*len(rows[0]),repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT]),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#ced9e0'))]))
        story.extend([t,Spacer(1,8)])
    means=read('mean_std.csv');runs=read('all_runs.csv');deltas=read('paired_deltas.csv');classes=read('all_per_class.csv')
    def m(split,method):return next(x for x in means if x['split']==split and x['method']==method)
    def value(x,key):return f"{float(x[key])*100:.3f} ± {float(x[key+' std'])*100:.3f}"
    primary=m('test_no_overlap','Log IF5');base=m('test_no_overlap','CTGAN v2')
    change=(float(primary['Macro F1'])-float(base['Macro F1']))*100
    val=m('validation','Log IF5');valbase=m('validation','CTGAN v2')
    valchange=(float(val['Macro F1'])-float(valbase['Macro F1']))*100
    add('Session 7 改进实验交接','title')
    add('UNSW-NB15-CTGAN | 报告撰写人与最终展示使用 | 2026-12-18','small')
    add(f"预设组合改进为 Log IF5。验证集十类 Macro-F1 为 <b>{value(val,'Macro F1')}%</b>，比 CTGAN v2 变化 <b>{valchange:+.3f} 个百分点</b>；无重叠官方测试集为 <b>{value(primary,'Macro F1')}%</b>，变化 <b>{change:+.3f} 个百分点</b>。两套数据上的效果不一致，不能概括为全面提升。")
    add('类别加权基线仍在两套数据上取得最高 Macro-F1。消融中 log 表示的测试结果较好，IF 排序未呈现稳定收益；这些是本次固定检查点上的观察，不能据此事后替换预设主方案。','small')
    add('三次重复只更换下游 RF 种子。每种表示只有一个 seed=42 的 GAN，不应把这些标准差写成 GAN 稳定性或置信区间。')
    add('研究问题与两项改进','h2')
    add('Session 6 的接收样本中约 96.5% 需语义修复，部分协议、服务和状态频率偏移明显。本轮检验：非负数值的 log1p 表示，以及仅用真实训练数据拟合的 Isolation Forest 类内排序，能否改善相同增强数量下的检测效果。')
    table([['生成表示','共享候选池内随机选样','共享候选池内 IF 排序'],['原始数值坐标','Raw random5','Raw IF5'],['37 列 log1p 坐标','Log random5','Log IF5（预设主方案）']],[145,(W-145)/2,(W-145)/2])
    add('所有四组新方案每类先获得五倍候选，再选取相同配额；随机和排序使用同一候选池。原始数据、类别权重、SMOTENC 和 CTGAN v2 保留为对照。')
    table([['类别','新增配额','增强后该类行数'],['Analysis','1577','3154'],['Backdoor','1403','2806'],['Shellcode','904','1808'],['Worms','108','216']],[175,160,W-335])
    add('每个增强训练集共 144,166 行，真实训练 140,174 行保持不变。验证集 35,167 行；无重叠官方测试集 73,791 行。没有使用官方测试集拟合、生成、排序或调整参数。','small')

    nextpage('统一评估结果与重复性')
    for split,title in [('validation','验证集'),('test_no_overlap','无重叠官方测试集')]:
        add(title+'：三个 RF 种子的均值 ± 总体标准差（%）','h2')
        table([['方法','十类 Macro-F1','四目标平均 F1','Accuracy']]+[[method,value(m(split,method),'Macro F1'),value(m(split,method),'Target Four Mean F1'),f"{float(m(split,method)['Accuracy'])*100:.3f}"] for method in METHODS],[123,141,150,W-414])
    add('标准差使用 ddof=0；RF random_state 为 42、43、44。历史四组 seed=42 模型复用已发布模型，并核对验证集所有预测；另外两个 RF 种子重新拟合。原始指标和新种子均值应分别标注。','small')
    add('验证集在 Session 6 已被查看，本轮不是新的盲测验证集。所有 Session 7 方案预先固定并全部报告；在模型冻结后才评估独立的 test_no_overlap。不得根据该测试结果继续调参后仍将其称为未使用的测试集。','small')

    nextpage('消融与效应归因')
    contrasts=[('Raw IF5','Raw random5'),('Log IF5','Log random5'),('Log random5','Raw random5'),('Log IF5','Raw IF5')]
    table([['对比','划分','Macro-F1 差值 pp','3 个种子中提升数']]+[[a+' - '+b,split,f"{float(d['mean_delta_pp']):+.3f}",d['positive_seed_count']] for a,b in contrasts for split in ['validation','test_no_overlap'] for d in deltas if d['method']==a and d['baseline']==b and d['split']==split and d['metric']=='Macro F1'],[204,107,117,W-428])
    add('前两项隔离同一生成器、同一池下的选样变化；后两项比较不同数值表示。CTGAN v2 与 Raw random5 还改变了候选池构造和去重，不能把它们的差异全部归因于 IF。','small')
    fig,axes=plt.subplots(1,2,figsize=(10.5,4.5),layout='constrained')
    for ax,split,title in zip(axes,['validation','test_no_overlap'],['Validation','Test without overlap']):
        ys=[float(m(split,n)['Macro F1'])*100 for n in METHODS];sd=[float(m(split,n)['Macro F1 std'])*100 for n in METHODS]
        ax.barh(np.arange(8),ys,xerr=sd,color=['#788b9c']*4+['#47a5a6','#167b83','#89b8d5','#17324d'],capsize=2)
        ax.set_yticks(np.arange(8),METHODS,fontsize=8);ax.invert_yaxis();ax.set_xlabel('Macro F1 (%)');ax.set_title(title);ax.grid(axis='x',alpha=.2)
    fig.savefig(FIG/'macro_f1.png',dpi=180);fig.savefig(FIG/'macro_f1.svg');plt.close(fig)
    svg=FIG/'macro_f1.svg';svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    story.append(Image(str(FIG/'macro_f1.png'),width=W,height=W*4.5/10.5))
    add('误差线仅表示固定合成集下的 RF 种子差异，不是生成器跨训练重复的不确定性。','small')

    nextpage('类别表现与 Worms 样本数')
    selected=[x for x in classes if x['split']=='test_no_overlap' and x['method']=='Log IF5' and int(x['rf_seed'])==42]
    table([['Log IF5 测试集 seed42','Precision %','Recall %','F1 %','支持数','命中数']]+[[r['attack_cat']]+[f'{float(r[k])*100:.2f}' for k in ['precision','recall','f1-score']]+[str(int(float(r['support']))),r['TP']] for r in selected],[140,76,76,76,72,W-440])
    add('Worms：每个 RF 种子的命中数 / 支持数','h2')
    worms=read('worms_all_runs.csv')
    table([['方法','验证集 42 / 43 / 44','官方测试 42 / 43 / 44']]+[[method]+['; '.join(f"{r['TP']}/{int(float(r['support']))}" for r in worms if r['method']==method and r['split']==split) for split in ['validation','test_no_overlap']] for method in METHODS],[133,(W-133)/2,(W-133)/2])
    add('Worms 在验证集仅 22 行，增加或减少少量命中会显著改变 Recall 和 F1。不同方法可能在少数类 Precision、Recall 与总体表现之间权衡；十类指标、四目标平均指标和具体支持数应同时呈现。','small')
    pc=read('per_class_mean.csv')
    def cf(method,cat):return float(next(r['f1-score'] for r in pc if r['split']=='test_no_overlap' and r['method']==method and r['attack_cat']==cat))*100
    changes='；'.join(f"{cat} {(cf('Log IF5',cat)-cf('CTGAN v2',cat)):+.3f} pp" for cat in ['Analysis','Backdoor','Shellcode','Worms'])
    add('主方案相对 CTGAN v2 的测试集 F1 差值（三 RF 种子均值）：'+changes+'。总体指标应结合各类得失解释。','small')

    nextpage('样本质量与多样性')
    quality=read('quality.csv')
    def total(method,stage,key):return sum(int(r[key]) for r in quality if r['method']==method and r['stage']==stage)
    arms=['Raw random5','Raw IF5','Log random5','Log IF5']
    table([['方案','最终非有限行','最终非整数行','重复余量','真实训练匹配']]+[[n]+[total(n,'final',k) for k in ['nonfinite_numeric_rows','noninteger_rows','synthetic_duplicate_excess','real_training_exact_matches']] for n in arms],[139]+[(W-139)/4]*4)
    add('两种选择器共同执行真实特征匹配与合成重复排除。因此零重复是实验规则的结果，不能单独作为 IF 的改进证据。原始 log 表示的计数在逆变换后为连续值，按字段语义取整；原始非整数比例不宜与 raw 编码直接比较。')
    freq=read('categorical_distribution.csv')
    rows=[['方案','类别','Proto TV','Service TV','State TV']]
    for n in arms:
        for cat in ['Analysis','Backdoor','Shellcode','Worms']:
            vals=[next(float(r['TV']) for r in freq if r['method']==n and r['attack_cat']==cat and r['feature']==col) for col in ['proto','service','state']]
            rows.append([n,cat]+[f'{v:.3f}' for v in vals])
    table(rows,[130,105]+[(W-235)/3]*3)
    add('TV 为同类真实训练与合成频率的总变差距离，0 相同、1 无重叠。完整类别熵和包数/字节分位数附在 CSV。IF 分数提高是排序必然现象；是否更贴近真实分布、是否丢失稀有模式，应从这些独立诊断和下游结果判断。','small')

    nextpage('执行成本与可复现交接')
    log=js('log_training.json');env=js('log_training_environment.json')
    fit_total=sum(float(r['fit_seconds']) for r in read('rf_training_times.csv') if r['fit_seconds'])
    predict_total=sum(float(r['prediction_seconds']) for r in runs)
    table([['项目','实际记录'],['新 log CTGAN','50 epochs; '+f"{log['seconds']:.2f} s"],['设备',env['device']],['Raw 5x 生成与排序',f"{js('raw_sampling.json')['seconds']:.2f} s"],['Log 5x 生成与排序',f"{js('log_sampling.json')['seconds']:.2f} s"],['质检复核',f"{js('quality_timing.json')['seconds']:.2f} s（同一固定审计重跑）"],['20 次新 RF 拟合合计',f'{fit_total:.2f} s；另 4 个历史模型缓存复用'],['48 次预测合计',f'{predict_total:.2f} s'],['特征转换','A 的已拟合预处理器，原序 194 列']],[225,W-225])
    add('原 raw CTGAN 的 50 轮训练属于 Session 6 已发生成本，和新训练成本分开记录。池生成计时包含接收、文件输出及类内 IF 拟合；RF 拟合与模型保存计时见 rf_training_times.csv，缓存加载不当作新训练。')
    table([['文件','供报告撰写人使用的内容'],['results/all_runs.csv','8 方法 × 3 RF 种子 × 2 划分的全部指标'],['results/mean_std.csv / paired_deltas.csv','均值、标准差、同种子配对百分点差'],['results/all_per_class.csv / worms_all_runs.csv','十类指标、FPR 与 Worms 原始命中数'],['results/quality.csv / categorical_distribution.csv','质检、类别分布与熵；另附包数/字节分位数'],['docs/ENGLISH_METHOD.md','可直接引用的英文方法段落与参考文献'],['docs/PRESENTATION_15MIN.md','十五分钟展示结构与时间分配'],['results/delivery_manifest.csv','本地模型、原始输出、合成表和预测的 SHA-256 清单']],[235,W-235])
    code='''# Repository root; A archive is supplied separately
bash session7/run.sh /path/to/GAN_NIDS_Member_A.zip

# Existing synthetic records can refit the frozen RF protocol;
# keep A's original feature_preprocessor.joblib and row order.'''
    story.append(Preformatted(code,ParagraphStyle('code',fontName='Courier',fontSize=7.5,leading=11)))
    add('本地完整增强训练表包含真实流量行，不进入公开 Git 或 Release。交接包提供选中合成行、标签预测、配置与汇总，报告撰写人使用 A 原包重建训练集。','small')

    nextpage('报告结论边界与英文方法摘要')
    add('可以写入最终报告的范围','h2')
    add('本轮是固定协议下的改进尝试及消融研究。应同时展示全部八组结果；Log IF5 为预设主方案，即使其他方案数值更高也不能事后替换成“预设改进”。三个 RF 种子不足以支持统计显著性或 GAN 训练稳定性结论。')
    add('训练数据中的组内重复和标签冲突保持原样；官方测试清理版本仅排除了与原真实训练加验证的精确 42 特征重叠。它仍是公开基准数据集，不等同于真实部署和新的外部采集数据。排序可能偏好常见模式，数值 log 表示和大量后处理也可能损害类别关系。')
    add('若跨环境重训出现不同预测，应先核对原始与合成文件哈希、预处理器、转换矩阵、行序和 RF 全部参数。此前 C 描述的 Linux 复训没有原始文件可核验，本实验不把其口头分数作为新基线。')
    add('English method summary','h2')
    english=(S/'docs/ENGLISH_METHOD.md').read_text().split('\n\n')[1]
    add(escape(english),'small')
    add('References','h2')
    add('Xu et al. Modeling Tabular Data using Conditional GAN. NeurIPS 2019.\nhttps://proceedings.neurips.cc/paper_files/paper/2019/hash/254ed7d2de3b23ab10936522dd547b78-Abstract.html','small')
    add('Liu, Ting and Zhou. Isolation Forest. ICDM 2008. DOI: 10.1109/ICDM.2008.17.','small')
    def decorate(c,d):
        c.saveState();c.setFont('Helvetica',8);c.setFillColor(NAVY);c.drawString(42,A4[1]-28,'UNSW-NB15-CTGAN | SESSION 7 | REPORT WRITER HANDOFF');c.setStrokeColor(colors.HexColor('#ced9e0'));c.line(42,37,A4[0]-42,37);c.setFont('S7CJK',8);c.drawString(42,23,'2026-12-18 | 全部预设方案实测结果 | 验证集与无重叠官方测试');c.drawRightString(A4[0]-42,23,str(d.page));c.restoreState()
    path=OUT/'Session7_Report_Writer_Handoff.pdf'
    SimpleDocTemplate(str(path),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=49,bottomMargin=49,title='Session 7 CTGAN improvement experiments and report handoff',author='Member B').build(story,onFirstPage=decorate,onLaterPages=decorate)
    print(path)

if __name__=='__main__':main()
