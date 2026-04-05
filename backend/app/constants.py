PRODUCT_TYPES = ("smartwatch", "laptop", "smartphone", "earphone", "tablet")

PRODUCT_LABELS = {
    "smartwatch": "智能手表",
    "laptop": "笔记本电脑",
    "smartphone": "智能手机",
    "earphone": "蓝牙耳机",
    "tablet": "平板",
}

ISSUE_TYPES = ("warranty", "repair", "fault_qa", "tutorial", "other", "hardware")

ISSUE_LABELS = {
    "warranty": "保修",
    "repair": "维修",
    "fault_qa": "故障提问",
    "tutorial": "使用教学",
    "other": "其它",
    "hardware": "硬件故障",
}


def validate_product_issue(product: str, issue: str) -> None:
    if product not in PRODUCT_TYPES:
        raise ValueError("无效的产品类型")
    if issue not in ISSUE_TYPES:
        raise ValueError("无效的售后类型")
