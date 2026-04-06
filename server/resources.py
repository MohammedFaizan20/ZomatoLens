from db import get_connection

def get_schema() -> dict:
    """
    Returns the complete schema of the restaurants table.
    
    This is exposed as an MCP Resource — Claude reads this before
    deciding which tool to call. It tells Claude exactly what columns
    exist, what type they are, and what values are valid.
    
    Without this, Claude would guess column names and get them wrong.
    With this, Claude knows the exact structure of your database.
    """
    with get_connection() as conn:
        cursor = conn.cursor()

        # Get column names and data types from PostgreSQL system tables
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'restaurants'
            ORDER BY ordinal_position
        """)
        columns = cursor.fetchall()

        # Get total row count
        cursor.execute("SELECT COUNT(*) FROM restaurants")
        total_rows = cursor.fetchone()[0]

        # Get distinct locations for Claude to reference
        cursor.execute("""
            SELECT DISTINCT location 
            FROM restaurants 
            ORDER BY location
        """)
        locations = [row[0] for row in cursor.fetchall()]

        # Get distinct cuisines
        cursor.execute("""
            SELECT DISTINCT cuisines
            FROM restaurants
            WHERE cuisines IS NOT NULL
            ORDER BY cuisines
            LIMIT 50
        """)
        cuisines = [row[0] for row in cursor.fetchall()]

        # Get rating range
        cursor.execute("""
            SELECT MIN(rate), MAX(rate), ROUND(AVG(rate)::numeric, 2)
            FROM restaurants
            WHERE rate IS NOT NULL
        """)
        rate_stats = cursor.fetchone()

        # Get cost range
        cursor.execute("""
            SELECT MIN(approx_cost_for_two), MAX(approx_cost_for_two)
            FROM restaurants
            WHERE approx_cost_for_two IS NOT NULL
        """)
        cost_stats = cursor.fetchone()

    return {
        "table": "restaurants",
        "total_rows": total_rows,
        "columns": [
            {
                "name": col[0],
                "type": col[1],
                "nullable": col[2] == "YES"
            }
            for col in columns
        ],
        "locations": locations,
        "sample_cuisines": cuisines,
        "rating_range": {
            "min": float(rate_stats[0]) if rate_stats[0] else None,
            "max": float(rate_stats[1]) if rate_stats[1] else None,
            "avg": float(rate_stats[2]) if rate_stats[2] else None
        },
        "cost_range": {
            "min": int(cost_stats[0]) if cost_stats[0] else None,
            "max": int(cost_stats[1]) if cost_stats[1] else None
        },
        "notes": {
            "online_order": "1 = accepts online orders, 0 = does not",
            "book_table": "1 = table booking available, 0 = not available",
            "rate": "Rating out of 5.0, NULL means unrated",
            "approx_cost_for_two": "Approximate cost in INR for two people"
        }
    }


