"""Regex pattern libraries for keyword extraction and entity recognition."""

import re
from typing import Optional

# Department names for extraction
DEPARTMENT_NAMES = [
    "放射科", "超声科", "检验科", "ICU", "重症医学科", "手术室",
    "消化内科", "心内科", "呼吸内科", "神经内科", "骨科", "泌尿外科",
    "急诊科", "麻醉科", "病理科", "药剂科", "放射科", "心电图室",
    "血透室", "供应室", "内镜中心",
]

# Department query patterns (Group 1 = department name)
DEPARTMENT_PATTERNS = [
    "(?:{})".format("|".join(DEPARTMENT_NAMES)),
    r"(?:科室|部门)(?:是|属于|位于)?([^\s，,。！？]{2,10})(?:的设备|有哪些|在哪里)",
    r"([^\s，,。！？]{2,6})(?:科室|部门)有哪些设备",
    r"查询([^\s，,。！？]{2,6})(?:科室|部门)的设备",
]

# Equipment model patterns - MUST come before general consumable patterns
# Group 1 = model/型号 identifier
MODEL_PATTERNS = [
    # "CT机型号" / "CT型号" - model first, then 型号 keyword
    r"([A-Z0-9\-]{1,15})(?:设备型号|机型号|型号)",
    # "型号是CT" or "型号CT" - 型号 keyword first
    r"(?:设备型号|机型号|型号)(?:是|为|:|：)?([A-Z0-9\-]{1,15})",
    # "CT机" followed by usage - less greedy for Chinese chars
    r"([A-Z0-9\-]{1,15})(?:机)(?:使用|需要|的)?(?:哪些)?(?:耗材|消耗品|配件)",
]

# Maintenance query patterns
MAINTENANCE_PATTERNS = [
    r"(\d+)天内?(?:维保|保养|维护)到期",
    r"(?:维保|保养|维护)(?:还有)?(\d+)天",
    r"哪些设备(\d+)天?(?:内)?(?:维保|保养|维护)到期",
    r"(?:最近|即将|接下来)(\d+)天?的?(?:维保|保养|维护)",
    r"(?:需要|待)(?:维保|保养|维护)",
    r"(?:设备|的)(?:维保|保养|维护)状态",
    r"维保预警|保养预警|维护预警|维保到期|保养到期|维护到期",
    r"过期|已过期|需要维修|待维修",
]

# Consumable query patterns - Group 1 = consumable name or model
CONSUMABLE_PATTERNS = [
    # "使用CT耗材" / "需要CT配件"
    r"(?:使用|需要)(?:的)?([^\s，,。！？]{1,15})(?:的)?(?:耗材|消耗品|配件)",
    # "CT用什么耗材" - model first
    r"([A-Z0-9\-]{1,10})(?:型号)?(?:使用|需要|用什么)(?:哪些)?(?:耗材|消耗品|配件)",
    # Chinese name consumable queries
    r"([^\s，,。！？]{2,10})(?:使用|需要)(?:哪些)?(?:耗材|消耗品|配件)",
    r"耗材追溯|耗材查询",
]

# Supplier query patterns - Group 1 = consumable/product name
SUPPLIER_PATTERNS = [
    # "哪家供应商提供注射器" - most specific, check first
    r"哪家供应商提供([^\s，,。！？]{2,15})",
    # "注射器供应商" - consumable first
    r"([^\s，,。！？]{2,15})供应商",
    # "供应商是注射器"
    r"(?:供应商|供货商)(?:是|为|:|：)?([^\s，,。！？]{2,15})",
    # "注射器由谁供应"
    r"([^\s，,。！？]{2,10})(?:由|由?)谁供应",
    r"供应商查询",
]

# Multi-hop query patterns
MULTI_HOP_PATTERNS = [
    r"(?:所有|全部|完整)(?:的)?(?:设备|信息|数据|关系)",
    r"(?:这台|这个|该)(?:设备|型号)(?:的)?(?:完整|所有|全部)?(?:信息|详情|细节)",
    r"(?:这台|这个)(?:设备)?(?:到)?(?:供应商|科室|耗材)?(?:的)?(?:完整)?(?:路径|链路|关系)?",
    r"追溯|完整链路|上下游",
    r"(?:设备|型号)(?:与|和)(?:供应商|科室|耗材)(?:的)?(?:关系|关联)",
]

# Date range extraction patterns - Group 1 = numeric days
DATE_RANGE_PATTERNS = [
    r"(\d+)天内?",
    r"(\d+)天以后",
    r"(\d+)天之?内",
    r"近(\d+)天",
    r"未来(\d+)天",
    r"接下来(\d+)天",
]


def extract_date_range(query: str) -> Optional[int]:
    """Extract day range from query strings like '90天内', '最近30天'."""
    for p in DATE_RANGE_PATTERNS:
        m = re.search(p, query, re.IGNORECASE)
        if m and m.lastindex and m.lastindex >= 1:
            try:
                days = int(m.group(1))
                if 0 < days <= 3650:
                    return days
            except ValueError:
                pass
    return None


def extract_department(query: str) -> Optional[str]:
    """Extract department name from query."""
    for p in DEPARTMENT_PATTERNS:
        m = re.search(p, query, re.IGNORECASE)
        if m and m.lastindex and m.lastindex >= 1:
            return m.group(1).strip()
    return None


def extract_model(query: str) -> Optional[str]:
    """Extract equipment model from query."""
    for p in MODEL_PATTERNS:
        m = re.search(p, query, re.IGNORECASE)
        if m and m.lastindex and m.lastindex >= 1:
            return m.group(1).strip()
    return None


def extract_consumable(query: str) -> Optional[str]:
    """Extract consumable name from query."""
    for p in CONSUMABLE_PATTERNS:
        m = re.search(p, query, re.IGNORECASE)
        if m and m.lastindex and m.lastindex >= 1:
            return m.group(1).strip()
    return None
