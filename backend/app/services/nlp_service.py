"""DeepSeek API 调用服务 - NL→SQL 的核心 AI 引擎。"""

import json
import re

from openai import AsyncOpenAI

from app.config import settings

_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    """获取 DeepSeek API 客户端（懒加载）。"""
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )
    return _client


async def generate_sql_direct(question: str, schema_context: str) -> str:
    """单次调用: 接收用户问题 + 数据库 Schema → 直接返回 SELECT SQL。

    这是最简化的 NL→SQL 路径，减少中间环节的失败率。
    """
    client = get_client()

    if schema_context and len(schema_context) > 20:
        schema_block = f"""## 数据库表结构（请严格使用以下表名和字段名）
{schema_context}"""
    else:
        schema_block = "数据库结构暂未加载，请根据问题常识推断表名和字段名。"

    system_prompt = f"""你是一个资深财务 SQL 专家。根据数据库表结构和用户问题，生成一条可执行的 SELECT 查询。

{schema_block}

## 严格规则
1. 只输出一条 SELECT 语句，不要任何解释、注释、markdown 标记
2. 表名和字段名必须与上述结构一致
3. 字符串比较用单引号，如 WHERE region = '华东'
4. 对"最高/最大/前N"类问题使用 ORDER BY + LIMIT
5. 对"销售额/金额"类问题使用 SUM(amount)
6. 对"去年/2025年"类时间过滤使用 WHERE order_date >= '2025-01-01' AND order_date < '2026-01-01'
7. 直接输出 SQL，一行或多行都可以
8. 所有结果列必须使用中文别名：如 SELECT region AS '省份', SUM(amount) AS '销售总额', COUNT(*) AS '订单数量'
9. 金额列别名必须包含"金额"、"销售额"、"收入"等标识：如 AS '销售总额'、AS '订单金额'"""

    try:
        response = await client.chat.completions.create(
            model=settings.deepseek_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"请为以下问题生成SQL查询:\n{question}"},
            ],
            temperature=0,
            max_tokens=600,
        )

        sql = (response.choices[0].message.content or "").strip()

        # 清理 markdown
        import re
        sql = re.sub(r'^```(?:sql)?\s*\n?', '', sql)
        sql = re.sub(r'\n?```\s*$', '', sql)
        sql = sql.strip()

        # 确保以 SELECT 开头
        if not sql.upper().lstrip().startswith("SELECT"):
            # 尝试提取 SELECT
            m = re.search(r'(SELECT\s+.+)', sql, re.IGNORECASE | re.DOTALL)
            if m:
                sql = m.group(1).strip()

        if sql.upper().lstrip().startswith("SELECT"):
            return sql
        else:
            return "SELECT 'AI未能理解该问题，请换一种方式描述' AS message"
    except Exception:
        return "SELECT 'AI引擎暂时不可用，请稍后重试' AS message"


async def extract_terms(question: str, schema_context: str = "") -> dict:
    """阶段1: 从自然语言中抽取关键实体、指标、维度和时间范围。

    返回格式:
        {
            "entities": ["华东区", ...],
            "metrics": ["销售额", ...],
            "dimensions": ["城市", ...],
            "time_range": null,
            "filters": ["top3", ...]
        }
    """
    client = get_client()

    system_prompt = """你是一个数据分析专家。从用户的业务问题中提取关键信息。

你必须严格按照下面的 JSON 格式返回，不要包含任何其他文字:
{"entities": [], "metrics": [], "dimensions": [], "time_range": null, "filters": []}

字段说明（所有数组如果没提取到就填空数组，time_range没有就填null）:
- entities: 业务实体名称，如区域名(华东)、产品名(手机)、客户名等
- metrics: 数值指标，如销售额、数量、利润、金额等
- dimensions: 分组维度，如城市、省份、月份、品类等
- time_range: 时间范围，如"去年"、"2025年"，没有就填null
- filters: 限制条件，如"前3名"、"最高的"、"大于100万"

示例: 问题"去年华东区销售额前3的省份" → {"entities":["华东"],"metrics":["销售额"],"dimensions":["省份"],"time_range":"去年","filters":["前3名"]}"""

    try:
        response = await client.chat.completions.create(
            model=settings.deepseek_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            temperature=0.1,
            max_tokens=300,
        )

        content = response.choices[0].message.content or "{}"
        content = content.strip()

        # 清理 markdown 代码块和多余内容
        content = re.sub(r'^```(?:json)?\s*', '', content)
        content = re.sub(r'\s*```$', '', content)

        # 尝试提取 JSON 对象
        json_match = re.search(r'\{[^{}]*\}', content)
        if json_match:
            content = json_match.group()

        result = json.loads(content)

        # 规范化: 确保所有字段都存在
        normalized = {
            "entities": result.get("entities", []) or [],
            "metrics": result.get("metrics", []) or [],
            "dimensions": result.get("dimensions", []) or [],
            "time_range": result.get("time_range") or None,
            "filters": result.get("filters", []) or [],
        }
        return normalized
    except Exception:
        # 降级: 返回问题本身作为描述
        return {
            "entities": [],
            "metrics": [],
            "dimensions": [],
            "time_range": None,
            "filters": [],
            "_raw_question": question,
        }


