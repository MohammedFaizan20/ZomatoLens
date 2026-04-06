import re


ALLOWED_STATEMENTS = ["SELECT"]


DANGEROUS_KEYWORDS = [
    "DROP", "DELETE", "UPDATE", "INSERT",
    "ALTER", "TRUNCATE", "CREATE", "REPLACE",
    "EXEC", "EXECUTE", "--", ";"
]

class UnsafeSQLError(Exception):
    """Raised when a SQL statement fails the safety check."""
    pass

def validate_sql(sql: str) -> str:
    """
    Validates a SQL string before execution.
    
    Rules:
    1. Must start with SELECT (case insensitive)
    2. Must not contain any dangerous keywords
    3. Returns the cleaned SQL if safe
    4. Raises UnsafeSQLError if unsafe
    
    Usage:
        safe_sql = validate_sql(user_sql)
        cursor.execute(safe_sql)
    """
    if not sql or not sql.strip():
        raise UnsafeSQLError("Empty SQL statement provided.")

   
    cleaned_sql = sql.strip()

    
    first_word = cleaned_sql.split()[0].upper()
    if first_word not in ALLOWED_STATEMENTS:
        raise UnsafeSQLError(
            f"Only SELECT statements are allowed. "
            f"Got: '{first_word}'. "
            f"This system is read-only."
        )

    
    sql_upper = cleaned_sql.upper()
    for keyword in DANGEROUS_KEYWORDS:
        
        pattern = r'\b' + re.escape(keyword) + r'\b'
        if re.search(pattern, sql_upper):
            raise UnsafeSQLError(
                f"Dangerous keyword '{keyword}' detected. "
                f"This system is read-only."
            )

    return cleaned_sql


