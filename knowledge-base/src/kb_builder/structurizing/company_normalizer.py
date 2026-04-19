"""
Company name normalizer for structured interviews.

Canonical names are defined in COMPANY_ALIASES.
normalize_company() is case-insensitive and strips common Chinese company
suffixes (公司 / 集团 / 有限公司 etc.) before matching.
"""

from __future__ import annotations

import re

COMPANY_ALIASES: dict[str, list[str]] = {
    "字节跳动": ["字节", "bytedance", "tiktok", "抖音", "飞书", "剪映", "lark", "capcut"],
    "阿里巴巴": [
        "阿里", "alibaba", "淘宝", "天猫", "支付宝", "钉钉", "蚂蚁金服",
        "蚂蚁集团", "蚂蚁", "tmall", "taobao", "alipay", "dingtalk",
    ],
    "腾讯": ["tencent", "微信", "wechat", "qq", "企鹅"],
    "百度": ["baidu"],
    "美团": ["美团点评", "meituan"],
    "京东": ["jd", "jd.com", "jingdong"],
    "网易": ["netease", "163"],
    "小米": ["xiaomi", "mi", "miui", "redmi"],
    "华为": ["huawei", "hisilicon", "荣耀", "honor"],
    "Google": ["谷歌", "alphabet", "deepmind", "youtube"],
    "Meta": ["facebook", "fb", "脸书", "instagram", "whatsapp"],
    "Microsoft": ["微软", "msft", "ms", "azure", "linkedin"],
    "亚马逊": ["amazon", "aws", "amzn"],
    "苹果": ["apple", "aapl"],
    "滴滴": ["didi", "滴滴出行"],
    "快手": ["kuaishou"],
    "拼多多": ["pinduoduo", "pdd", "temu"],
    "bilibili": ["b站", "哔哩哔哩", "bili"],
    "蔚来": ["nio", "蔚来汽车"],
    "理想": ["理想汽车", "li auto", "lixiang"],
    "小鹏": ["xpeng", "小鹏汽车"],
}

# Build reverse lookup: alias → canonical
_ALIAS_TO_CANONICAL: dict[str, str] = {}
for canonical, aliases in COMPANY_ALIASES.items():
    _ALIAS_TO_CANONICAL[canonical.lower()] = canonical
    for alias in aliases:
        _ALIAS_TO_CANONICAL[alias.lower()] = canonical

_SUFFIX_RE = re.compile(
    r"(公司|集团|有限公司|股份有限公司|控股|科技|网络|互联网|信息技术|研究院|实验室)$"
)


def _strip_suffix(name: str) -> str:
    return _SUFFIX_RE.sub("", name).strip()


def normalize_company(raw: str) -> str:
    """
    Normalise a company name to its canonical form.

    1. Strip trailing Chinese suffixes (公司 / 集团 / etc.)
    2. Case-insensitive lookup in alias table
    3. If no match, return the suffix-stripped name
    """
    if not raw or raw.lower() in ("unknown", ""):
        return raw

    stripped = _strip_suffix(raw.strip())
    key = stripped.lower()

    # Direct match
    if key in _ALIAS_TO_CANONICAL:
        return _ALIAS_TO_CANONICAL[key]

    # Substring match (e.g. "字节跳动 AI 实验室" → "字节跳动")
    for alias, canonical in _ALIAS_TO_CANONICAL.items():
        if alias and alias in key:
            return canonical

    return stripped or raw
