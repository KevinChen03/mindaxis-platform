# src/questionnaires.py
"""
Questionnaire registry and scoring engine for the assessment agent.

Design notes for production use:
- Bundled instruments are limited to public-domain/free-to-distribute screeners
  or original brief screeners created for this product.
- Proprietary instruments are represented as licensed-result entry forms. This
  keeps the workflow clinically useful without copying protected test items.
- Scores are screening/monitoring aids, not diagnoses. Final interpretation
  must consider interview data, functional impairment, culture/language, medical
  conditions, medications, and risk context.
"""

from __future__ import annotations

from typing import Any, Optional, Union


LIKERT_0_3_2W = [
    {"label": "完全没有 (0分)", "value": 0},
    {"label": "有几天 (1分)", "value": 1},
    {"label": "一半以上的天数 (2分)", "value": 2},
    {"label": "几乎每天 (3分)", "value": 3},
]

LIKERT_0_4_DISTRESS = [
    {"label": "没有困扰 (0分)", "value": 0},
    {"label": "轻度困扰 (1分)", "value": 1},
    {"label": "中度困扰 (2分)", "value": 2},
    {"label": "明显困扰 (3分)", "value": 3},
    {"label": "极度困扰 (4分)", "value": 4},
]

LIKERT_1_5_AGREE = [
    {"label": "非常不同意 (1分)", "value": 1},
    {"label": "比较不同意 (2分)", "value": 2},
    {"label": "不确定/一般 (3分)", "value": 3},
    {"label": "比较同意 (4分)", "value": 4},
    {"label": "非常同意 (5分)", "value": 5},
]

YES_NO = [
    {"label": "否", "value": 0},
    {"label": "是", "value": 1},
]


def q(
    item_id: str,
    text: str,
    *,
    dimension: Optional[str] = None,
    reverse: bool = False,
    options: Optional[list[dict[str, Any]]] = None,
    weight: int = 1,
    cluster: Optional[str] = None,
) -> dict[str, Any]:
    item = {
        "id": item_id,
        "text": text,
        "reverse": reverse,
        "weight": weight,
    }
    if dimension:
        item["dimension"] = dimension
    if cluster:
        item["cluster"] = cluster
    if options:
        item["options"] = options
    return item


def manual_field(
    field_id: str,
    label: str,
    *,
    minimum: float = 0,
    maximum: float = 100,
    step: float = 1,
    help_text: str = "",
    required: bool = True,
) -> dict[str, Any]:
    return {
        "id": field_id,
        "label": label,
        "type": "number",
        "min": minimum,
        "max": maximum,
        "step": step,
        "help": help_text,
        "required": required,
    }


def text_field(field_id: str, label: str, *, help_text: str = "", required: bool = False) -> dict[str, Any]:
    return {
        "id": field_id,
        "label": label,
        "type": "textarea",
        "help": help_text,
        "required": required,
    }


PHQ9_ITEMS = [
    q("phq9_1", "做事时提不起劲或没有兴趣"),
    q("phq9_2", "感到心情低落、沮丧或绝望"),
    q("phq9_3", "入睡困难、睡不安稳，或睡眠过多"),
    q("phq9_4", "感觉疲倦或没有活力"),
    q("phq9_5", "食欲不振或吃太多"),
    q("phq9_6", "觉得自己很糟，或觉得自己很失败，或让自己/家人失望"),
    q("phq9_7", "难以集中注意力，例如看报纸或看电视时"),
    q("phq9_8", "动作或说话慢到别人可能注意到；或相反，烦躁坐立不安、动来动去"),
    q("phq9_9", "想到不如死了算了，或用某种方式伤害自己"),
]

GAD7_ITEMS = [
    q("gad7_1", "感到紧张、焦虑或急切"),
    q("gad7_2", "不能停止或控制担忧"),
    q("gad7_3", "对各种各样的事情担忧过多"),
    q("gad7_4", "很难放松下来"),
    q("gad7_5", "坐立不安，以至于难以安静坐着"),
    q("gad7_6", "变得容易烦恼或急躁"),
    q("gad7_7", "感到好像会有可怕的事情发生"),
]

PCL5_ITEMS = [
    q("pcl5_1", "反复、令人困扰且不想要的创伤记忆", cluster="B"),
    q("pcl5_2", "与创伤有关的反复噩梦", cluster="B"),
    q("pcl5_3", "感觉创伤事件仿佛再次发生", cluster="B"),
    q("pcl5_4", "接触创伤提醒物时出现强烈痛苦", cluster="B"),
    q("pcl5_5", "接触创伤提醒物时出现明显身体反应", cluster="B"),
    q("pcl5_6", "回避与创伤有关的记忆、想法或感受", cluster="C"),
    q("pcl5_7", "回避会让你想起创伤的人、地点、谈话或情境", cluster="C"),
    q("pcl5_8", "难以记起创伤事件的重要部分", cluster="D"),
    q("pcl5_9", "对自己、他人或世界产生强烈负面信念", cluster="D"),
    q("pcl5_10", "因创伤事件或其后果责怪自己或他人", cluster="D"),
    q("pcl5_11", "持续出现恐惧、内疚、羞耻、愤怒等负面情绪", cluster="D"),
    q("pcl5_12", "对过去喜欢的活动明显失去兴趣", cluster="D"),
    q("pcl5_13", "感觉与他人疏远或隔离", cluster="D"),
    q("pcl5_14", "难以体验积极情绪", cluster="D"),
    q("pcl5_15", "易怒、愤怒爆发或攻击性行为", cluster="E"),
    q("pcl5_16", "鲁莽或自我破坏行为", cluster="E"),
    q("pcl5_17", "过度警觉或总是在防备", cluster="E"),
    q("pcl5_18", "容易受到惊吓", cluster="E"),
    q("pcl5_19", "注意力难以集中", cluster="E"),
    q("pcl5_20", "入睡困难或睡眠不稳", cluster="E"),
]

BIG_FIVE_ITEMS = [
    q("bf_e1", "我在社交场合通常很健谈。", dimension="extraversion"),
    q("bf_e2", "我能比较快地让气氛活跃起来。", dimension="extraversion"),
    q("bf_e3", "我通常比较安静。", dimension="extraversion", reverse=True),
    q("bf_e4", "我不太主动开口。", dimension="extraversion", reverse=True),
    q("bf_a1", "我会体贴他人的感受。", dimension="agreeableness"),
    q("bf_a2", "我愿意相信多数人是善意的。", dimension="agreeableness"),
    q("bf_a3", "我有时会对别人比较冷淡。", dimension="agreeableness", reverse=True),
    q("bf_a4", "我容易挑剔他人。", dimension="agreeableness", reverse=True),
    q("bf_c1", "我做事有条理。", dimension="conscientiousness"),
    q("bf_c2", "我会尽量按时完成承诺的任务。", dimension="conscientiousness"),
    q("bf_c3", "我经常把东西放得很乱。", dimension="conscientiousness", reverse=True),
    q("bf_c4", "我容易拖延重要事情。", dimension="conscientiousness", reverse=True),
    q("bf_n1", "我容易感到紧张或不安。", dimension="neuroticism"),
    q("bf_n2", "我常担心事情会变糟。", dimension="neuroticism"),
    q("bf_n3", "我的情绪通常很稳定。", dimension="neuroticism", reverse=True),
    q("bf_n4", "压力下我也能保持镇定。", dimension="neuroticism", reverse=True),
    q("bf_o1", "我有丰富的想象力。", dimension="openness"),
    q("bf_o2", "我喜欢接触新观点或新体验。", dimension="openness"),
    q("bf_o3", "我不太喜欢抽象思考。", dimension="openness", reverse=True),
    q("bf_o4", "我更偏好熟悉和固定的做法。", dimension="openness", reverse=True),
]

