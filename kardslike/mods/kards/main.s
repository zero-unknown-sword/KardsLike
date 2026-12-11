# main.s —— kards mod 的 KL 语法支持库
# STANDARD 段登记本文件提供的关键字，CARD 段登记卡牌字段的中文说明。
# KL 编辑器会读取这里的字段表来生成提示和傻瓜速查。

STANDARD
    CARD: "卡牌数据"
    PROCEDURES: "流程定义"

CARD
    name: "卡牌名称"
    id: "卡牌 ID（小写字母、数字、下划线）"
    type: "类型：infantry/tank/artillery/fighter/bomber/order/countermeasure"
    country: "国家：germany/britain/soviet/usa/japan 等"
    rarity: "稀有度：standard/limited/special/elite/none"
    cost: "花费 CT"
    operation_cost: "行动花费 OC"
    at: "攻击力 AT"
    df: "防御力 DF"
    keywords: "关键词列表，例如 [guard, blitz]"
    related: "相关卡牌，显式声明，可为空列表"
    art: "卡图文件名"
    text: "卡面描述"
    procedures: "流程名列表，例如 [a, b]"
