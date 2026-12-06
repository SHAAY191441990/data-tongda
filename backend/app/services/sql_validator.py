"""SQL 安全校验器 - 拦截危险 SQL 操作。"""

import re

import sqlparse
from sqlparse.sql import Statement
from sqlparse.tokens import DDL, DML, Keyword

# 危险关键字列表（任何情况下都不允许执行）
DANGEROUS_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "MERGE", "REPLACE",
    "DROP", "TRUNCATE", "ALTER", "CREATE", "RENAME",
    "GRANT", "REVOKE", "EXECUTE", "EXEC", "CALL",
    "LOAD", "IMPORT",
]

# 危险操作的模式匹配（更精确的检测）
DANGEROUS_PATTERNS = [
    r"\bINSERT\s+INTO\b",
    r"\bUPDATE\s+\w+\s+SET\b",
    r"\bDELETE\s+FROM\b",
    r"\bDROP\s+(TABLE|DATABASE|SCHEMA|INDEX|VIEW|FUNCTION|PROCEDURE)\b",
    r"\bTRUNCATE\s+(TABLE\s+)?\w+\b",
    r"\bALTER\s+(TABLE|DATABASE|SCHEMA)\b",
    r"\bCREATE\s+(TABLE|DATABASE|SCHEMA|INDEX|VIEW|FUNCTION|PROCEDURE)\b",
    r"\bGRANT\s+\w+\s+TO\b",
    r"\bREVOKE\s+\w+\s+FROM\b",
    r"\bMERGE\s+INTO\b",
    r"\bREPLACE\s+INTO\b",
    r"\bEXEC(UTE)?\s+\w+\b",
    r"\bCALL\s+\w+\b",
]


class SQLValidationError(Exception):
    """SQL 校验失败异常。"""

    def __init__(self, message: str, blocked_keyword: str = ""):
        self.message = message
        self.blocked_keyword = blocked_keyword
        super().__init__(message)


def validate_sql(sql: str) -> None:
    """对生成的 SQL 进行安全校验。

    校验规则:
    1. SQL 不能为空
    2. 必须是 SELECT 语句（只读）
    3. 不能包含危险关键字
    4. 语法结构检查

    Raises:
        SQLValidationError: 如果 SQL 不安全
    """
    sql = sql.strip()
    if not sql:
        raise SQLValidationError("SQL 语句为空")

    sql_upper = sql.upper()

    # 规则1: 检查危险关键字
    for keyword in DANGEROUS_KEYWORDS:
        # 使用词边界匹配防止误判（如 "region" 中的 "RE" 不匹配 "REPLACE" 但 "region" 不包含 REPLACE）
        pattern = r"\b" + keyword + r"\b"
        if re.search(pattern, sql_upper):
            raise SQLValidationError(
                f"SQL 包含危险操作: {keyword}，已被拦截",
                blocked_keyword=keyword,
            )

    # 规则2: 正则模式二次确认
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, sql_upper, re.IGNORECASE):
            raise SQLValidationError(
                f"SQL 匹配危险模式，已被拦截",
                blocked_keyword=pattern,
            )

    # 规则3: sqlparse 语法解析
    try:
        parsed = sqlparse.parse(sql)
        if not parsed:
            raise SQLValidationError("SQL 解析失败")

        statement = parsed[0]

        # 获取语句类型
        stmt_type = statement.get_type()
        if stmt_type != "SELECT" and stmt_type != "UNKNOWN":
            raise SQLValidationError(
                f"只允许 SELECT 查询，当前语句类型: {stmt_type}",
                blocked_keyword=stmt_type,
            )

        # 检查是否有多个语句（防止 SQL 注入绕过）
        statements = [s for s in parsed if s.tokens and str(s).strip()]
        if len(statements) > 1:
            # 如果只有 SELECT 语句，允许
            for stmt in statements:
                stype = stmt.get_type()
                if stype not in ("SELECT", "UNKNOWN"):
                    raise SQLValidationError(
                        f"多语句中包含非 SELECT 操作: {stype}",
                        blocked_keyword=stype,
                    )

    except SQLValidationError:
        raise
    except Exception as e:
        raise SQLValidationError(f"SQL 语法解析异常: {str(e)}")


def sanitize_sql(sql: str) -> str:
    """清理 SQL：去除注释，规范化空白。"""
    # 移除单行注释
    sql = re.sub(r"--.*$", "", sql, flags=re.MULTILINE)
    # 移除多行注释
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    # 规范化空白
    sql = " ".join(sql.split())
    return sql.strip()


def is_safe_select(sql: str) -> bool:
    """快速检查 SQL 是否为安全的 SELECT 语句。返回 True 表示安全。"""
    try:
        validate_sql(sql)
        return True
    except SQLValidationError:
        return False