HEXACO_ITEMS = [
    q("hx_h1", "即使没人知道，我也不愿占小便宜。", dimension="honesty_humility"),
    q("hx_h2", "为了获得好处，我可能会夸大事实。", dimension="honesty_humility", reverse=True),
    q("hx_h3", "我不喜欢利用别人来达到目的。", dimension="honesty_humility"),
    q("hx_h4", "只要结果有利，我有时会隐藏关键信息。", dimension="honesty_humility", reverse=True),
    q("hx_e1", "面对压力时，我容易感到脆弱。", dimension="emotionality"),
    q("hx_e2", "我常担心亲近的人会遇到危险。", dimension="emotionality"),
    q("hx_e3", "遇到问题时我很少害怕。", dimension="emotionality", reverse=True),
    q("hx_e4", "我通常不太需要他人的情感支持。", dimension="emotionality", reverse=True),
    q("hx_x1", "我喜欢在人群中表达自己。", dimension="extraversion"),
    q("hx_x2", "我对陌生社交场合比较有信心。", dimension="extraversion"),
    q("hx_x3", "我常把自己放在人群边缘。", dimension="extraversion", reverse=True),
    q("hx_x4", "我不太愿意成为关注焦点。", dimension="extraversion", reverse=True),
    q("hx_a1", "即使被冒犯，我也愿意尝试理解对方。", dimension="agreeableness"),
    q("hx_a2", "我通常能放下怨气。", dimension="agreeableness"),
    q("hx_a3", "别人犯错时，我很难不生气。", dimension="agreeableness", reverse=True),
    q("hx_a4", "我倾向于坚持让对方承认错误。", dimension="agreeableness", reverse=True),
    q("hx_c1", "我会认真检查细节。", dimension="conscientiousness"),
    q("hx_c2", "我喜欢有计划地推进任务。", dimension="conscientiousness"),
    q("hx_c3", "我做事常凭当下感觉。", dimension="conscientiousness", reverse=True),
    q("hx_c4", "我不太在意流程是否规范。", dimension="conscientiousness", reverse=True),
    q("hx_o1", "我会被艺术、思想或自然中的美感打动。", dimension="openness"),
    q("hx_o2", "我乐于探索不熟悉的概念。", dimension="openness"),
    q("hx_o3", "我通常不关心艺术或哲学问题。", dimension="openness", reverse=True),
    q("hx_o4", "我更喜欢现实直接的主题。", dimension="openness", reverse=True),
]

MBTI_STYLE_ITEMS = [
    q("jp_ei_1", "聚会或团队活动后，我通常感到被充电。", dimension="E"),
    q("jp_ei_2", "长时间社交后，我更需要独处恢复。", dimension="I"),
    q("jp_ei_3", "我倾向先说出来，再边说边想清楚。", dimension="E"),
    q("jp_ei_4", "我倾向先在心里想清楚，再表达。", dimension="I"),
    q("jp_sn_1", "我更信任具体事实和可观察细节。", dimension="S"),
    q("jp_sn_2", "我更关注模式、可能性和隐含意义。", dimension="N"),
    q("jp_sn_3", "学习新东西时，我喜欢先看实际例子。", dimension="S"),
    q("jp_sn_4", "学习新东西时，我喜欢先理解整体概念。", dimension="N"),
    q("jp_tf_1", "做决定时，我更看重逻辑一致和客观标准。", dimension="T"),
    q("jp_tf_2", "做决定时，我更看重人的感受和关系影响。", dimension="F"),
    q("jp_tf_3", "冲突中，我倾向先指出问题在哪里。", dimension="T"),
    q("jp_tf_4", "冲突中，我倾向先照顾彼此的感受。", dimension="F"),
    q("jp_jp_1", "我喜欢计划明确、事情尽早定下来。", dimension="J"),
    q("jp_jp_2", "我喜欢保留弹性，根据情况调整。", dimension="P"),
    q("jp_jp_3", "临近截止日期会让我明显不舒服。", dimension="J"),
    q("jp_jp_4", "临近截止日期反而能激发我的效率。", dimension="P"),
]

RIASEC_ITEMS = [
    q("riasec_r1", "修理、组装或操作工具/设备。", dimension="R"),
    q("riasec_r2", "参与户外、机械、工程或动手实践任务。", dimension="R"),
    q("riasec_r3", "用具体材料做出看得见的成果。", dimension="R"),
    q("riasec_i1", "研究问题背后的原因。", dimension="I"),
    q("riasec_i2", "分析数据、证据或复杂概念。", dimension="I"),
    q("riasec_i3", "独立探索一个难题直到理解清楚。", dimension="I"),
    q("riasec_a1", "写作、设计、表演或进行创意表达。", dimension="A"),
    q("riasec_a2", "用新的方式表达想法或情绪。", dimension="A"),
    q("riasec_a3", "从事不需要固定答案的创作任务。", dimension="A"),
    q("riasec_s1", "帮助、教导、照顾或支持他人。", dimension="S"),
    q("riasec_s2", "与人深入沟通，理解他们的需要。", dimension="S"),
    q("riasec_s3", "在团队中促进合作和成长。", dimension="S"),
    q("riasec_e1", "说服、影响或带领他人达成目标。", dimension="E"),
    q("riasec_e2", "发起项目、谈判资源或推动机会。", dimension="E"),
    q("riasec_e3", "在不确定环境中做决定并承担结果。", dimension="E"),
    q("riasec_c1", "整理文件、流程、预算或清单。", dimension="C"),
    q("riasec_c2", "按照明确规则准确完成任务。", dimension="C"),
    q("riasec_c3", "维护系统秩序，让事情稳定运转。", dimension="C"),
]

SELF_HARM_ITEMS = [
    q("sh_1", "过去一个月，我出现过伤害自己的冲动。", options=YES_NO),
    q("sh_2", "过去一个月，我实际伤害过自己。", options=YES_NO),
    q("sh_3", "我最近准备过可用于伤害自己的工具、药物或地点。", options=YES_NO),
    q("sh_4", "我在强烈情绪中很难保证自己不做出伤害行为。", options=YES_NO),
    q("sh_5", "我能联系到至少一个愿意马上支持我的人。", options=YES_NO, reverse=True),
    q("sh_6", "我愿意现在制定一个短期安全计划。", options=YES_NO, reverse=True),
]

SUICIDE_ASQ_ITEMS = [
    q("asq_1", "最近几周，你是否希望自己已经死去？", options=YES_NO),
    q("asq_2", "最近几周，你是否觉得自己或家人没有你会更好？", options=YES_NO),
    q("asq_3", "过去一周，你是否有过自杀想法？", options=YES_NO),
    q("asq_4", "你以前是否尝试过自杀？", options=YES_NO),
    q("asq_5", "你现在是否正在想自杀？", options=YES_NO),
]


