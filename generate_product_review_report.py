# -*- coding: utf-8 -*-
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from xml.sax.saxutils import escape


OUT_FILE = Path("product_review_report.docx")
NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def run(text: str, bold: bool = False) -> str:
    props = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return f"<w:r>{props}<w:t xml:space=\"preserve\">{escape(text)}</w:t></w:r>"


def para(text: str = "", style: str | None = None, align: str | None = None, bold: bool = False) -> str:
    ppr = ""
    bits = []
    if style:
        bits.append(f"<w:pStyle w:val=\"{style}\"/>")
    if align:
        bits.append(f"<w:jc w:val=\"{align}\"/>")
    if bits:
        ppr = "<w:pPr>" + "".join(bits) + "</w:pPr>"
    inner = "" if text == "" else run(text, bold=bold)
    return f"<w:p>{ppr}{inner}</w:p>"


PARAGRAPHS: list[str] = [
    para("MindAxis 智能心理疗愈平台产品评测报告", style="Title", align="center"),
    para("面向心理咨询师与心理疗愈师的智能医患平台与 Agent 助手", align="center"),
    para("评测日期：2026-05-23", align="center"),
    para("评测结论：建议以“封闭试点可上线、全面开放前仍需治理收敛”为当前定位。", align="center", bold=True),
    para(),
    para("一、产品现有情况", style="Heading1"),
    para("当前项目已经形成从患者注册、医生审核、医患绑定、量表测评、结果入库、报告生成、患者档案、知识库沉淀到 Copilot 辅助建议的闭环。它不再是单点工具，而是一个可供咨询师和疗愈师日常使用的工作平台。"),
    para("1. 角色体系已经落地。系统支持 patient、doctor、admin 三类角色，结合 CSRF、防登录爆破、AuditLog 审计日志和会话管理，具备基础的后台治理能力。"),
    para("2. 测评体系已经成型。后端以 questionnaire registry + scoring engine 统一管理量表，支持 PHQ-9、GAD-7、PCL-5、自杀/自伤风险筛查、人格与职业兴趣等常用工具；商业或受限量表则以结果录入表单方式处理，避免复制受限题目。"),
    para("3. 报告链路已经打通。每次测评都会生成 AssessmentResult 和 Report，报告详情页同时展示 narrative 报告与结构化分量表结果，适合临床复盘、随访和共享。"),
    para("4. 医患协作已经具备基本工作流。患者可以绑定医生并按报告粒度授权共享，医生可以在患者档案页保存督导笔记，访问控制不是单纯靠“是否登录”，而是落到具体患者、报告和共享关系上。"),
    para("5. 知识沉淀与内容治理已经形成雏形。医生个人知识库支持文本导入、编辑、发布、下架、个人批注；心智书院提供公开文章、关注、收录、评论和管理员审核，已经具备一个小型专业社区的轮廓。"),
    para("6. Copilot 已经具备“上下文感知”能力。医生在提问时可以附加知识库、患者、报告和论文检索上下文，系统会根据这些材料生成辅助建议；在模型不可用时还会退化为结构化 fallback，避免完全失效。"),
    para("技术形态上，主路径已经迁移到 FastAPI + React，FastAPI 负责会话、权限、payload 和 API，React 负责主交互；仓库里仍保留旧的 Streamlit Agent/Copilot 入口，说明产品正处在架构收敛期。"),
    para("另外，源码中的中文文案、注释和部分提示存在明显编码痕迹，后续最好统一文本资源和编码策略，否则会拖慢协作效率。"),
    para("二、产品亮点", style="Heading1"),
    para("这套产品最有价值的地方，不是某个单独页面，而是把心理咨询日常工作拆成了可执行、可追踪、可沉淀的流程。"),
    para("• 评测闭环完整：测评、评分、报告、共享、回看都已经连上。"),
    para("• 高风险边界明确：系统内置自杀/自伤风险提示和临床边界声明，能把安全优先级放在前面。"),
    para("• 合规意识较强：受限量表不直接展示题目文本，采用授权结果录入方式。"),
    para("• 知识生产与知识消费打通：个人知识库、公开书院和 Copilot 检索形成闭环。"),
    para("• 上下文辅助能力实用：医生提问时可附带患者档案和报告，比较贴近日常咨询场景。"),
    para("• 审计链路清楚：敏感行为有日志记录，方便后续治理和追责。"),
    para("三、近期优化需求", style="Heading1"),
    para("以下建议按优先级从高到低排列，目标是把“能用”提升到“稳定好用”。"),
    para("1. 统一主入口和页面架构。建议尽快收敛到 FastAPI + React 的主路径，明确旧 Streamlit 入口是历史保留、调试入口还是正式能力，避免同一能力在多个地方重复维护。"),
    para("2. 提升测评体验。测评页需要更稳定的进度反馈、断点续填、保存草稿、结果摘要和风险提示前置，报告页也建议增加更清晰的结构化解读和导出能力。"),
    para("3. 强化 Copilot 的可解释性。当前 Copilot 已能拼接上下文，但还需要更清楚的来源标记、引用片段、检索失败提示和更稳健的 fallback 话术，避免建议看起来“像答案但没依据”。"),
    para("4. 完善内容治理后台。心智书院和评论审核已经有基础，但还需要批量审核、审核原因模板、治理队列、撤回/版本管理和更完整的审计视图。"),
    para("5. 补齐测试和发布流程。最先补的是登录、CSRF、权限、量表评分和报告共享的回归测试，再补前端冒烟测试和 CI 构建流程。"),
    para("6. 清理编码与文本资源。建议把中文文案、提示词和长文本从代码里抽离，统一放进可维护的资源层，顺便清理当前源码里的乱码痕迹。"),
    para("四、远期功能需求", style="Heading1"),
    para("远期目标不只是“多几个页面”，而是把平台升级成真正能支撑临床工作的长期系统。"),
    para("1. 长程随访与个案管理。需要支持治疗目标、阶段计划、任务提醒、复诊记录、症状趋势图和风险变化记录。"),
    para("2. 多模态资料输入。除了文本和文件，后续可以考虑语音转写、图片/OCR、外部量表导入和结构化病历抽取。"),
    para("3. 机构化与团队协作。需要多租户、科室/机构管理、督导关系、团队模板和更细粒度的权限模型。"),
    para("4. 基于证据的推荐能力。Copilot 应从“辅助回答”升级为“可引用证据、可追踪版本、可解释理由”的建议系统。"),
    para("5. 对外集成能力。后续应支持 PDF/DOCX 导出、结构化 JSON 导出以及与外部 EHR/EMR 的对接。"),
    para("6. 风险监测与运营分析。需要关注高风险人群、报告共享使用情况、知识库活跃度、医生协作网络和量表完成率。"),
    para("7. 内容生态与知识网络。心智书院可以继续演进为专业内容沉淀和同行经验交换的核心阵地，但必须与严格的审核和版权边界绑定。"),
    para("五、综合判断", style="Heading1"),
    para("如果按产品上线节奏判断，当前版本适合在受控机构或小范围医生群中做试点上线，先验证测评闭环、知识库协作和 Copilot 是否真的能提高效率；在完成架构收敛、测试补齐和内容治理前，不建议直接按开放式公众产品推进。"),
    para("更具体地说，这个产品已经具备“临床工作台”的骨架，下一阶段的重点不是再堆功能，而是把路径统一、规则固化、风险前置、数据闭环和文案治理做好。"),
    para("评测人：Codex"),
]


