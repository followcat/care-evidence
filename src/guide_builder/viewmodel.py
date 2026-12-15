"""Consumer-facing derivation layer (view models and lightweight catalog index).

All derivations read from authoritative product records without altering
data/products.json or hardcoding product counts.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from guide_builder.schema import LISTING_TIER_PURCHASE_VERIFIED

CAT_ORDER = (
    "sunscreen",
    "serum",
    "basics",
    "barrier",
    "cream",
    "bodylotion",
    "bodywash",
    "shampoo",
    "conditioner",
    "toothpaste",
)

BAND_ORDER = (
    ("le100", "≤¥100"),
    ("b300", "≈¥300"),
    ("b500", "≈¥500"),
    ("b1000", "≈¥1000"),
)

BAND_MIDPOINT = {
    "le100": 60.0,
    "b300": 250.0,
    "b500": 450.0,
    "b1000": 1000.0,
}

CHANNEL_GROUP_LABELS = {
    "jd": "京东",
    "tmall": "天猫",
    "official_global": "官网·跨境",
}

CHANNEL_FILTER_OPTIONS = (
    ("jd", "京东"),
    ("tmall", "天猫"),
    ("official_global", "官网·跨境"),
    ("has_link", "有参考购买链"),
)

RELIABILITY_META = {
    "high": {
        "label": "证据较扎实",
        "rank": 3,
        "desc": "有公开人体对照研究，或具备国产／进口特殊化妆品注册人体测试支撑。",
    },
    "mid": {
        "label": "有一定依据",
        "rank": 2,
        "desc": "有同系列配方测试或明确的人体活性研究线索，可结合肤质和预算参考。",
    },
    "basic": {
        "label": "基础配方参考",
        "rank": 1,
        "desc": "主要依据成分原理、公开备案信息或品牌资料，挑选时重点看肤感、预算和耐受。",
    },
}

POSITIVE_PRACTICAL_BADGES = {
    "基础用途优选": ("基础用途优选", 4),
    "对照·选购成立": ("实用评估成立", 3),
    "条件适用": ("条件适用", 2),
    "对照·条件适用": ("特定条件适用", 1),
}

SCENES = (
    {
        "id": "commute-sunscreen",
        "label": "通勤防晒",
        "subtitle": "日常紫外线防护",
    },
    {
        "id": "gentle-cleanse",
        "label": "温和洁面水乳",
        "subtitle": "清洁与基础保湿",
    },
    {
        "id": "barrier-repair",
        "label": "保湿修护舒缓",
        "subtitle": "敏肌泛红与屏障维稳",
    },
    {
        "id": "daily-cream",
        "label": "面霜滋润锁水",
        "subtitle": "日常保湿与锁水修护",
    },
    {
        "id": "targeted-serum",
        "label": "精华调理控油",
        "subtitle": "提亮淡印与周期调理",
    },
    {
        "id": "hair-care",
        "label": "洗发去屑护发",
        "subtitle": "头皮清洁与发丝柔顺",
    },
    {
        "id": "body-care",
        "label": "沐浴身体保湿",
        "subtitle": "温和洗浴与身体润肤",
    },
    {
        "id": "oral-care",
        "label": "防蛀抗敏牙膏",
        "subtitle": "含氟防蛀与抗敏护龈",
    },
    {
        "id": "luxury-select",
        "label": "高端／专柜精选",
        "subtitle": "专柜奢护与高预算线",
    },
)

BARRIER_KEYWORDS = (
    "屏障",
    "修护",
    "舒敏",
    "泛红",
    "敏感",
    "神经酰胺",
    "泛醇",
    "b5",
    "积雪草",
    "依克多因",
)

# ---------------------------------------------------------------------------
# v32 two-tier admission (plan 3.1/3.2, AD-62/AD-63)
#
# L0 qualified records keep the historical seven-gate evaluation untouched.
# L1 ``purchase_verified_pending_results`` records carry the independent
# ``listing`` namespace assembled by the offline policy layer: the four
# purchase-chain gates are closed while result-level evidence stays
# pending/not_retrievable.  The site surfaces L1 with its own badge, filter,
# sort position and copy, never as a recommendation or an efficacy claim.
# ---------------------------------------------------------------------------

#: Machine-readable catalog value for the L1 filter and sort keys.
LISTING_TIER_ID = "listing_pending"

#: AD-63 9-4: the exact consumer-facing badge wording (mirrors v32_policy.py).
LISTING_BADGE_TEXT = "购买链已验·结果待补"
LISTING_BADGE_SUBTEXT = "不作为功效推荐"

#: Full sentence used on L1 detail pages and explanatory surfaces.
LISTING_PUBLIC_NOTICE = "购买链已核验，功效证据待补，不作为推荐"

#: AD-62 C / plan 3.2: sunscreen regulator-endpoint anchor public label.
REGULATOR_ANCHOR_PUBLIC_LABEL = "监管终点、非独立人体试验"

#: Special-cosmetic registration certificate prefixes (imported or domestic).
_SPECIAL_FILING_RE = re.compile(r"国妆特(?:进)?字")

#: On-label SPF / PFA (PA) values accepted only from structured offer text.
_LABEL_SPF_RE = re.compile(r"SPF\s*(\d{1,3})\+?", re.IGNORECASE)
_LABEL_PFA_RE = re.compile(r"PA\s*(\+{1,4})", re.IGNORECASE)

#: Sort ranks used inside every board/cat group: qualified first, L1 after
#: every qualified item but before records without any purchase link.
TIER_RANK_QUALIFIED = 0
TIER_RANK_LISTING_PENDING = 1
TIER_RANK_NO_LINK = 2


# Terms that must never appear in user-visible HTML, JS, CSS, catalog-index.json, or meta.json.
FORBIDDEN_PUBLIC_TERMS = (
    "r44",
    "讨论包",
    "旧门",
    "parts:",
    "verification/",
    "matrix id",
    "dle-",
    "compare_price",
    "asia/shanghai",
    "asia/hong_kong",
    "best-price-mcp",
    "product_search_pro",
    "universal_content_search",
    "content_search",
    "image_search",
    "dead-link",
    "v3定向复核",
    "haina",
    "r41",
    "fill 证据链",
    "未完成实用评估",
    "尚无差异证据或待评",
    "最适合你",
    "闭眼入",
    "根治",
    "本轮",
    "这一轮",
    "海纳",
    "v4.1.1",
    "v4.2",
    "原线索：",
    "2026-11-",
)


def find_forbidden_terms(text: str) -> list[str]:
    """Return any forbidden internal or non-compliant terms present in text."""
    low = text.lower()
    return [term for term in FORBIDDEN_PUBLIC_TERMS if term in low]


def safe_href(url: Any) -> str | None:
    """Allow only http(s) URLs."""
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        return url
    return None


def classify_channel(label: str, href: str) -> str:
    """Normalize a purchase channel into jd / tmall / official_global."""
    dom = urlparse(href).netloc.lower()
    if "京东" in label or "1号会员店" in label or "jd.com" in dom or "3.cn" in dom:
        return "jd"
    if "天猫" in label or "淘宝" in label or "tmall." in dom or "taobao.com" in dom:
        return "tmall"
    return "official_global"


def extract_buy_channels(rec: dict[str, Any]) -> list[dict[str, str]]:
    """Deduplicate purchase channel links while preserving order."""
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    buy = rec.get("buy") or {}

    for ch in buy.get("channels") or []:
        if not isinstance(ch, dict):
            continue
        href = safe_href(ch.get("href"))
        if not href or href in seen:
            continue
        seen.add(href)
        label = str(ch.get("label") or "参考渠道").strip() or "参考渠道"
        group = classify_channel(label, href)
        out.append({
            "label": label,
            "href": href,
            "group": group,
            "groupLabel": CHANNEL_GROUP_LABELS[group],
        })

    href = safe_href(buy.get("buyHref"))
    if href and href not in seen:
        seen.add(href)
        label = str(buy.get("buyLabel") or "参考渠道").strip() or "参考渠道"
        group = classify_channel(label, href)
        out.append({
            "label": label,
            "href": href,
            "group": group,
            "groupLabel": CHANNEL_GROUP_LABELS[group],
        })

    return out


def _clean_sku_terms(s: str) -> str:
    """Replace internal/e-commerce SKU shorthand with consumer-readable wording."""
    s = re.sub(r"是否含氟因\s*SKU\s*而异", "是否含氟因具体款式而异", s)
    s = re.sub(r"抗菌宣称因\s*SKU\s*而异", "抗菌宣称因具体款式而异", s)
    s = re.sub(r"防脱是否特证因\s*SKU\s*而异", "是否具备防脱特证因具体款式而异", s)
    s = re.sub(r"等规格因\s*SKU\s*而异", "等规格因具体款式而异", s)
    s = re.sub(r"育发液是另一\s*SKU", "育发液属于另一款产品", s)
    s = re.sub(r"勿与\s*360°抗敏修护混\s*SKU", "勿与 360° 抗敏修护款混淆", s)
    s = re.sub(r"不同\s*SKU\s*不可共用结果", "不同规格款式不可共用测试结果", s)
    s = re.sub(r"(?:是|为)不同\s*SKU", "属于不同款式", s)
    s = re.sub(r"另有\s*SKU", "属于另一款产品", s)
    s = re.sub(r"对应\s*SKU", "对应款式", s)
    s = re.sub(r"无特证\s*SKU", "无特证款式", s)
    s = re.sub(r"跨境\s*SKU\s*(?:波动|不稳定)", "跨境版本与规格常有变动", s)
    return s


def _strip_workflow_artifacts(s: str) -> str:
    """Shared deterministic cleaner removing internal dates, tool tags, and audit phrasing."""
    # Remove internal 2026-11-* verification stamps while preserving real clinical/NMPA dates.
    s = re.sub(r"本轮核验\s*2026-11-\d{2}(?:\s+Asia/(?:Shanghai|Hong_Kong))?[。.]?", "", s)
    s = re.sub(r"2026-11-\d{2}\s*核到", "", s)
    s = re.sub(r"[（(]\s*2026-11-\d{2}(?:\s+Asia/(?:Shanghai|Hong_Kong)|\s*核)?\s*[，,、]\s*", "（", s)
    s = re.sub(r"[（(]\s*2026-11-\d{2}(?:\s+Asia/(?:Shanghai|Hong_Kong)|\s*核)?\s*[）)]", "", s)
    s = re.sub(r"\s*[·•]\s*2026-11-\d{2}(?:\s+Asia/(?:Shanghai|Hong_Kong))?", "", s)
    s = re.sub(r"2026-11-\d{2}\s+Asia/(?:Shanghai|Hong_Kong)[：:，,、]?\s*", "", s)
    s = re.sub(r"2026-11-\d{2}[：:，,、]?\s*", "", s)

    s = re.sub(r"本轮核验\s*20\d{2}-\d{2}-\d{2}(?:\s+Asia/(?:Shanghai|Hong_Kong))?[。.]?", "", s)
    s = re.sub(r"[（(]\s*20\d{2}-\d{2}-\d{2}\s+Asia/(?:Shanghai|Hong_Kong)\s*[，,、]?\s*", "（", s)
    s = re.sub(r"\s*[·•]\s*20\d{2}-\d{2}-\d{2}\s+Asia/(?:Shanghai|Hong_Kong)", "", s)
    s = re.sub(r"20\d{2}-\d{2}-\d{2}\s+Asia/(?:Shanghai|Hong_Kong)[：:，,、]?\s*", "", s)
    s = re.sub(r"\s*Asia/(?:Shanghai|Hong_Kong)", "", s)

    # Replace internal tool/workflow identifiers with neutral consumer phrasing.
    s = re.sub(r"r41\s*因特字未核跳过[。.]?\s*本轮交叉[：:]\s*", "经公开注册送达信息交叉核对：", s)
    s = re.sub(
        r"nmpa\.gov\.cn\s*原页本轮未打开[。.]?\s*",
        "具体文号请以国家药监局官网或「化妆品监管」App 实时查询为准。",
        s,
    )
    s = re.sub(r"best-price-mcp\s+compare_price\s*", "参考渠道线索：", s)
    s = re.sub(r"前期\s*compare_price\s*[／/]\s*haina\s*", "前期电商线索：", s)
    s = re.sub(r"compare_price\s*[／/]\s*haina[：:]?\s*", "参考渠道线索：", s)
    s = re.sub(r"haina\s*[／/]\s*compare_price[：:]?\s*", "参考渠道线索：", s)
    s = re.sub(r"haina\s*product_search_pro\s*", "参考渠道线索：", s)
    s = re.sub(r"content_search\s*[／/]\s*universal_content_search\s*", "公开内容检索", s)
    s = re.sub(r"universal_content_search\s*", "公开渠道检索", s)
    s = re.sub(r"content_search\s*", "公开内容检索", s)
    s = re.sub(r"compare_price\s*本轮[^。；;]*[。；;]?\s*", "", s)
    s = re.sub(r"compare_price[：:]?\s*", "参考渠道线索：", s)
    s = re.sub(r"（haina\s*线索，须回平台核验([^）]*)）", r"（需回平台核对\1）", s)
    s = re.sub(r"haina\s*线索[：:]\s*", "参考渠道线索：", s)
    s = re.sub(r"本轮\s*haina\s*仅见", "平台检索曾见", s)
    s = re.sub(r"以海纳自营线索为准", "以平台自营线索为准", s)
    s = re.sub(r"haina\s*", "参考渠道线索：", s)
    s = re.sub(r"多版本扣\s*D−1\s*→\s*S9", "多版本并存需区分具体包装", s)

    # Clean internal "本轮" audit phrasing without distorting real facts.
    s = re.sub(r"（本轮打开\s*MDPI\s*全文）", "（已核对 MDPI 全文）", s)
    s = re.sub(r"（本轮打开登记[：:]", "（已核对试验登记：", s)
    s = re.sub(r"[；;]\s*本轮打开\s*Springer\s*PDF", "（已核对 Springer 全文）", s)
    s = re.sub(r"[。.]\s*本轮打开\s*PMC\s*全文", "（已核对 PMC 全文）", s)
    s = re.sub(
        r"（本轮检索到官方\s*URL，抓取超时未逐条核\s*INCI）",
        "（已收录官方页面，具体全成分以包装标签为准）",
        s,
    )
    s = re.sub(r"（本轮打开[^）]*）", "", s)
    s = re.sub(r"[；;，,]\s*本轮(?:核验|检索)", "", s)
    s = re.sub(r"本轮未打开\s*nmpa\.gov\.cn\s*原页（WAF）", "暂未直接打开国家药监局官网原页", s)
    s = re.sub(r"本轮未打开NMPA官方送达原页", "暂未直接核对国家药监局送达原页", s)
    s = re.sub(r"（本轮待核）", "（官方旗舰直链待核实）", s)
    s = re.sub(r"本轮未采到稳定公开特字编号", "暂未收录稳定公开的特字编号", s)
    s = re.sub(r"本轮公开特字编号未稳定采到", "暂未收录稳定公开的特字编号", s)
    s = re.sub(r"本轮未采到天猫官方旗舰直链", "暂未收录天猫官方旗舰直链", s)
    s = re.sub(r"本轮未见官方旗舰直链", "暂未收录官方旗舰直链", s)
    s = re.sub(r"本轮无官方旗舰直链", "暂未收录官方旗舰直链", s)
    s = re.sub(r"京东本轮暂无稳定自营链", "京东暂缺稳定自营链", s)
    s = re.sub(r"本轮未确认京东自营", "京东自营渠道暂未确认", s)
    s = re.sub(r"本轮未核到具体文号故不抬\s*E", "暂未核到具体特字文号", s)
    s = re.sub(r"本轮未核到具体文号", "暂未核到具体文号", s)
    s = re.sub(r"本轮未核(?:到)?稳定透明％", "暂未公开稳定透明浓度占比", s)
    s = re.sub(r"％未在本轮核稳，不能按透明浓度外推到\s*E3", "具体浓度百分比未公开，暂不按已知浓度参考", s)
    s = re.sub(r"本轮未录完整滤光剂表", "暂未收录完整滤光剂表", s)
    s = re.sub(r"本轮未核到独立本品对照临床试验", "暂未见本品独立对照临床试验", s)
    s = re.sub(r"本轮未核到独立本品临床试验", "暂未见本品独立临床试验", s)
    s = re.sub(r"本轮未见独立本品对照研究", "暂未见本品独立对照研究", s)
    s = re.sub(r"本品命名对照人体本轮未核", "暂未见本品命名对照人体研究", s)
    s = re.sub(r"本品同终点标准化人体仪器学本轮未核", "暂未见本品标准化人体仪器测试", s)
    s = re.sub(r"本轮所见以跨境装为主", "目前多见跨境版本", s)
    s = re.sub(r"本轮比价多命中乳霜小样故链走官网", "电商检索多见乳霜小样，故先提供品牌官网页面", s)
    s = re.sub(r"本轮多为专卖／第三方", "电商常见专卖／第三方店铺", s)
    s = re.sub(r"未见本轮可核文号", "暂未见可核对的特字文号", s)
    s = re.sub(r"本轮\s*E5\s*封顶可考虑", "目前暂不归入高确定性对照档", s)
    s = re.sub(r"本轮", "目前", s)

    # Clean internal near-duplicate D-deduction & SKU wording for public readability.
    s = re.sub(r"[；;]\s*同表\s*[\w-]+\s*近亲可扣\s*D", "（与同系列或同类条目并存，避免重复高估差异化信号）", s)
    s = re.sub(r"与同表[^；。]*近亲\s*→\s*E2·可扣\s*D", "与同系列或同类条目并存（E2）", s)
    s = re.sub(r"＋同牌近亲\s*→\s*E2·扣\s*D", "，且与同品牌其它条目并存（E2）", s)
    s = re.sub(r"与同表[\w-]+近亲", "与同系列或同类条目并存", s)
    s = _clean_sku_terms(s)

    s = re.sub(r"[（(]\s*[，,、]?\s*[）)]", "", s)
    s = re.sub(r"（需回平台核对）", "（需回平台核对实时信息）", s)
    s = re.sub(r"(?:参考渠道线索[：:]\s*){2,}", "参考渠道线索：", s)
    s = re.sub(r"参考渠道线索[：:]\s*天猫旗舰线索[：:]\s*", "天猫旗舰参考线索：", s)
    s = re.sub(r"\s+([，,。；;])", r"\1", s)
    return s


def clean_general_text(text: Any) -> str:
    """Strip internal tool names, audit dates, and workflow jargon from cites/price/channelNote."""
    if not isinstance(text, str):
        return ""
    s = text.strip()
    if not s:
        return ""
    s = _strip_workflow_artifacts(s)
    s = re.sub(r"→\s*不抬推荐", "，暂不按充分人体证据采信", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ·；;，,")
    return s


def clean_consumer_text(text: Any, *, field: str = "") -> str:
    """Make suit/role/drawback/caution/actives/endpoint/official consumer-friendly without altering facts."""
    if not isinstance(text, str):
        return ""
    s = text.strip()
    if not s:
        return ""
    s = _strip_workflow_artifacts(s)
    s = re.sub(r"（浓度外推）", "（按成分浓度参考）", s)
    if field == "suit":
        s = re.sub(r"[，,；;]\s*不作推荐$", "（仅作同类对比参考）", s)
    else:
        s = re.sub(r"[，,；;]\s*不作推荐(?=[；;]|$)", "；仅作信息整理，不作购买推荐", s)
    s = re.sub(r"[；;]\s*不作推荐主终点清洁力", "；不以单纯清洁力作为核心依据", s)
    s = re.sub(r"洗净力不作推荐主终点", "单纯洗净力不作为核心依据", s)
    s = re.sub(r"[，,]?\s*不作推荐主终点", "，不作为核心功效依据", s)
    s = re.sub(r"美白(?:宣称)?不作推荐主终点", "美白宣称不作为主要功效依据", s)
    s = re.sub(r"公开结果有限故\s*E5", "公开试验结果有限", s)
    s = re.sub(r"不能过\s*E6\s*质量门", "试验对照设计不足（未达更高证据等级）", s)
    s = re.sub(r"，不过\s*E6", "，未达更高证据等级", s)
    s = re.sub(r"；\s*不作\s*E6", "；暂未达到独立对照试验高证据标准", s)
    s = re.sub(r"氨基酸洁面不自动等于\s*E≥6", "氨基酸洁面本身不等同于有充分临床对照研究", s)
    s = re.sub(r"，否则不能套用本分", "，否则不宜套用本条证据评价", s)
    s = re.sub(r"未核号不抬\s*E", "未核到具体文号时不计入高确定性证据", s)
    s = re.sub(r"美白去渍叙事不抬\s*E", "美白去渍宣传不计入防蛀核心证据", s)
    s = re.sub(r"无已核文号则不能按防脱特证计\s*E6", "未核到防脱特证文号前，不按特殊用途防脱功效计入", s)
    s = re.sub(r"不可外推同等\s*E", "不可直接等同其临床证据", s)
    s = re.sub(r"→\s*不抬推荐", "，不按充分人体证据采信", s)
    s = re.sub(r"京东稳定单链待补", "暂缺京东稳定单品直链", s)
    s = re.sub(r"[；;]\s*与\s*[\w-]+\s*近亲可扣\s*D", "；注意与同系列同类产品区分", s)
    s = re.sub(r"[；;]\s*与芙清凝胶/洁面近亲可扣\s*D", "；注意与芙清凝胶、洁面等不同形态区分", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ·；;，,")
    return s


def clean_grade_text(text: Any) -> str:
    """Clean internal version prefixes and scoring shorthand inside legacy.grade."""
    if not isinstance(text, str):
        return ""
    s = text.strip()
    if not s:
        return ""
    s = _strip_workflow_artifacts(s)
    s = re.sub(r"^v4\.\d+(?:\.\d+)?[：:]\s*", "", s)
    s = re.sub(r"原线索[：:]\s*", "补充依据：", s)
    s = re.sub(r"刺激风险记\s*R−1", "存在一定刺激风险（已在风险评估中扣减）", s)
    s = re.sub(r"按\s*v4\.2\s*防晒\s*SPF/PFA\s*监管同终点\s*E7", "按防晒 SPF/PFA 特证监管标准归入高确定性层级（E7）", s)
    s = re.sub(r"按\s*v4\.2\s*有限桥接升至\s*E4", "基于本品单臂人体仪器测试有限桥接至中等等级（E4）", s)
    s = re.sub(
        r"按\s*v4\.2\s*为\s*E5，质量门未过不得\s*E6，不能推荐",
        "计为中上证据参考（E5），因对照与报告细节限制未达更高证据标准（E6）",
        s,
    )
    s = re.sub(r"按\s*v4\.2\s*最多\s*E4，不能推荐", "暂按中等等级（E4）参考", s)
    s = re.sub(r"按\s*v4\.2\s*外推\s*E3，不能推荐", "按成分原理参考（E3），暂不作为充分人体证据推荐", s)
    s = re.sub(
        r"对照／组合／版本不足以过\s*E6\s*质量门，按\s*v4\.2\s*给\s*E5",
        "因对照部位、联合使用及版本差异未达高确定性独立对照标准（E6），归入中上证据参考（E5）",
        s,
    )
    s = re.sub(r"按\s*v4\.2\s*给\s*E6", "综合核查归入 E6", s)
    s = re.sub(r"按统一帽≤3", "暂归入中等偏基础证据等级（≤E3）", s)
    s = re.sub(r"表内少见油膏／角鲨烷洁面层次，故作多样性加厚[。.]?\s*", "", s)
    s = re.sub(r"[；;]\s*已有乳液／洁面／身体乳，本条补水剂", "；属于同品牌水剂单品补充", s)
    s = re.sub(r"[；;]\s*表内已有绿吕护发素，本条补洗发", "；属于同系列洗发单品补充", s)
    s = re.sub(r"勿与已跳过的三重神经酰胺乳或婴儿倍润霜混条", "注意与同品牌三重神经酰胺乳或婴儿倍润霜区分", s)
    s = re.sub(
        r"(?:——|[；;])\s*(?:独立评可推荐路径，)?(?:表内(?:近亲)?扣\s*D|与[^；。]*近亲(?:可)?扣\s*D|近亲[^；。]*扣\s*D(?:→可考虑)?|独立挂载可考虑，表内扣\s*D)",
        "（与同系列或同类条目并存，避免重复高估差异化信号）",
        s,
    )
    s = re.sub(r"[；;]\s*E\s*封顶可考虑", "；目前暂不归入高确定性对照档", s)
    s = re.sub(r"按无本品同终点桥接给\s*E2，不能推荐", "因缺本品同终点对照研究，归入基础参考（E2）", s)
    s = re.sub(r"→\s*按\s*E2，不抬推荐", "，暂归入基础参考（E2）", s)
    s = re.sub(r"[，,；;]\s*不能推荐(?=[。；;]|$)", "", s)
    s = re.sub(r"[，,；;]\s*不抬推荐(?=[。；;]|$)", "", s)
    s = re.sub(r"不能过随机／可信对照质量门", "未满足随机空白对照试验标准", s)
    s = re.sub(r"质量门：", "核验要点：", s)
    s = re.sub(r"质量门除([^外]+)外可过", r"除\1外均符合核验要求", s)
    s = re.sub(r"不得\s*E5/E6[：:]", "不能计为高确定性独立对照：", s)
    s = re.sub(r"；\s*U2·V1\s*→\s*S10", "", s)
    s = re.sub(r"；\s*平价\s*V2\s*→\s*S11", "", s)
    s = re.sub(r"；\s*中等价\s*V1\s*→\s*S10", "", s)
    s = re.sub(r"只能E5\+D1", "仅可作为联合护理的中上证据参考", s)
    s = re.sub(r"旧分明确为", "既往评估为", s)
    s = re.sub(r"br-curel（屏障）维持原分", "同系列屏障修护款维持既有评价", s)
    s = re.sub(r"（E[1-7]）", "", s)
    s = re.sub(r"（≤E3）", "", s)
    s = re.sub(r"按防晒\s*SPF/PFA\s*特证监管标准归入高确定性层级（E7）", "按防晒 SPF/PFA 特证监管标准归入高确定性层级", s)
    s = re.sub(r"基于本品单臂人体仪器测试有限桥接至中等等级（E4）", "基于本品单臂人体仪器测试有限桥接至中等等级", s)
    s = re.sub(r"计为中上证据参考（E5），因对照与报告细节限制未达更高证据标准（E6）", "计为中上证据参考，因对照与报告细节限制未达更高证据标准", s)
    s = re.sub(r"暂按中等等级（E4）参考", "暂按中等等级参考", s)
    s = re.sub(r"按成分原理参考（E3），暂不作为充分人体证据推荐", "按成分原理参考，暂不作为充分人体证据推荐", s)
    s = re.sub(r"因对照部位、联合使用及版本差异未达高确定性独立对照标准（E6），归入中上证据参考（E5）", "因对照部位、联合使用及版本差异未达高确定性独立对照标准，归入中上证据参考", s)
    s = re.sub(r"暂归入中等偏基础证据等级（≤E3）", "暂归入中等偏基础证据等级", s)
    s = re.sub(r"因缺本品同终点对照研究，归入基础参考（E2）", "因缺本品同终点对照研究，归入基础参考", s)
    s = re.sub(r"暂归入基础参考（E2）", "暂归入基础参考", s)
    s = re.sub(r"不能E5；最多4", "不能直接计入中上证据层级（最多按中等参考看待）", s)
    s = re.sub(r"不能证明单瓶温和性达\s*E5", "不能单独作为高确定性温和证据", s)
    s = re.sub(r"公开全文未见则不作\s*E≥6", "公开全文未见前不按高确定性独立对照计数", s)
    s = re.sub(r"难过\s*E≥6", "难以达到高确定性独立对照标准", s)
    s = re.sub(r"高档外推仍\s*E≤3", "高浓度档仅作偏基础成分参考", s)
    s = re.sub(r"知名品牌不额外给\s*E", "知名品牌不额外加分", s)
    s = re.sub(r"按(?:监管)?防晒路径\s*E7", "按防晒特证监管标准归入高确定性层级", s)
    s = re.sub(r"按国行／特进字包装给监管\s*E7", "按国行特证包装归入高确定性层级", s)
    s = re.sub(r"按(?:含氟|防蛀)专著(?:路径)?\s*E6", "按含氟防蛀专著标准归入高确定性层级", s)
    s = re.sub(r"局部氟防[龋蛀]证据充分，按含氟专著\s*E6", "局部含氟防蛀证据充分，按含氟防蛀专著标准归入高确定性层级", s)
    s = re.sub(r"E6\s*强制人体美白法", "高确定性人体美白对照试验", s)
    s = re.sub(r"本品同终点\s*E6", "本品同终点高确定性对照", s)
    s = re.sub(r"不作\s*E6", "暂未达到高确定性独立对照标准", s)
    s = re.sub(r"综合核查归入\s*E6", "综合核查归入高确定性层级", s)
    s = re.sub(r"厂家资助不自动\s*E7", "厂家资助不自动升入最高级", s)
    s = re.sub(r"（与同系列或同类条目并存，避免重复高估差异化信号）\s*→\s*E2", "（与同系列或同类条目并存，避免重复高估差异化信号）", s)
    s = re.sub(r"证据弱-中等\s*E2", "证据偏弱至中等", s)
    s = re.sub(r"按成分外推\s*E[1-3]", "按成分原理参考", s)
    s = re.sub(r"成分外推\s*E[1-3]", "按成分原理参考", s)
    s = re.sub(r"外推\s*E[1-3]", "按成分原理参考", s)
    s = re.sub(r"→\s*E[1-6]", "", s)
    s = re.sub(r"→\s*E≤3", "，暂归入中等偏基础证据等级", s)
    s = re.sub(r"标％则\s*E≤3", "标注具体浓度则归入偏基础成分参考", s)
    s = re.sub(r"成分外推\s*E≤3", "按偏基础成分原理参考", s)
    s = re.sub(r"成分／同线弱外推≤3", "成分及同系列参考依据较弱", s)
    s = re.sub(r"同线桥接最多4", "同系列桥接最高按中等证据看待", s)
    s = re.sub(r"12周组合照为E5\+D1", "12 周组合对照仅反映联用表现", s)
    s = re.sub(r"E2\s*封顶证据弱", "总体依据偏基础", s)
    s = re.sub(r"E1–2\s*边界取\s*E1\s*品牌", "主要为品牌日常护理叙事", s)
    s = re.sub(r"不足\s*–3\s*取\s*E2", "不足，归入基础参考", s)
    s = re.sub(r"E1\s*品牌级", "主要为品牌资料", s)
    s = re.sub(r"E1\s*对照", "仅供对比参考", s)
    s = re.sub(r"不作\s*E≥6", "不按高确定性独立对照计数", s)
    s = re.sub(r"仍难\s*E≥6", "难以达到高确定性独立对照标准", s)
    s = re.sub(r"推荐请看同品牌\s*ba-fuqing-col-liq（([^）]+)）", r"可另查看同品牌 II 型液体敷料（\1）", s)
    s = re.sub(r"[，,；;]\s*E[1-5](?=[，,；;。.]|$)", "", s)
    s = re.sub(r"E[1-5](?=[，,；;。.]|$)", "", s)
    s = re.sub(r"清洁力不能抬推荐", "单纯清洁力不作为主要依据", s)
    s = re.sub(r"不得套用本分", "不得套用本条证据评价", s)
    s = re.sub(r"与表内\s*", "与同系列", s)
    s = re.sub(r"表内已有", "同系列已有", s)
    s = re.sub(r"\s+([，,。；;])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ·；;，,")
    return s


def clean_buy_note(raw_note: Any) -> str:
    """Clean internal dates, tool names, and link-audit logs from buyNote while keeping AD-9 caveats."""
    if not isinstance(raw_note, str) or not raw_note.strip():
        return ""

    # Strip full multi-clause internal re-verification audit block before splitting on semicolons.
    text = re.sub(r"[；;]\s*2026-11-26\s+v3定向复核[\s\S]*$", "", raw_note.strip())
    is_aveeno_eczema = "宝宝湿疹" in raw_note and "141g" in raw_note

    out_clauses: list[str] = []
    for clause in (c.strip() for c in text.split("；") if c.strip()):
        if re.match(r"^2026-11-(?:26|30)\s+购买链证据更新[：:]", clause) or re.search(
            r"失效主链已按.*替换", clause
        ):
            if "原主链已失效/下架" in clause:
                out_clauses.append("原参考链接已失效或下架，暂未核到稳定的官方或自营渠道")
            continue
        if "补链候选与失效链替换不同" in clause or "fill 证据链" in clause or "dead-link" in clause:
            continue
        if re.match(r"^本轮未核到", clause):
            continue
        m_unfilled = re.match(r"^本轮未填天猫[（(]([^）)]+)[）)]", clause)
        if m_unfilled:
            out_clauses.append(f"天猫端提示：{m_unfilled.group(1)}")
            continue
        if re.match(r"^购买前复核版本与实时价", clause):
            continue

        # Preserve dated consumer caveats (AD-9 2026-12-01 and later) without timestamp boilerplate.
        clause = re.sub(
            r"^20\d{2}-\d{2}-\d{2}(?:\s+[^：:；;]{0,20}(?:更新|核验)[：:]?|[：:])\s*",
            "",
            clause,
        )
        clause = re.sub(r"^保留原京东品牌聚合链[，,]追加\s*", "另附", clause)
        clause = re.sub(r"^补入", "另附", clause)
        clause = re.sub(r"[，,]?\s*证据见本站方法说明$", "", clause)
        clause = clause.replace("现有参考价区间维持不变，", "参考价区间仅作预算参考，")

        # Strip date & timezone stamps (including internal 20\d{2}-\d{2}-\d{2} checks).
        clause = re.sub(r"20\d{2}-\d{2}-\d{2}\s*核到", "", clause)
        clause = re.sub(r"[（(]\s*20\d{2}-\d{2}-\d{2}\s+Asia/(?:Shanghai|Hong_Kong)\s*[）)]", "", clause)
        clause = re.sub(r"\s*[·•]\s*20\d{2}-\d{2}-\d{2}(?:\s+Asia/(?:Shanghai|Hong_Kong))?", "", clause)
        clause = re.sub(r"haina\s*[／/]\s*20\d{2}-\d{2}-\d{2}\s+Asia/(?:Shanghai|Hong_Kong)[：:]\s*", "", clause)
        clause = re.sub(r"\s*20\d{2}-\d{2}-\d{2}(?:\s+Asia/(?:Shanghai|Hong_Kong))?$", "", clause)

        # Clean tool names & internal shorthand.
        clause = re.sub(r"haina\s*[／/]\s*compare_price[：:]?\s*", "", clause)
        clause = re.sub(r"compare_price\s*[／/]\s*haina[：:]?\s*", "", clause)
        clause = re.sub(r"compare_price\s*本轮无稳定官方直链[，,]?\s*", "", clause)
        clause = re.sub(r"compare_price\s*本轮无命中[。.]?\s*", "", clause)
        clause = re.sub(r"compare_price\s*", "", clause)
        clause = re.sub(r"本轮\s*haina\s*仅见", "曾见", clause)
        clause = re.sub(r"本轮\s*haina\s*未见", "暂未见", clause)
        clause = re.sub(r"haina\s*", "", clause)
        clause = clause.replace("渠道工具结果只作线索", "当前渠道信息仅作参考线索")
        clause = clause.replace("写入前务必看清 SKU", "下单前务必核清具体规格与版本")
        clause = clause.replace("本轮未填天猫", "暂未收录天猫直链")
        clause = clause.replace("京东仍无自营/品牌旗舰", "京东暂缺自营或品牌旗舰")
        clause = clause.replace("京东单链待补", "暂缺京东单品直链")
        clause = clause.replace("护发素单链待补", "暂缺护发素单品直链")
        clause = clause.replace("京东稳定链待铺开", "暂缺京东稳定单品直链")
        clause = clause.replace("推荐改看 HL-II", "可另看同品牌 II 型液体敷料 HL-II")
        clause = _clean_sku_terms(clause)

        clause = re.sub(r"\s{2,}", " ", clause).strip(" ·•，,。.")
        if clause and clause not in out_clauses:
            out_clauses.append(clause)

    if is_aveeno_eczema:
        out_clauses.append("注意区分成人湿疹霜与婴儿保湿霜，勿混购")

    return "；".join(out_clauses)


def derive_reliability(rec: dict[str, Any]) -> tuple[str, str, int, str]:
    """Map legacy E/verdict into 3 consumer-facing reliability tiers."""
    leg = rec.get("legacy") or {}
    e = leg.get("E")
    e_num = e if isinstance(e, (int, float)) else 0
    verdict = leg.get("verdict")

    if e_num >= 6 or verdict == "rec":
        rel_id = "high"
    elif e_num >= 3 or verdict == "consider":
        rel_id = "mid"
    else:
        rel_id = "basic"

    meta = RELIABILITY_META[rel_id]
    return rel_id, meta["label"], meta["rank"], meta["desc"]


def derive_practical_badge(rec: dict[str, Any]) -> tuple[str | None, int]:
    """Return consumer-friendly positive practical evaluation badge for cards."""
    v5 = rec.get("v5") or {}
    status = v5.get("p_status")
    if v5.get("p_evaluated") and status in POSITIVE_PRACTICAL_BADGES:
        return POSITIVE_PRACTICAL_BADGES[status]
    return None, 0


def is_listing_pending(rec: dict[str, Any]) -> bool:
    """Return True for an admitted L1 record carrying the listing namespace."""
    listing = rec.get("listing")
    return bool(
        isinstance(listing, dict)
        and listing.get("tier") == LISTING_TIER_PURCHASE_VERIFIED
    )


def derive_listing_tier(rec: dict[str, Any]) -> str | None:
    """Machine-readable listing tier for catalog items (None == L0 qualified)."""
    return LISTING_TIER_ID if is_listing_pending(rec) else None


def derive_listing_notice(rec: dict[str, Any]) -> dict[str, str] | None:
    """Consumer-facing L1 badge/notice copy; absent for qualified records."""
    if not is_listing_pending(rec):
        return None
    listing = rec.get("listing") or {}
    badge_text = str(listing.get("badge_text") or LISTING_BADGE_TEXT)
    badge_subtext = str(listing.get("badge_subtext") or LISTING_BADGE_SUBTEXT)
    public_notice = str(listing.get("public_notice") or LISTING_PUBLIC_NOTICE)
    return {
        "tier": LISTING_TIER_ID,
        "badgeText": badge_text,
        "badgeSubtext": badge_subtext,
        "publicNotice": public_notice,
    }


def derive_tier_rank(rec: dict[str, Any], channels: list[dict[str, str]] | None = None) -> int:
    """Group sort rank: qualified records first, L1 next, no-link records last."""
    if is_listing_pending(rec):
        return TIER_RANK_LISTING_PENDING
    if channels is None:
        channels = extract_buy_channels(rec)
    if not channels:
        return TIER_RANK_NO_LINK
    return TIER_RANK_QUALIFIED


def derive_regulator_anchor_note(rec: dict[str, Any]) -> str | None:
    """Sunscreen-only regulator-endpoint label note (AD-62 C, fail-closed).

    The note is shown only for cat=sunscreen records that carry both a special
    cosmetic registration certificate (国妆特字/国妆特进字) and structured
    on-label SPF/PFA evidence.  Title-only values never qualify, and the note
    is never emitted for any other category.
    """
    if rec.get("cat") != "sunscreen":
        return None
    blob = " ".join(
        str(rec.get(key) or "")
        for key in (
            "price",
            "channel",
            "official",
            "actives",
            "endpoint",
            "cites",
            "role",
            "drawback",
            "caution",
        )
    )
    buy_note = ""
    buy = rec.get("buy")
    if isinstance(buy, dict):
        buy_note = str(buy.get("buyNote") or "")
    label_text = f"{blob} {buy_note}"
    has_special_cert = bool(_SPECIAL_FILING_RE.search(label_text))
    has_structured_label = bool(
        _LABEL_SPF_RE.search(label_text) or _LABEL_PFA_RE.search(label_text)
    )
    if not (has_special_cert and has_structured_label):
        return None
    return REGULATOR_ANCHOR_PUBLIC_LABEL


def derive_scenes(rec: dict[str, Any]) -> list[str]:
    """Assign high-frequency daily shopping scenes; rx items always get []."""
    if rec.get("board") != "daily":
        return []

    cat = rec.get("cat")
    scenes: list[str] = []

    if cat == "sunscreen":
        scenes.append("commute-sunscreen")
    elif cat == "basics":
        scenes.append("gentle-cleanse")
    elif cat == "barrier":
        scenes.append("barrier-repair")
    elif cat == "cream":
        scenes.append("daily-cream")
    elif cat == "serum":
        scenes.append("targeted-serum")
    elif cat in {"shampoo", "conditioner"}:
        scenes.append("hair-care")
    elif cat in {"bodywash", "bodylotion"}:
        scenes.append("body-care")
    elif cat == "toothpaste":
        scenes.append("oral-care")

    if cat in {"cream", "basics", "serum"}:
        blob = " ".join(
            str(rec.get(k) or "") for k in ("product", "role", "suit", "actives")
        ).lower()
        if any(kw in blob for kw in BARRIER_KEYWORDS):
            scenes.append("barrier-repair")

    if rec.get("band") == "b1000":
        scenes.append("luxury-select")

    return scenes


def derive_price_sort(band: str, price_text: str) -> float:
    """Derive numeric sort key from explicit RMB hints, falling back to band midpoint."""
    matches = re.findall(r"¥\s*([0-9]+(?:\.[0-9]+)?)", price_text or "")
    if matches:
        nums = [float(x) for x in matches[:2]]
        return round(sum(nums) / len(nums), 1)
    return BAND_MIDPOINT.get(band, 9999.0)


def short_board_label(board: str) -> str:
    return "日常个护" if board == "daily" else "治疗／创面"


def build_catalog_item(rec: dict[str, Any]) -> dict[str, Any]:
    """Build one lightweight item entry for dist/data/catalog-index.json."""
    board = rec["board"]
    rel_id, rel_label, rel_rank, _ = derive_reliability(rec)
    practical_badge, practical_rank = derive_practical_badge(rec)
    channels = extract_buy_channels(rec)
    cleaned_price = clean_general_text(rec.get("price") or "")
    cleaned_channel = clean_general_text(rec.get("channel") or "")
    leg = rec.get("legacy") or {}
    e_val = leg.get("E")

    item: dict[str, Any] = {
        "id": rec["id"],
        "product": rec["product"],
        "board": board,
        "boardLabel": short_board_label(board),
        "cat": rec["cat"],
        "catLabel": rec["cat_label"],
        "band": rec["band"],
        "bandLabel": rec["band_label"],
        "price": cleaned_price,
        "priceSort": derive_price_sort(rec["band"], cleaned_price),
        "suit": clean_consumer_text(rec.get("suit") or "", field="suit"),
        "role": clean_consumer_text(rec.get("role") or "", field="role"),
        "drawback": clean_consumer_text(rec.get("drawback") or "", field="drawback"),
        "caution": clean_consumer_text(rec.get("caution") or "", field="caution"),
        "actives": clean_consumer_text(rec.get("actives") or "", field="actives"),
        "channelNote": cleaned_channel,
        "reliability": rel_id,
        "reliabilityLabel": rel_label,
        "reliabilityRank": rel_rank,
        "evidenceWeight": e_val if isinstance(e_val, int) else 0,
        "practicalRank": practical_rank,
        "scenes": derive_scenes(rec),
        "channels": [
            {"label": ch["label"], "href": ch["href"], "group": ch["group"]}
            for ch in channels
        ],
        "channelGroups": sorted({ch["group"] for ch in channels}),
        "hasLink": bool(channels),
    }
    if practical_badge:
        item["practicalBadge"] = practical_badge

    # v32 two-tier admission: L1 listing-pending records carry an independent
    # machine tier, a non-recommendation badge and a group sort rank that keeps
    # them after every qualified item but before no-link records (AD-63 9-5).
    listing_notice = derive_listing_notice(rec)
    if listing_notice is not None:
        item["listingTier"] = LISTING_TIER_ID
        item["listingBadgeText"] = listing_notice["badgeText"]
        item["listingBadgeSubtext"] = listing_notice["badgeSubtext"]
        item["listingNotice"] = listing_notice["publicNotice"]
        item["tierRank"] = TIER_RANK_LISTING_PENDING
    elif not channels:
        item["tierRank"] = TIER_RANK_NO_LINK
    else:
        item["tierRank"] = TIER_RANK_QUALIFIED
    regulator_note = derive_regulator_anchor_note(rec)
    if regulator_note is not None:
        item["regulatorAnchorLabel"] = regulator_note
    return item


def build_catalog_index(products: list[dict[str, Any]]) -> dict[str, Any]:
    """Build the full lightweight public catalog index with dynamic counts and facets."""
    items = [build_catalog_item(rec) for rec in products]
    daily_count = sum(1 for item in items if item["board"] == "daily")
    rx_count = sum(1 for item in items if item["board"] == "rx")

    cat_labels: dict[str, str] = {}
    cat_daily: dict[str, int] = {}
    cat_rx: dict[str, int] = {}
    scene_counts: dict[str, int] = {scene["id"]: 0 for scene in SCENES}
    band_counts: dict[str, int] = {band_id: 0 for band_id, _ in BAND_ORDER}
    band_labels: dict[str, str] = dict(BAND_ORDER)
    listing_pending_count = 0
    regulator_anchor_count = 0

    for item in items:
        cat = item["cat"]
        cat_labels.setdefault(cat, item["catLabel"])
        if item["board"] == "daily":
            cat_daily[cat] = cat_daily.get(cat, 0) + 1
        else:
            cat_rx[cat] = cat_rx.get(cat, 0) + 1
        for sc in item["scenes"]:
            scene_counts[sc] = scene_counts.get(sc, 0) + 1
        b = item["band"]
        band_counts[b] = band_counts.get(b, 0) + 1
        band_labels.setdefault(b, item["bandLabel"])
        if item.get("listingTier") == LISTING_TIER_ID:
            listing_pending_count += 1
        if item.get("regulatorAnchorLabel"):
            regulator_anchor_count += 1

    ordered_cats = list(CAT_ORDER) + sorted(set(cat_labels) - set(CAT_ORDER))
    cat_facets = [
        {
            "id": cat,
            "label": cat_labels[cat],
            "dailyCount": cat_daily.get(cat, 0),
            "rxCount": cat_rx.get(cat, 0),
        }
        for cat in ordered_cats
        if cat in cat_labels
    ]

    scene_facets = [
        {
            "id": sc["id"],
            "label": sc["label"],
            "subtitle": sc["subtitle"],
            "count": scene_counts.get(sc["id"], 0),
        }
        for sc in SCENES
    ]

    ordered_bands = [b for b, _ in BAND_ORDER] + sorted(set(band_counts) - {b for b, _ in BAND_ORDER})
    band_facets = [
        {
            "id": b,
            "label": band_labels.get(b, b),
            "count": band_counts.get(b, 0),
        }
        for b in ordered_bands
        if band_counts.get(b, 0) > 0
    ]

    return {
        "version": 1,
        "generatedBy": "src/build.py",
        "counts": {
            "total": len(items),
            "daily": daily_count,
            "rx": rx_count,
            "withLinks": sum(1 for item in items if item["hasLink"]),
            "listingPending": listing_pending_count,
            "regulatorAnchor": regulator_anchor_count,
        },
        "facets": {
            "boards": [
                {"id": "daily", "label": "日常个护", "count": daily_count},
                {"id": "rx", "label": "治疗／创面", "count": rx_count},
            ],
            "cats": cat_facets,
            "scenes": scene_facets,
            "bands": band_facets,
            "channels": [
                {"id": cid, "label": clabel} for cid, clabel in CHANNEL_FILTER_OPTIONS
            ],
            "reliabilities": [
                {
                    "id": rid,
                    "label": RELIABILITY_META[rid]["label"],
                    "desc": RELIABILITY_META[rid]["desc"],
                }
                for rid in ("high", "mid", "basic")
            ],
            "listingTiers": [
                {
                    "id": LISTING_TIER_ID,
                    "label": LISTING_BADGE_TEXT,
                    "subtext": LISTING_BADGE_SUBTEXT,
                    "count": listing_pending_count,
                }
            ],
        },
        "items": items,
    }


def _verdict_plain_label(verdict: str | None) -> str:
    return {
        "rec": "有直接人体对照或特证人体测试支撑",
        "consider": "有同系列配方或成分人体研究线索",
        "weak": "以成分原理、备案或品牌资料为主",
        "skip": "暂缺可靠人体研究依据",
    }.get(verdict or "", "证据待进一步核实")


def build_detail_viewmodel(rec: dict[str, Any]) -> dict[str, Any]:
    """Build consumer-facing + evidence-audit view model for p/<id>/index.html."""
    board = rec["board"]
    rel_id, rel_label, _, rel_desc = derive_reliability(rec)
    practical_badge, _ = derive_practical_badge(rec)
    channels = extract_buy_channels(rec)
    buy = rec.get("buy") or {}
    leg = rec.get("legacy") or {}
    v5 = rec.get("v5") or {}

    e_val = leg.get("E")
    s_val = leg.get("score")
    u_val = leg.get("U")
    v_val = leg.get("V")
    r_val = leg.get("R")
    d_pen = leg.get("D_penalty")
    cap_val = leg.get("cap")

    breakdown_parts = []
    if e_val is not None:
        breakdown_parts.append(f"研究证据强度 {e_val}/7 级")
    if u_val is not None:
        breakdown_parts.append(f"人体／临床关联 {u_val} 分")
    if v_val is not None:
        breakdown_parts.append(f"独立复现 {v_val} 分")
    if r_val:
        breakdown_parts.append(f"风险或刺激扣减 {r_val} 分")
    if d_pen:
        breakdown_parts.append(f"同系列关联扣减 {d_pen} 分")
    if cap_val is not None:
        breakdown_parts.append(f"规则封顶 {cap_val} 分")

    p_evaluated = bool(v5.get("p_evaluated"))
    p_status = v5.get("p_status")
    p_conf = v5.get("p_conf")
    if p_evaluated and p_status and p_status != "未完成实用评估":
        p_label = POSITIVE_PRACTICAL_BADGES[p_status][0] if p_status in POSITIVE_PRACTICAL_BADGES else p_status
        p_explain = f"{p_label}" + (f"（把握度：{p_conf}）" if p_conf else "")
    else:
        p_explain = "暂未开展日常实用性专项评估（这不代表产品不好，挑选时可结合上方的优缺点和成分备案信息判断）"

    d_case = bool(v5.get("d_case"))
    d_tier = v5.get("d_tier")
    if d_case and d_tier and d_tier != "尚无差异证据或待评":
        d_explain = f"{d_tier}（存在特定人群、剂型或作用机制研究线索）"
    else:
        d_explain = "暂无额外的差异化研究案例记录"

    listing_notice = derive_listing_notice(rec)
    regulator_note = derive_regulator_anchor_note(rec)
    listing_anchor_status = None
    listing_anchor_reason = None
    if listing_notice is not None:
        anchor = (rec.get("listing") or {}).get("result_anchor") or {}
        listing_anchor_status = anchor.get("status")
        listing_anchor_reason = anchor.get("reason")

    return {
        "id": rec["id"],
        "product": rec["product"],
        "board": board,
        "boardLabel": short_board_label(board),
        "boardFullLabel": rec.get("board_label") or short_board_label(board),
        "isRx": board == "rx",
        "cat": rec["cat"],
        "catLabel": rec["cat_label"],
        "band": rec["band"],
        "bandLabel": rec["band_label"],
        "price": clean_general_text(rec.get("price") or "") or "价格以商品页实时展示为准",
        "suit": clean_consumer_text(rec.get("suit") or "", field="suit")
        or "日常对应肤质或场景人群（具体以个人耐受为准）",
        "role": clean_consumer_text(rec.get("role") or "", field="role") or "日常基础护理",
        "drawback": clean_consumer_text(rec.get("drawback") or "", field="drawback")
        or "暂无额外限制说明，请留意个人肤感与耐受",
        "caution": clean_consumer_text(rec.get("caution") or "", field="caution")
        or "首次使用建议先局部试用，如有不适请停用",
        "reliability": rel_id,
        "reliabilityLabel": rel_label,
        "reliabilityDesc": rel_desc,
        "practicalBadge": practical_badge,
        "channels": channels,
        "buyNote": clean_buy_note(buy.get("buyNote")),
        "actives": clean_consumer_text(rec.get("actives") or "", field="actives")
        or "具体全成分以国行中文包装标签或官方公示为准",
        "endpoint": clean_consumer_text(rec.get("endpoint") or "", field="endpoint")
        or "暂无独立试验评估指标记录",
        "cites": clean_general_text(rec.get("cites") or "") or "暂无额外的公开文献或备案补充说明",
        "official": clean_consumer_text(rec.get("official") or "", field="official")
        or "请以商品包装及国家药监局公开备案／注册信息为准",
        "channelNote": clean_general_text(rec.get("channel") or "") or "以页面列出的参考渠道为准",
        "evidenceSummary": {
            "eLevel": e_val,
            "score": s_val,
            "verdictPlain": _verdict_plain_label(leg.get("verdict")),
            "breakdown": " · ".join(breakdown_parts) if breakdown_parts else "基础证据梳理",
            "grade": clean_grade_text(leg.get("grade") or "") or "暂无额外说明",
            "pExplain": p_explain,
            "dExplain": d_explain,
        },
        "listingNotice": listing_notice,
        "listingAnchorStatus": listing_anchor_status,
        "listingAnchorReason": listing_anchor_reason,
        "regulatorAnchorLabel": regulator_note,
    }