QUESTIONNAIRES: dict[str, dict[str, Any]] = {
    "phq9_tool": {
        "title": "PHQ-9 抑郁症状筛查",
        "description": "请根据最近两周的实际情况选择频率。PHQ-9 用于抑郁症状筛查与严重度监测，不等同于诊断。",
        "source": "PHQ family measures; public domain / no permission required to reproduce, translate, display or distribute.",
        "type": "questionnaire",
        "options": LIKERT_0_3_2W,
        "questions": PHQ9_ITEMS,
        "scoring": {
            "method": "sum",
            "score_label": "PHQ-9 总分",
            "min": 0,
            "max": 27,
            "ranges": [
                {"min": 0, "max": 4, "label": "最小或无明显抑郁症状", "recommendation": "可作为基线，结合主诉继续观察。"},
                {"min": 5, "max": 9, "label": "轻度抑郁症状", "recommendation": "建议随访、睡眠/活动干预和压力源评估。"},
                {"min": 10, "max": 14, "label": "中度抑郁症状", "recommendation": "建议专业评估，考虑心理治疗或结构化干预。"},
                {"min": 15, "max": 19, "label": "中重度抑郁症状", "recommendation": "建议尽快由专业人员评估治疗方案。"},
                {"min": 20, "max": 27, "label": "重度抑郁症状", "recommendation": "建议尽快转介精神心理专业服务；同时评估安全风险。"},
            ],
            "alerts": [{"item_id": "phq9_9", "threshold": 1, "message": "PHQ-9 第9项阳性：需要立即进行自杀/自伤风险复核。"}],
        },
    },
    "gad7_tool": {
        "title": "GAD-7 焦虑症状筛查",
        "description": "请根据最近两周的实际情况选择频率。GAD-7 用于广泛性焦虑症状筛查和严重度监测。",
        "source": "PHQ/GAD family measures; public domain / no permission required to reproduce, translate, display or distribute.",
        "type": "questionnaire",
        "options": LIKERT_0_3_2W,
        "questions": GAD7_ITEMS,
        "scoring": {
            "method": "sum",
            "score_label": "GAD-7 总分",
            "min": 0,
            "max": 21,
            "ranges": [
                {"min": 0, "max": 4, "label": "最小或无明显焦虑症状", "recommendation": "结合主诉观察即可。"},
                {"min": 5, "max": 9, "label": "轻度焦虑症状", "recommendation": "建议压力管理、睡眠与回避行为评估。"},
                {"min": 10, "max": 14, "label": "中度焦虑症状", "recommendation": "建议专业评估；10分及以上常作为进一步评估阈值。"},
                {"min": 15, "max": 21, "label": "重度焦虑症状", "recommendation": "建议尽快进行专业评估和干预计划。"},
            ],
        },
    },
    "pcl5_tool": {
        "title": "PCL-5 PTSD 症状筛查",
        "description": "请根据过去一个月，在经历或目睹强烈威胁/创伤事件后，相关症状对你的困扰程度作答。解释需由合格专业人员完成。",
        "source": "PTSD Checklist for DSM-5, National Center for PTSD.",
        "type": "questionnaire",
        "options": LIKERT_0_4_DISTRESS,
        "questions": PCL5_ITEMS,
        "scoring": {
            "method": "sum_with_clusters",
            "score_label": "PCL-5 总分",
            "min": 0,
            "max": 80,
            "cluster_labels": {
                "B": "侵入症状",
                "C": "回避症状",
                "D": "认知与情绪负性改变",
                "E": "高警觉与反应性改变",
            },
            "ranges": [
                {"min": 0, "max": 30, "label": "未达到常用 PTSD 筛查阈值", "recommendation": "若仍有创伤困扰，应结合访谈和功能受损继续评估。"},
                {"min": 31, "max": 80, "label": "达到 PTSD 进一步评估阈值", "recommendation": "31-33 分常作为可能 PTSD 的参考阈值，建议创伤知情评估和临床访谈。"},
            ],
            "provisional_rule": {"endorsement_threshold": 2, "B": 1, "C": 1, "D": 2, "E": 2},
        },
    },
    "suicide_risk_tool": {
        "title": "ASQ 自杀风险快速筛查",
        "description": "这是高优先级安全筛查。若任一风险项为“是”，系统会提示需要立即由专业人员进行安全评估。",
        "source": "NIMH Ask Suicide-Screening Questions (ASQ) Toolkit.",
        "type": "suicide_triage",
        "options": YES_NO,
        "questions": SUICIDE_ASQ_ITEMS,
        "scoring": {"method": "asq"},
    },
    "self_harm_tool": {
        "title": "自伤行为与冲动风险评估",
        "description": "用于识别近期自伤行为、准备行为、失控风险和保护因素。阳性结果需要人工复核。",
        "source": "Product original safety triage; not a diagnostic scale.",
        "type": "risk_triage",
        "options": YES_NO,
        "questions": SELF_HARM_ITEMS,
        "scoring": {"method": "self_harm"},
    },
    "big_five_tool": {
        "title": "Big Five 五大人格初筛（IPIP 风格）",
        "description": "基于公开域人格测量思想的简版五因素画像，用于个性化反馈，不用于临床诊断。",
        "source": "Inspired by public-domain IPIP items; Chinese wording adapted for product use.",
        "type": "dimension_questionnaire",
        "options": LIKERT_1_5_AGREE,
        "questions": BIG_FIVE_ITEMS,
        "scoring": {
            "method": "dimension_average",
            "dimensions": {
                "extraversion": "外向性",
                "agreeableness": "宜人性",
                "conscientiousness": "尽责性",
                "neuroticism": "神经质/情绪反应性",
                "openness": "开放性",
            },
        },
    },
    "hexaco_tool": {
        "title": "HEXACO 六维人格初筛（非官方）",
        "description": "用于补充观察诚实-谦逊、情绪性、外向性、宜人性、尽责性、开放性。非 HEXACO-PI-R 官方量表。",
        "source": "Product original brief screener based on HEXACO construct definitions; not official HEXACO-PI-R.",
        "type": "dimension_questionnaire",
        "options": LIKERT_1_5_AGREE,
        "questions": HEXACO_ITEMS,
        "scoring": {
            "method": "dimension_average",
            "dimensions": {
                "honesty_humility": "诚实-谦逊",
                "emotionality": "情绪性",
                "extraversion": "外向性",
                "agreeableness": "宜人性",
                "conscientiousness": "尽责性",
                "openness": "开放性",
            },
        },
    },
    "mbti_tool": {
        "title": "Jungian 四维偏好初筛（非官方 MBTI）",
        "description": "MBTI 为注册商标/商业工具。本表仅评估四组偏好倾向，不声称等同于官方 MBTI。",
        "source": "Product original preference screener; do not market as official MBTI.",
        "type": "preference_questionnaire",
        "options": LIKERT_1_5_AGREE,
        "questions": MBTI_STYLE_ITEMS,
        "scoring": {"method": "preference_pairs", "pairs": [["E", "I"], ["S", "N"], ["T", "F"], ["J", "P"]]},
    },
    "adhd_self_report_tool": {
        "title": "成人 ADHD 自评（ASRS v1.1 六题版）外部结果录入",
        "description": "请按外部 ASRS v1.1 六题版报告录入阳性项目数（0–6）。历史站内初筛使用改写题目，跨版本比较时需核对施测来源。",
        "source": "ASRS v1.1 6-Question Screener，Lenard Adler 与 Ronald Kessler。原工具权利人包括纽约大学及哈佛大学。",
        "type": "manual_score",
        "fields": [manual_field("score", "外部报告的阳性项目数（0–6）", maximum=6)],
        "scoring": {
            "method": "external_integer",
            "score_label": "ASRS v1.1 六题版阳性项目数",
            "ranges": [
                {"min": 0, "max": 3, "label": "低于四项阳性阈值", "recommendation": "结合原报告和访谈解释。"},
                {"min": 4, "max": 6, "label": "达到四项阳性阈值", "recommendation": "建议由专业人员进一步评估。"},
            ],
        },
    },
    "isi_tool": {
        "title": "失眠严重度指数（ISI）外部结果录入",
        "description": "请录入已按适用条件完成的 ISI 报告总分（0–28）。历史站内睡眠初筛使用改写题目，跨版本比较时需核对施测来源。",
        "source": "Insomnia Severity Index，Charles M. Morin，由 Mapi Research Trust 分发。",
        "type": "manual_score",
        "fields": [manual_field("score", "外部 ISI 报告总分（0–28）", maximum=28)],
        "scoring": {
            "method": "external_integer",
            "score_label": "睡眠严重度总分",
            "min": 0,
            "max": 28,
            "ranges": [
                {"min": 0, "max": 7, "label": "无明显失眠", "recommendation": "维护规律作息和睡眠卫生。"},
                {"min": 8, "max": 14, "label": "亚临床失眠", "recommendation": "建议睡眠行为调整并观察变化。"},
                {"min": 15, "max": 21, "label": "中度失眠", "recommendation": "建议 CBT-I 或专业睡眠评估。"},
                {"min": 22, "max": 28, "label": "重度失眠", "recommendation": "建议尽快进行睡眠/精神心理专业评估。"},
            ],
        },
    },
    "riasec_tool": {
        "title": "RIASEC 职业兴趣初筛",
        "description": "评估现实型、研究型、艺术型、社会型、企业型、常规型兴趣偏好，用于职业探索而非职业能力诊断。",
        "source": "Product original brief screener based on Holland RIASEC model; not the official O*NET Interest Profiler.",
        "type": "dimension_questionnaire",
        "options": [
            {"label": "非常不喜欢 (0分)", "value": 0},
            {"label": "不太喜欢 (1分)", "value": 1},
            {"label": "一般 (2分)", "value": 2},
            {"label": "比较喜欢 (3分)", "value": 3},
            {"label": "非常喜欢 (4分)", "value": 4},
        ],
        "questions": RIASEC_ITEMS,
        "scoring": {
            "method": "dimension_sum",
            "dimensions": {
                "R": "现实型 Realistic",
                "I": "研究型 Investigative",
                "A": "艺术型 Artistic",
                "S": "社会型 Social",
                "E": "企业型 Enterprising",
                "C": "常规型 Conventional",
            },
        },
    },
    "neo_pi_r_tool": {
        "title": "NEO-PI-R / IPIP-NEO 人格结果录入",
        "description": "NEO-PI-R 为商业授权工具。本系统不内置题目；请录入已授权测评或 IPIP-NEO 替代测评的维度分。",
        "source": "Licensed-result entry; do not administer NEO-PI-R without authorization.",
        "type": "manual_domains",
        "fields": [
            manual_field("neuroticism", "神经质 N（0-100 或 T 分换算后）"),
            manual_field("extraversion", "外向性 E（0-100 或 T 分换算后）"),
            manual_field("openness", "开放性 O（0-100 或 T 分换算后）"),
            manual_field("agreeableness", "宜人性 A（0-100 或 T 分换算后）"),
            manual_field("conscientiousness", "尽责性 C（0-100 或 T 分换算后）"),
            text_field("notes", "分面分或测评版本说明", required=False),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "mmpi_tool": {
        "title": "MMPI 授权结果录入",
        "description": "MMPI 系列为受保护临床测验，必须由受训专业人员按授权材料施测和解释。本系统仅接收已授权报告摘要。",
        "source": "Licensed-result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("validity_concern", "效度问题程度（0无-100高）"),
            manual_field("clinical_elevation", "临床量表总体升高程度（0-100）"),
            text_field("elevated_scales", "升高量表/编码型/效度说明"),
            text_field("clinical_notes", "临床解释摘要"),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "bdi_tool": {
        "title": "BDI 授权总分录入",
        "description": "BDI/BDI-II 为受版权保护量表。本系统不内置题目；请录入授权测评得到的总分。",
        "source": "Licensed-result entry only.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "BDI/BDI-II 总分", minimum=0, maximum=63),
            text_field("version", "版本、施测日期或备注", required=False),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "BDI 总分",
            "ranges": [
                {"min": 0, "max": 13, "label": "最小范围", "recommendation": "结合访谈判断。"},
                {"min": 14, "max": 19, "label": "轻度范围", "recommendation": "建议随访和心理干预评估。"},
                {"min": 20, "max": 28, "label": "中度范围", "recommendation": "建议专业评估。"},
                {"min": 29, "max": 63, "label": "重度范围", "recommendation": "建议尽快专业评估并复核安全风险。"},
            ],
        },
    },
    "hamd_tool": {
        "title": "HAM-D 临床评定结果录入",
        "description": "HAM-D 是临床评定工具，适合由受训人员访谈后评分；患者自填不宜替代临床评定。",
        "source": "Clinician-rated result entry.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "HAM-D 17项总分", minimum=0, maximum=52),
            text_field("notes", "睡眠、躯体、迟滞、自杀条目等关键观察", required=False),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "HAM-D 总分",
            "ranges": [
                {"min": 0, "max": 7, "label": "无明显抑郁范围", "recommendation": "结合访谈观察。"},
                {"min": 8, "max": 16, "label": "轻度范围", "recommendation": "建议随访或初步干预。"},
                {"min": 17, "max": 23, "label": "中度范围", "recommendation": "建议系统治疗评估。"},
                {"min": 24, "max": 52, "label": "重度范围", "recommendation": "建议尽快专业处置并评估安全风险。"},
            ],
        },
    },
    "sds_tool": {
        "title": "SDS 抑郁自评量表结果录入",
        "description": "SDS 原题和授权状态需按本地使用要求确认。此处录入已完成测评的原始分或标准分。",
        "source": "Result entry; verify authorization before administering full SDS.",
        "type": "manual_score",
        "fields": [
            manual_field("raw_score", "SDS 原始总分（20-80）", minimum=20, maximum=80),
            text_field("notes", "备注", required=False),
        ],
        "scoring": {
            "method": "zung_index",
            "raw_field": "raw_score",
            "score_label": "SDS 标准分",
            "ranges": [
                {"min": 25, "max": 52, "label": "未达常用阳性阈值", "recommendation": "结合主诉观察。"},
                {"min": 53, "max": 62, "label": "轻度抑郁范围", "recommendation": "建议随访和心理支持。"},
                {"min": 63, "max": 72, "label": "中度抑郁范围", "recommendation": "建议专业评估。"},
                {"min": 73, "max": 100, "label": "重度抑郁范围", "recommendation": "建议尽快转介并复核安全风险。"},
            ],
        },
    },
    "hama_tool": {
        "title": "HAMA 临床评定结果录入",
        "description": "HAMA 是临床评定量表，应由受训人员访谈评分；此处录入已评分结果。",
        "source": "Clinician-rated result entry.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "HAMA 总分", minimum=0, maximum=56),
            text_field("notes", "精神性焦虑、躯体性焦虑及关键观察", required=False),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "HAMA 总分",
            "ranges": [
                {"min": 0, "max": 6, "label": "无明显焦虑范围", "recommendation": "结合访谈观察。"},
                {"min": 7, "max": 13, "label": "可能焦虑", "recommendation": "建议结合病程和功能受损复核。"},
                {"min": 14, "max": 20, "label": "焦虑范围", "recommendation": "建议专业评估。"},
                {"min": 21, "max": 28, "label": "明显焦虑范围", "recommendation": "建议系统干预。"},
                {"min": 29, "max": 56, "label": "严重焦虑范围", "recommendation": "建议尽快专业处置。"},
            ],
        },
    },
    "stai_tool": {
        "title": "STAI 状态-特质焦虑结果录入",
        "description": "STAI 为授权工具。本系统不内置题目；请录入状态焦虑和特质焦虑分。",
        "source": "Licensed-result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("state_anxiety", "状态焦虑 S-AI（20-80）", minimum=20, maximum=80),
            manual_field("trait_anxiety", "特质焦虑 T-AI（20-80）", minimum=20, maximum=80),
            text_field("notes", "版本、常模或备注", required=False),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "sas_tool": {
        "title": "SAS 焦虑自评量表结果录入",
        "description": "SAS 原题和授权状态需按本地使用要求确认。此处录入已完成测评的原始分。",
        "source": "Result entry; verify authorization before administering full SAS.",
        "type": "manual_score",
        "fields": [
            manual_field("raw_score", "SAS 原始总分（20-80）", minimum=20, maximum=80),
            text_field("notes", "备注", required=False),
        ],
        "scoring": {
            "method": "zung_index",
            "raw_field": "raw_score",
            "score_label": "SAS 标准分",
            "ranges": [
                {"min": 25, "max": 49, "label": "未达常用阳性阈值", "recommendation": "结合主诉观察。"},
                {"min": 50, "max": 59, "label": "轻度焦虑范围", "recommendation": "建议压力管理和随访。"},
                {"min": 60, "max": 69, "label": "中度焦虑范围", "recommendation": "建议专业评估。"},
                {"min": 70, "max": 100, "label": "重度焦虑范围", "recommendation": "建议尽快专业处置。"},
            ],
        },
    },
    "dass21_tool": {
        "title": "DASS-21 结果录入",
        "description": "DASS-21 商业使用请确认授权。这里录入三个分量表原始分（各 0-21），系统按常规乘以 2 解释。",
        "source": "Result entry; verify DASS licensing for commercial administration.",
        "type": "manual_domains",
        "fields": [
            manual_field("depression", "抑郁原始分（0-21）", minimum=0, maximum=21),
            manual_field("anxiety", "焦虑原始分（0-21）", minimum=0, maximum=21),
            manual_field("stress", "压力原始分（0-21）", minimum=0, maximum=21),
            text_field("notes", "备注", required=False),
        ],
        "scoring": {"method": "dass21_manual"},
    },
    "pss_tool": {
        "title": "PSS 压力知觉量表结果录入",
        "description": "PSS 具体版本和授权状态请确认。此处录入已完成测评总分。",
        "source": "Result entry; verify authorization before administering PSS.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "PSS-10 总分（0-40）", minimum=0, maximum=40),
            text_field("notes", "版本或备注", required=False),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "PSS 总分",
            "ranges": [
                {"min": 0, "max": 13, "label": "低压力知觉", "recommendation": "维护现有应对资源。"},
                {"min": 14, "max": 26, "label": "中等压力知觉", "recommendation": "建议识别压力源和恢复资源。"},
                {"min": 27, "max": 40, "label": "高压力知觉", "recommendation": "建议系统压力干预和支持网络评估。"},
            ],
        },
    },
    "panas_tool": {
        "title": "PANAS 情绪量表结果录入",
        "description": "PANAS 题目授权请确认。此处录入积极情绪和消极情绪分。",
        "source": "Result entry; verify authorization before administering PANAS.",
        "type": "manual_domains",
        "fields": [
            manual_field("positive_affect", "积极情绪分（10-50）", minimum=10, maximum=50),
            manual_field("negative_affect", "消极情绪分（10-50）", minimum=10, maximum=50),
            text_field("notes", "时间窗或备注", required=False),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "caps5_tool": {
        "title": "CAPS-5 临床访谈结果录入",
        "description": "CAPS-5 是 PTSD 金标准临床访谈之一，应由受训专业人员使用官方材料。此处录入访谈摘要和总严重度。",
        "source": "Clinician-administered result entry; use official CAPS-5 materials.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "CAPS-5 总症状严重度", minimum=0, maximum=80),
            text_field("diagnostic_summary", "DSM-5 标准、功能受损、解离/延迟表达等摘要"),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "CAPS-5 严重度",
            "ranges": [
                {"min": 0, "max": 19, "label": "低严重度范围", "recommendation": "结合诊断标准判断。"},
                {"min": 20, "max": 39, "label": "中等严重度范围", "recommendation": "建议创伤聚焦治疗评估。"},
                {"min": 40, "max": 80, "label": "高严重度范围", "recommendation": "建议系统创伤治疗与安全评估。"},
            ],
        },
    },
    "conners_tool": {
        "title": "Conners ADHD 授权结果录入",
        "description": "Conners 系列为商业授权工具。本系统不内置题目；请录入授权报告的 T 分和解释摘要。",
        "source": "Licensed-result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("inattention_t", "注意缺陷 T 分", minimum=20, maximum=100),
            manual_field("hyperactivity_t", "多动/冲动 T 分", minimum=20, maximum=100),
            manual_field("executive_t", "执行功能 T 分", minimum=20, maximum=100),
            text_field("notes", "版本、报告摘要、跨情境证据"),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "ados2_tool": {
        "title": "ADOS-2 授权评估结果录入",
        "description": "ADOS-2 为受训评估者使用的授权工具，不能在线自填替代。此处录入已完成评估的分类和观察摘要。",
        "source": "Licensed clinician-administered result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("social_affect", "社交情感分", minimum=0, maximum=30),
            manual_field("rrb", "限制重复行为分", minimum=0, maximum=20),
            manual_field("comparison_score", "比较分/校准严重度", minimum=1, maximum=10),
            text_field("classification", "分类结果与模块"),
            text_field("notes", "关键行为观察"),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "adir_tool": {
        "title": "ADI-R 授权访谈结果录入",
        "description": "ADI-R 为授权结构化访谈工具。本系统仅录入已完成访谈结果。",
        "source": "Licensed clinician-administered result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("social", "社会互动域分", minimum=0, maximum=40),
            manual_field("communication", "沟通域分", minimum=0, maximum=30),
            manual_field("rrb", "限制重复行为域分", minimum=0, maximum=20),
            text_field("developmental_history", "发育史与访谈摘要"),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "wais_tool": {
        "title": "WAIS 授权结果录入",
        "description": "WAIS 为授权智力测验，必须由受训人员施测。此处录入指数分和解释摘要。",
        "source": "Licensed-result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("fsiq", "总智商 FSIQ", minimum=40, maximum=160),
            manual_field("vci", "言语理解 VCI", minimum=40, maximum=160),
            manual_field("pri", "知觉推理/视觉空间 PRI/VSI", minimum=40, maximum=160),
            manual_field("wmi", "工作记忆 WMI", minimum=40, maximum=160),
            manual_field("psi", "加工速度 PSI", minimum=40, maximum=160),
            text_field("notes", "显著差异、效度、行为观察"),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "wisc_tool": {
        "title": "WISC 授权结果录入",
        "description": "WISC 为儿童青少年授权智力测验，需由受训人员施测。此处录入指数分和解释摘要。",
        "source": "Licensed-result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("fsiq", "总智商 FSIQ", minimum=40, maximum=160),
            manual_field("vci", "言语理解 VCI", minimum=40, maximum=160),
            manual_field("vsi", "视觉空间 VSI", minimum=40, maximum=160),
            manual_field("fri", "流体推理 FRI", minimum=40, maximum=160),
            manual_field("wmi", "工作记忆 WMI", minimum=40, maximum=160),
            manual_field("psi", "加工速度 PSI", minimum=40, maximum=160),
            text_field("notes", "年龄、年级、适应行为和学习史摘要"),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "moca_tool": {
        "title": "MoCA 授权结果录入",
        "description": "MoCA 使用需遵守官方培训/授权要求。本系统不内置题目；请录入授权施测得分。",
        "source": "Licensed/training-gated result entry.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "MoCA 总分（0-30）", minimum=0, maximum=30),
            text_field("notes", "教育年限修正、受损域和观察摘要", required=False),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "MoCA 总分",
            "ranges": [
                {"min": 0, "max": 25, "label": "低于常用筛查阈值", "recommendation": "建议结合教育、语言、感觉运动状态和神经心理评估复核。"},
                {"min": 26, "max": 30, "label": "未低于常用筛查阈值", "recommendation": "如主诉明显，仍需结合病史和功能改变判断。"},
            ],
        },
    },
    "mmse_tool": {
        "title": "MMSE 结果录入",
        "description": "MMSE 题目受保护且解释需考虑教育年限。本系统仅录入授权/合规施测得分。",
        "source": "Result entry; verify authorization before administering MMSE.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "MMSE 总分（0-30）", minimum=0, maximum=30),
            text_field("notes", "教育年限、语言文化因素、受损项目摘要", required=False),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "MMSE 总分",
            "ranges": [
                {"min": 0, "max": 23, "label": "低于常用筛查阈值", "recommendation": "建议进一步认知/神经心理评估。"},
                {"min": 24, "max": 30, "label": "未低于常用筛查阈值", "recommendation": "若主诉或功能下降明显，仍需进一步评估。"},
            ],
        },
    },
    "wms_tool": {
        "title": "WMS 授权结果录入",
        "description": "WMS 为授权记忆测验，需由受训人员施测。此处录入指数分和解释摘要。",
        "source": "Licensed-result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("auditory_memory", "听觉记忆指数", minimum=40, maximum=160),
            manual_field("visual_memory", "视觉记忆指数", minimum=40, maximum=160),
            manual_field("immediate_memory", "即时记忆指数", minimum=40, maximum=160),
            manual_field("delayed_memory", "延迟记忆指数", minimum=40, maximum=160),
            text_field("notes", "学习曲线、保持率、识别/回忆差异摘要"),
        ],
        "scoring": {"method": "manual_domains"},
    },
    "psqi_tool": {
        "title": "PSQI 睡眠质量结果录入",
        "description": "PSQI 原题授权请确认。本系统不内置题目；请录入已完成测评的总分和分量表摘要。",
        "source": "Result entry; verify authorization before administering PSQI.",
        "type": "manual_score",
        "fields": [
            manual_field("score", "PSQI 总分（0-21）", minimum=0, maximum=21),
            text_field("notes", "主观睡眠质量、潜伏期、时长、效率、干扰、药物、日间功能摘要", required=False),
        ],
        "scoring": {
            "method": "manual_score",
            "score_field": "score",
            "score_label": "PSQI 总分",
            "ranges": [
                {"min": 0, "max": 5, "label": "睡眠质量未达常用异常阈值", "recommendation": "结合主诉和作息继续观察。"},
                {"min": 6, "max": 21, "label": "睡眠质量较差范围", "recommendation": "建议睡眠卫生、CBT-I 或睡眠医学评估。"},
            ],
        },
    },
    "strong_interest_tool": {
        "title": "Strong 职业兴趣量表授权结果录入",
        "description": "Strong Interest Inventory 为商业授权工具。本系统不内置题目；请录入授权报告摘要。",
        "source": "Licensed-result entry only.",
        "type": "manual_domains",
        "fields": [
            manual_field("realistic", "现实型/实用主题分", minimum=0, maximum=100),
            manual_field("investigative", "研究型主题分", minimum=0, maximum=100),
            manual_field("artistic", "艺术型主题分", minimum=0, maximum=100),
            manual_field("social", "社会型主题分", minimum=0, maximum=100),
            manual_field("enterprising", "企业型主题分", minimum=0, maximum=100),
            manual_field("conventional", "常规型主题分", minimum=0, maximum=100),
            text_field("notes", "报告主题、职业匹配和用户反馈摘要"),
        ],
        "scoring": {"method": "manual_domains"},
    },
}


OFFICIAL_ASSESSMENT_LINKS = {
    "adhd_self_report_tool": {
        "label": "NYU Langone ASRS v1.1 六题版",
        "url": "https://license.tov.med.nyu.edu/product/asrs6Qscreener",
        "note": "请使用六题版阳性项目数。",
    },
    "isi_tool": {
        "label": "Mapi Research Trust ISI 使用条件与版本",
        "url": "https://eprovide.mapi-trust.org/isi-insomnia-severity-index/",
        "note": "请按所用版本的条件取得量表及其译本。",
    },
    "neo_pi_r_tool": {
        "label": "PAR NEO 官方产品入口",
        "url": "https://www.parinc.com/products/NEO-PI-3",
        "note": "NEO 系列通常需要通过 PAR/PARiConnect 或授权服务完成施测。",
    },
    "mmpi_tool": {
        "label": "Pearson MMPI-3 官方产品入口",
        "url": "https://www.pearsonassessments.com/en-us/Store/Professional-Assessments/Personality-%26-Biopsychosocial/Minnesota-Multiphasic-Personality-Inventory-3/p/P100000004",
        "note": "MMPI 系列有严格资格要求，请由合格专业人员购买、施测和解释。",
    },
    "bdi_tool": {
        "label": "Pearson BDI-II 官方产品入口",
        "url": "https://www.pearsonclinical.co.uk/store/en/p/P100009013.html",
        "note": "BDI-II 可通过 Pearson 相关平台/材料完成合规施测。",
    },
    "hamd_tool": {
        "label": "NIH HAM-D 量表资料入口",
        "url": "https://www.nih.gov/node/20221",
        "note": "HAM-D 是临床评定量表，建议由受训人员访谈评分后录入。",
    },
    "sds_tool": {
        "label": "AHRQ Zung SDS 资料入口",
        "url": "https://integrationacademy.ahrq.gov/sites/default/files/2020-07/Zung_Self_Rating_Depression_Scale.pdf",
        "note": "请先确认本地商业使用和翻译版本授权要求，再录入结果。",
    },
    "hama_tool": {
        "label": "NIH CDE HAM-A 资料入口",
        "url": "https://cde.nlm.nih.gov/formView?tinyId=71_rXkSrYg",
        "note": "HAM-A 是临床评定量表，建议由受训人员访谈评分后录入。",
    },
    "stai_tool": {
        "label": "Mind Garden STAI 官方产品入口",
        "url": "https://www.mindgarden.com/145-state-trait-anxietyinventory-for-adults",
        "note": "STAI 可通过 Mind Garden 授权、购买或在线施测。",
    },
    "sas_tool": {
        "label": "ePROVIDE/MAPI 授权查询入口",
        "url": "https://eprovide.mapi-trust.org/",
        "note": "SAS/Zung 相关版本请先核对授权、语言和施测条件。",
    },
    "dass21_tool": {
        "label": "DASS 官方下载与说明入口",
        "url": "https://www2.psy.unsw.edu.au/dass/down.htm",
        "note": "DASS 官网说明其问卷可下载复制，但不得修改或以量表本身营利；解释需由合格人员完成。",
    },
    "pss_tool": {
        "label": "CMU / ePROVIDE PSS 授权说明入口",
        "url": "https://www.cmu.edu/dietrich/psychology/stress-immunity-disease-lab/scales/index.html",
        "note": "PSS 使用许可需通过 ePROVIDE/MAPI 流程确认。",
    },
    "panas_tool": {
        "label": "NIDA PANAS 资料入口",
        "url": "https://datashare.nida.nih.gov/instrument/positive-and-negative-affect-schedule",
        "note": "PANAS 请结合原始文献、版本和使用场景确认许可要求。",
    },
    "caps5_tool": {
        "label": "VA CAPS-5 官方评估入口",
        "url": "https://www.ptsd.va.gov/PTSD/professional/assessment/adult-int/caps.asp",
        "note": "CAPS-5 是专业临床访谈工具，需按 VA/官方要求获取材料并由受训人员施测。",
    },
    "conners_tool": {
        "label": "MHS Conners 4 官方产品入口",
        "url": "https://storefront.mhs.com/collections/conners-4%20",
        "note": "Conners 4 通过 MHS 授权材料和在线评估中心完成。",
    },
    "ados2_tool": {
        "label": "WPS/Pearson ADOS-2 官方产品入口",
        "url": "https://www.pearsonclinical.co.uk/store/usassessments/en/en-gb/Store/Professional-Assessments/Behaviour/Autism/Autism-Diagnostic-Observation-Schedule%2C-Second-Edition/p/P100009202.html",
        "note": "ADOS-2 不能在线自填替代，需由受训评估者按模块施测。",
    },
    "adir_tool": {
        "label": "WPS ADI-R 官方产品入口",
        "url": "https://www.wpspublish.com/adi-r-autism-diagnostic-interviewrevised",
        "note": "ADI-R 是结构化访谈工具，需由有经验的临床访谈者施测。",
    },
    "wais_tool": {
        "label": "Pearson WAIS 官方产品入口",
        "url": "https://www.pearsonassessments.com/store/usd/p/100000392.html",
        "note": "WAIS 属资格限制认知测验，请由合格专业人员施测。",
    },
    "wisc_tool": {
        "label": "Pearson WISC-V 官方产品入口",
        "url": "https://www.pearsonassessments.com/store/en/usd/p/100000771",
        "note": "WISC 属资格限制认知测验，请由合格专业人员施测。",
    },
    "moca_tool": {
        "label": "MoCA 官方培训与认证入口",
        "url": "https://mocacognition.com/training-certification/",
        "note": "MoCA 施测需遵守官方培训、认证和使用要求。",
    },
    "mmse_tool": {
        "label": "PAR MMSE 官方产品入口",
        "url": "https://www.parinc.com/products/MMSE",
        "note": "MMSE/MMSE-2 材料请通过 PAR 等官方渠道获取。",
    },
    "wms_tool": {
        "label": "Pearson WMS-IV 官方产品入口",
        "url": "https://www.pearsonassessments.com/store/en/usd/p/100000281.html",
        "note": "WMS 属资格限制记忆测验，请由合格专业人员施测。",
    },
    "psqi_tool": {
        "label": "University of Pittsburgh PSQI 授权入口",
        "url": "https://www.sleep.pitt.edu/research/measures-and-study-instruments",
        "note": "PSQI 商业使用需联系匹兹堡大学相关许可流程。",
    },
    "strong_interest_tool": {
        "label": "The Myers-Briggs Company Strong 官方入口",
        "url": "https://www.themyersbriggs.com/en-US/Products-and-Services/Strong",
        "note": "Strong Interest Inventory 需通过官方或授权渠道施测和解释。",
    },
}

for _tool_name, _link in OFFICIAL_ASSESSMENT_LINKS.items():
    if _tool_name in QUESTIONNAIRES:
        QUESTIONNAIRES[_tool_name]["official_label"] = _link["label"]
        QUESTIONNAIRES[_tool_name]["official_url"] = _link["url"]
        QUESTIONNAIRES[_tool_name]["official_note"] = _link["note"]


def get_question_options(questionnaire: dict[str, Any], question: dict[str, Any]) -> list[dict[str, Any]]:
    return question.get("options") or questionnaire.get("options") or []


def option_labels(options: list[dict[str, Any]]) -> list[str]:
    return [str(option["label"]) for option in options]


def option_value(options: list[dict[str, Any]], label: str) -> Any:
    for option in options:
        if option["label"] == label:
            return option.get("value")
    return None


def _coerce_float(value: Any, default: float = 0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _answer_value(answer: Any) -> float:
    if isinstance(answer, dict):
        return _coerce_float(answer.get("value"))
    return _coerce_float(answer)


def _range_for_score(score: float, ranges: list[dict[str, Any]]) -> dict[str, Any]:
    for item in ranges:
        min_value = item.get("min", float("-inf"))
        max_value = item.get("max", float("inf"))
        if min_value <= score <= max_value:
            return item
    return {"label": "未配置解释", "recommendation": "请联系管理员补充解释规则。"}


def _score_items(questionnaire: dict[str, Any], answers: list[dict[str, Any]]) -> tuple[float, dict[str, float], list[str]]:
    by_id = {answer.get("id"): answer for answer in answers if isinstance(answer, dict)}
    total = 0.0
    clusters: dict[str, float] = {}
    alerts: list[str] = []

    for question in questionnaire.get("questions", []):
        raw = _answer_value(by_id.get(question["id"]))
        options = get_question_options(questionnaire, question)
        if question.get("reverse") and options:
            values = [_coerce_float(option.get("value")) for option in options]
            raw = max(values) + min(values) - raw
        score = raw * question.get("weight", 1)
        total += score
        if question.get("cluster"):
            clusters[question["cluster"]] = clusters.get(question["cluster"], 0) + score

    for alert in questionnaire.get("scoring", {}).get("alerts", []):
        item_value = _answer_value(by_id.get(alert["item_id"]))
        if item_value >= alert.get("threshold", 1):
            alerts.append(alert["message"])

    return total, clusters, alerts


def _score_dimension_questionnaire(questionnaire: dict[str, Any], answers: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {answer.get("id"): answer for answer in answers if isinstance(answer, dict)}
    totals: dict[str, float] = {}
    counts: dict[str, int] = {}
    max_value = max(option["value"] for option in questionnaire["options"])
    min_value = min(option["value"] for option in questionnaire["options"])

    for question in questionnaire["questions"]:
        dimension = question["dimension"]
        raw = _answer_value(by_id.get(question["id"]))
        if question.get("reverse"):
            raw = max_value + min_value - raw
        totals[dimension] = totals.get(dimension, 0) + raw
        counts[dimension] = counts.get(dimension, 0) + 1

    method = questionnaire.get("scoring", {}).get("method")
    dimensions = questionnaire.get("scoring", {}).get("dimensions", {})
    domain_scores = {}
    for key, total in totals.items():
        if method == "dimension_sum":
            value = total
            normalized = round((value / (counts[key] * max_value)) * 100, 1) if counts[key] else 0
        else:
            value = round(total / counts[key], 2) if counts[key] else 0
            normalized = round(((value - min_value) / (max_value - min_value)) * 100, 1) if max_value != min_value else 0
        domain_scores[key] = {
            "label": dimensions.get(key, key),
            "score": value,
            "normalized": normalized,
            "level": _trait_level(normalized),
        }

    return {
        "score": None,
        "severity": "维度画像",
        "domain_scores": domain_scores,
        "alerts": [],
        "recommendation": "将高低维度作为沟通和干预偏好的线索，不应单独用于诊断或录用筛选。",
    }


def _trait_level(normalized: float) -> str:
    if normalized >= 75:
        return "高"
    if normalized >= 55:
        return "偏高"
    if normalized >= 45:
        return "中等"
    if normalized >= 25:
        return "偏低"
    return "低"


def _score_preference_questionnaire(questionnaire: dict[str, Any], answers: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {answer.get("id"): answer for answer in answers if isinstance(answer, dict)}
    totals: dict[str, float] = {}
    for question in questionnaire["questions"]:
        totals[question["dimension"]] = totals.get(question["dimension"], 0) + _answer_value(by_id.get(question["id"]))

    letters = []
    domain_scores = {}
    for left, right in questionnaire["scoring"]["pairs"]:
        left_score = totals.get(left, 0)
        right_score = totals.get(right, 0)
        chosen = left if left_score >= right_score else right
        letters.append(chosen)
        diff = abs(left_score - right_score)
        domain_scores[f"{left}/{right}"] = {
            "label": f"{left}/{right}",
            "score": f"{left_score:.0f} / {right_score:.0f}",
            "normalized": round(min(100, diff / 20 * 100), 1),
            "level": "偏好清晰" if diff >= 5 else "偏好接近",
        }

    return {
        "score": "".join(letters),
        "severity": "四维偏好类型",
        "domain_scores": domain_scores,
        "alerts": [],
        "recommendation": "偏好类型用于自我理解和沟通，不应用作临床诊断或岗位筛除。",
    }


def _score_suicide_triage(questionnaire: dict[str, Any], answers: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {answer.get("id"): answer for answer in answers if isinstance(answer, dict)}
    positive_screen = any(_answer_value(by_id.get(f"asq_{i}")) >= 1 for i in range(1, 5))
    acute_positive = _answer_value(by_id.get("asq_5")) >= 1
    if acute_positive:
        severity = "急性阳性风险"
        recommendation = "请立即联系当地急救/危机热线，并由专业人员进行安全评估；不要让当事人独处。"
    elif positive_screen:
        severity = "阳性风险"
        recommendation = "需要尽快进行简短自杀安全评估，确认计划、手段、意图、保护因素和监护安排。"
    else:
        severity = "阴性筛查"
        recommendation = "当前 ASQ 未提示阳性，但若临床访谈出现风险线索仍需复评。"
    return {
        "score": int(positive_screen) + int(acute_positive),
        "severity": severity,
        "domain_scores": {},
        "alerts": [severity] if positive_screen or acute_positive else [],
        "recommendation": recommendation,
    }


def _score_self_harm(questionnaire: dict[str, Any], answers: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {answer.get("id"): answer for answer in answers if isinstance(answer, dict)}
    risk_items = sum(_answer_value(by_id.get(f"sh_{i}")) >= 1 for i in range(1, 5))
    lacks_support = _answer_value(by_id.get("sh_5")) == 0
    refuses_plan = _answer_value(by_id.get("sh_6")) == 0
    score = risk_items + int(lacks_support) + int(refuses_plan)
    if _answer_value(by_id.get("sh_3")) >= 1 or score >= 4:
        severity = "高自伤风险"
        recommendation = "需要立即进行安全计划、移除危险工具、联系支持者或急救资源。"
    elif score >= 2:
        severity = "中等自伤风险"
        recommendation = "建议当天完成安全计划，并安排专业人员复核。"
    elif score >= 1:
        severity = "低度但需关注的自伤风险"
        recommendation = "建议识别触发因素、强化支持资源并随访。"
    else:
        severity = "未见明显自伤风险线索"
        recommendation = "如后续出现冲动或行为，应立即复评。"
    return {
        "score": score,
        "severity": severity,
        "domain_scores": {},
        "alerts": [severity] if score >= 2 else [],
        "recommendation": recommendation,
    }


def _score_manual_score(questionnaire: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
    scoring = questionnaire.get("scoring", {})
    if scoring.get("method") == "external_integer":
        field = questionnaire["fields"][0]
        error = f"请仅录入{field['label']}，并使用范围内的整数。"
        if set(answers) != {"score"}:
            raise ValueError(error)
        score = answers["score"]
        if isinstance(score, str) and score.isascii() and score.isdecimal():
            digits = score.lstrip("0") or "0"
            if len(digits) <= len(str(field["max"])):
                score = int(digits)
        if type(score) is not int or not field["min"] <= score <= field["max"]:
            raise ValueError(error)
        answers = {"score": score}
    elif scoring.get("method") == "zung_index":
        raw = _coerce_float(answers.get(scoring.get("raw_field", "raw_score")))
        score = round(raw * 1.25)
    else:
        score = _coerce_float(answers.get(scoring.get("score_field", "score")))
    severity_info = _range_for_score(score, scoring.get("ranges", []))
    return {
        "score": score,
        "severity": severity_info.get("label", ""),
        "domain_scores": {},
        "alerts": [],
        "recommendation": severity_info.get("recommendation", ""),
        "raw_answers": answers,
    }


def _score_manual_domains(questionnaire: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
    domain_scores = {}
    for field in questionnaire.get("fields", []):
        if field["type"] != "number":
            continue
        value = _coerce_float(answers.get(field["id"]))
        max_value = _coerce_float(field.get("max"), 100)
        min_value = _coerce_float(field.get("min"), 0)
        normalized = round(((value - min_value) / (max_value - min_value)) * 100, 1) if max_value != min_value else 0
        domain_scores[field["id"]] = {
            "label": field["label"],
            "score": value,
            "normalized": normalized,
            "level": _trait_level(normalized),
        }

    if questionnaire.get("scoring", {}).get("method") == "dass21_manual":
        domain_scores = _score_dass21_domains(answers)

    return {
        "score": None,
        "severity": "授权结果已录入",
        "domain_scores": domain_scores,
        "alerts": [],
        "recommendation": "请结合授权报告、访谈、功能损害和风险信息进行综合解释。",
        "raw_answers": answers,
    }


def _score_dass21_domains(answers: dict[str, Any]) -> dict[str, Any]:
    ranges = {
        "depression": [
            (0, 9, "正常"), (10, 13, "轻度"), (14, 20, "中度"), (21, 27, "重度"), (28, 42, "极重度")
        ],
        "anxiety": [
            (0, 7, "正常"), (8, 9, "轻度"), (10, 14, "中度"), (15, 19, "重度"), (20, 42, "极重度")
        ],
        "stress": [
            (0, 14, "正常"), (15, 18, "轻度"), (19, 25, "中度"), (26, 33, "重度"), (34, 42, "极重度")
        ],
    }
    labels = {"depression": "抑郁", "anxiety": "焦虑", "stress": "压力"}
    domain_scores = {}
    for key, label in labels.items():
        scaled = _coerce_float(answers.get(key)) * 2
        level = next((name for low, high, name in ranges[key] if low <= scaled <= high), "未配置")
        domain_scores[key] = {"label": label, "score": scaled, "normalized": round(scaled / 42 * 100, 1), "level": level}
    return domain_scores


def score_questionnaire(tool_name: str, answers: Union[list[dict[str, Any]], dict[str, Any]]) -> dict[str, Any]:
    questionnaire = QUESTIONNAIRES[tool_name]
    q_type = questionnaire.get("type")

    if q_type in {"manual_score"}:
        return _score_manual_score(questionnaire, answers if isinstance(answers, dict) else {})
    if q_type in {"manual_domains"}:
        return _score_manual_domains(questionnaire, answers if isinstance(answers, dict) else {})
    if q_type == "dimension_questionnaire":
        return _score_dimension_questionnaire(questionnaire, answers if isinstance(answers, list) else [])
    if q_type == "preference_questionnaire":
        return _score_preference_questionnaire(questionnaire, answers if isinstance(answers, list) else [])
    if q_type == "suicide_triage":
        return _score_suicide_triage(questionnaire, answers if isinstance(answers, list) else [])
    if q_type == "risk_triage":
        return _score_self_harm(questionnaire, answers if isinstance(answers, list) else [])

    total, clusters, alerts = _score_items(questionnaire, answers if isinstance(answers, list) else [])
    scoring = questionnaire.get("scoring", {})
    severity_info = _range_for_score(total, scoring.get("ranges", []))
    domain_scores = {}
    if clusters:
        cluster_labels = scoring.get("cluster_labels", {})
        domain_scores = {
            key: {"label": cluster_labels.get(key, key), "score": value, "normalized": None, "level": ""}
            for key, value in clusters.items()
        }
        rule = scoring.get("provisional_rule")
        if rule:
            endorsed = _cluster_endorsements(questionnaire, answers if isinstance(answers, list) else [], rule["endorsement_threshold"])
            provisional = all(endorsed.get(key, 0) >= needed for key, needed in rule.items() if key != "endorsement_threshold")
            if provisional:
                alerts.append("PCL-5 DSM-5 症状簇规则阳性：建议临床访谈确认。")

    return {
        "score": total,
        "severity": severity_info.get("label", ""),
        "domain_scores": domain_scores,
        "alerts": alerts,
        "recommendation": severity_info.get("recommendation", ""),
    }


def _cluster_endorsements(questionnaire: dict[str, Any], answers: list[dict[str, Any]], threshold: float) -> dict[str, int]:
    by_id = {answer.get("id"): answer for answer in answers if isinstance(answer, dict)}
    counts: dict[str, int] = {}
    for question in questionnaire.get("questions", []):
        cluster = question.get("cluster")
        if not cluster:
            continue
        if _answer_value(by_id.get(question["id"])) >= threshold:
            counts[cluster] = counts.get(cluster, 0) + 1
    return counts


def format_tool_result(tool_name: str, answers: Union[list[dict[str, Any]], dict[str, Any]], result: dict[str, Any]) -> str:
    questionnaire = QUESTIONNAIRES[tool_name]
    lines = [
        f"量表：{questionnaire['title']}",
        f"说明：{questionnaire.get('description', '')}",
        f"来源/授权：{questionnaire.get('source', '未声明')}",
    ]
    if result.get("score") is not None:
        score_label = questionnaire.get("scoring", {}).get("score_label", "总分/结果")
        lines.append(f"{score_label}：{result['score']}")
    lines.append(f"解释等级：{result.get('severity', '')}")
    if result.get("recommendation"):
        lines.append(f"建议：{result['recommendation']}")
    if result.get("domain_scores"):
        lines.append("维度/分量表：")
        for item in result["domain_scores"].values():
            score = item.get("score")
            level = item.get("level")
            normalized = item.get("normalized")
            extra = f"，标准化 {normalized}" if normalized is not None else ""
            lines.append(f"- {item.get('label')}: {score}{extra}，{level}")
    if result.get("alerts"):
        lines.append("风险/复核提示：")
        for alert in result["alerts"]:
            lines.append(f"- {alert}")
    lines.append("作答摘要：")
    if isinstance(answers, list):
        for answer in answers:
            lines.append(f"- {answer.get('text', answer.get('id'))}: {answer.get('label')} [score={answer.get('value')}]")
    else:
        for key, value in answers.items():
            if value not in ("", None):
                lines.append(f"- {key}: {value}")
    lines.append("临床边界：以上结果仅用于筛查、分流和随访监测，不构成诊断。")
    return "\n".join(lines)