def build_document_xml(paragraphs: list[str]) -> str:
    body = "".join(paragraphs) + (
        "<w:sectPr>"
        "<w:pgSz w:w=\"11906\" w:h=\"16838\"/>"
        "<w:pgMar w:top=\"1440\" w:right=\"1440\" w:bottom=\"1440\" w:left=\"1440\" w:header=\"708\" w:footer=\"708\" w:gutter=\"0\"/>"
        "</w:sectPr>"
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{NS}">'
        f"<w:body>{body}</w:body>"
        "</w:document>"
    )


def build_styles_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{NS}">'
        "<w:docDefaults>"
        "<w:rPrDefault><w:rPr>"
        '<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>'
        '<w:sz w:val="22"/>'
        '<w:szCs w:val="22"/>'
        "</w:rPr></w:rPrDefault>"
        "<w:pPrDefault><w:pPr><w:spacing w:after=\"120\"/></w:pPr></w:pPrDefault>"
        "</w:docDefaults>"
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
        '<w:name w:val="Normal"/>'
        "<w:qFormat/>"
        "<w:rPr>"
        '<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>'
        '<w:sz w:val="22"/>'
        '<w:szCs w:val="22"/>'
        "</w:rPr>"
        "</w:style>"
        '<w:style w:type="paragraph" w:styleId="Title">'
        '<w:name w:val="Title"/>'
        '<w:basedOn w:val="Normal"/>'
        "<w:qFormat/>"
        '<w:pPr><w:spacing w:before="120" w:after="200"/><w:jc w:val="center"/></w:pPr>'
        "<w:rPr>"
        "<w:b/>"
        '<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>'
        '<w:sz w:val="36"/>'
        '<w:szCs w:val="36"/>'
        "</w:rPr>"
        "</w:style>"
        '<w:style w:type="paragraph" w:styleId="Heading1">'
        '<w:name w:val="Heading 1"/>'
        '<w:basedOn w:val="Normal"/>'
        "<w:qFormat/>"
        '<w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr>'
        "<w:rPr>"
        "<w:b/>"
        '<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>'
        '<w:sz w:val="28"/>'
        '<w:szCs w:val="28"/>'
        "</w:rPr>"
        "</w:style>"
        '<w:style w:type="paragraph" w:styleId="Heading2">'
        '<w:name w:val="Heading 2"/>'
        '<w:basedOn w:val="Normal"/>'
        "<w:qFormat/>"
        '<w:pPr><w:spacing w:before="180" w:after="80"/></w:pPr>'
        "<w:rPr>"
        "<w:b/>"
        '<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>'
        '<w:sz w:val="24"/>'
        '<w:szCs w:val="24"/>'
        "</w:rPr>"
        "</w:style>"
        "</w:styles>"
    )