async def generate_sql(question: str, terms: dict, recalled_fields: list[dict], schema_context: str) -> str:
    """阶段3: 基于 schema 和用户问题直接生成 SQL 语句。

    核心策略: 把完整的数据库 schema 作为系统提示的核心上下文，
    让模型直接根据问题和 schema 生成精确的 SQL。
    """
    client = get_client()

    # 构建简洁的 schema 描述
    if schema_context and "不可用" not in schema_context and len(schema_context) > 20:
        schema_section = f"""## 数据库表结构
{schema_context}

以上是数据库的完整表结构。请严格使用这些表名和字段名生成 SQL。"""
    else:
        schema_section = "数据库 schema 暂不可用，请根据常识推断。使用 SQLite 语法。"

    # 构建提取信息的提示
    terms_section = ""
    if terms.get("entities") or terms.get("metrics") or terms.get("dimensions"):
        parts = []
        if terms.get("entities"):
            parts.append(f"实体: {', '.join(terms['entities'])}")
        if terms.get("metrics"):
            parts.append(f"指标: {', '.join(terms['metrics'])}")
        if terms.get("dimensions"):
            parts.append(f"维度: {', '.join(terms['dimensions'])}")
        if terms.get("time_range"):
            parts.append(f"时间: {terms['time_range']}")
        if terms.get("filters"):
            parts.append(f"条件: {', '.join(terms['filters'])}")
        terms_section = "\n".join(parts)

    system_prompt = f"""你是一个资深 SQL 专家。根据数据库表结构生成 SELECT 查询。

{schema_section}

## 规则
1. 只输出 SELECT 语句，不要任何解释、注释或 markdown 标记
2. 使用标准 SQL 语法 (SQLite 兼容)
3. 合理使用 WHERE, GROUP BY, ORDER BY, LIMIT
4. 字符串值用单引号包裹
5. 直接输出可执行的 SQL，一行或多行都可以"""

    user_prompt = f"用户问题: {question}"
    if terms_section:
        user_prompt += f"\n\n从问题中识别到的关键信息:\n{terms_section}"

    try:
        response = await client.chat.completions.create(
            model=settings.deepseek_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0,
            max_tokens=800,
        )

        sql = response.choices[0].message.content or ""
        sql = sql.strip()

        # 清理 markdown 代码块
        sql = re.sub(r'^```(?:sql)?\s*\n?', '', sql)
        sql = re.sub(r'\n?```\s*$', '', sql)
        sql = sql.strip()

        # 确保是 SELECT 语句
        if not sql.upper().lstrip().startswith("SELECT"):
            select_pos = sql.upper().find("SELECT")
            if select_pos >= 0:
                sql = sql[select_pos:]

        # 如果仍然不是 SELECT，说明模型返回了非 SQL 内容
        if not sql.upper().lstrip().startswith("SELECT"):
            sql = "SELECT '无法生成有效SQL，请重新描述您的问题' AS message"

        return sql
    except Exception:
        return "SELECT 'AI 引擎暂时不可用，请稍后重试' AS message"