def build_core_xml() -> str:
    now = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties '
        'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        "<dc:title>MindAxis 智能心理疗愈平台产品评测报告</dc:title>"
        "<dc:subject>产品评测</dc:subject>"
        "<dc:creator>Codex</dc:creator>"
        "<cp:keywords>心理疗愈, 产品评测, Agent, FastAPI, React</cp:keywords>"
        "<dc:description>面向心理咨询师与心理疗愈师的产品评测报告。</dc:description>"
        "<cp:lastModifiedBy>Codex</cp:lastModifiedBy>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
        "</cp:coreProperties>"
    )


def build_app_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        "<Application>Microsoft Office Word</Application>"
        "<DocSecurity>0</DocSecurity>"
        "<ScaleCrop>false</ScaleCrop>"
        '<HeadingPairs><vt:vector size="2" baseType="variant"><vt:variant><vt:lpstr>Document</vt:lpstr></vt:variant><vt:variant><vt:i4>1</vt:i4></vt:variant></vt:vector></HeadingPairs>'
        '<TitlesOfParts><vt:vector size="1" baseType="lpstr"><vt:lpstr>MindAxis 智能心理疗愈平台产品评测报告</vt:lpstr></vt:vector></TitlesOfParts>'
        "<Company></Company>"
        "<LinksUpToDate>false</LinksUpToDate>"
        "<SharedDoc>false</SharedDoc>"
        "<HyperlinksChanged>false</HyperlinksChanged>"
        "<AppVersion>16.0000</AppVersion>"
        "</Properties>"
    )


def build_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )


def build_doc_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    )


def build_content_types() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        "</Types>"
    )


def main() -> None:
    with ZipFile(OUT_FILE, "w", ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", build_content_types())
        zf.writestr("_rels/.rels", build_rels())
        zf.writestr("docProps/core.xml", build_core_xml())
        zf.writestr("docProps/app.xml", build_app_xml())
        zf.writestr("word/document.xml", build_document_xml(PARAGRAPHS))
        zf.writestr("word/styles.xml", build_styles_xml())
        zf.writestr("word/_rels/document.xml.rels", build_doc_rels())
    print(OUT_FILE.resolve())


if __name__ == "__main__":
    main()
