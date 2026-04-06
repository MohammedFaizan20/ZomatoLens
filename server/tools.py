import json
from db import get_connection
from sql_guard import validate_sql, UnsafeSQLError


def rows_to_dict(cursor) -> list[dict]:
    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


#TOOL 1: SEARCH RESTAURANTS 
def search_restaurants(
    location: str = None,
    cuisine: str = None,
    max_cost: int = None,
    min_rating: float = None,
    online_order: bool = None,
    book_table: bool = None,
    limit: int = 10
) -> str:
    """
    Search for restaurants in Bengaluru based on filters.
    
    Use this tool when the user wants to FIND or DISCOVER restaurants
    matching specific criteria like location, cuisine type, budget,
    or rating. Returns restaurant names, ratings, cost, and features.
    
    Args:
        location:     Neighbourhood in Bengaluru e.g. 'Koramangala', 
                      'Indiranagar', 'BTM', 'Whitefield', 'HSR'
        cuisine:      Type of food e.g. 'North Indian', 'Chinese', 
                      'South Indian', 'Italian', 'Fast Food'
        max_cost:     Maximum approximate cost in INR for two people
        min_rating:   Minimum rating out of 5.0
        online_order: True if restaurant must accept online orders
        book_table:   True if restaurant must allow table booking
        limit:        Number of results to return, default 10, max 20
    """
    conditions = []
    params = []

    if location:
        conditions.append("LOWER(location) LIKE LOWER(%s)")
        params.append(f"%{location}%")

    if cuisine:
        conditions.append("LOWER(cuisines) LIKE LOWER(%s)")
        params.append(f"%{cuisine}%")

    if max_cost is not None:
        conditions.append("approx_cost_for_two <= %s")
        params.append(max_cost)

    if min_rating is not None:
        conditions.append("rate >= %s")
        params.append(min_rating)

    if online_order is not None:
        conditions.append("online_order = %s")
        params.append(1 if online_order else 0)

    if book_table is not None:
        conditions.append("book_table = %s")
        params.append(1 if book_table else 0)

   
    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

    
    limit = max(1, min(limit, 20))

    sql = f"""
        SELECT 
            name,
            location,
            cuisines,
            rate,
            votes,
            approx_cost_for_two,
            online_order,
            book_table,
            rest_type
        FROM restaurants
        {where_clause}
        ORDER BY rate DESC NULLS LAST, votes DESC
        LIMIT %s
    """
    params.append(limit)

    try:
        
        validate_sql(sql.strip().split()[0] + " x")

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            results = rows_to_dict(cursor)

        if not results:
            return json.dumps({
                "found": 0,
                "message": "No restaurants found matching your criteria.",
                "suggestion": "Try relaxing filters — lower min_rating or higher max_cost."
            })

        return json.dumps({
            "found": len(results),
            "restaurants": results
        }, default=str)

    except UnsafeSQLError as e:
        return json.dumps({"error": f"Safety check failed: {e}"})
    except Exception as e:
        return json.dumps({"error": str(e)})


#TOOL 2: AGGREGATE STATS 
def aggregate_stats(
    group_by: str,
    location: str = None,
    cuisine: str = None
) -> str:
    """
    Get aggregated statistics about restaurants grouped by a category.

    Use this tool when the user asks questions like:
    - 'Which area has the best rated restaurants?'
    - 'What is the average cost by location?'
    - 'Which cuisine type is most popular?'
    - 'How many restaurants are in each area?'

    Args:
        group_by: Column to group by. Must be one of:
                  'location', 'cuisines', 'rest_type', 'meal_type', 'area'
        location: Optional — filter to a specific area before grouping
        cuisine:  Optional — filter to a specific cuisine before grouping
    """
    allowed_group_by = ["location", "cuisines", "rest_type", "meal_type", "area"]

    if group_by not in allowed_group_by:
        return json.dumps({
            "error": f"group_by must be one of: {allowed_group_by}"
        })

    conditions = []
    params = []

    if location:
        conditions.append("LOWER(location) LIKE LOWER(%s)")
        params.append(f"%{location}%")

    if cuisine:
        conditions.append("LOWER(cuisines) LIKE LOWER(%s)")
        params.append(f"%{cuisine}%")

    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

    sql = f"""
        SELECT
            {group_by},
            COUNT(*) as total_restaurants,
            ROUND(AVG(rate)::numeric, 2) as avg_rating,
            ROUND(AVG(approx_cost_for_two)::numeric, 0) as avg_cost_for_two,
            SUM(online_order) as online_order_count,
            MAX(votes) as max_votes
        FROM restaurants
        {where_clause}
        GROUP BY {group_by}
        HAVING COUNT(*) >= 3
        ORDER BY avg_rating DESC NULLS LAST
        LIMIT 15
    """

    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            results = rows_to_dict(cursor)

        if not results:
            return json.dumps({
                "found": 0,
                "message": "No data found for given filters."
            })

        return json.dumps({
            "grouped_by": group_by,
            "results": results
        }, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})


# ─── TOOL 3: TOP RESTAURANTS ──────────────────────────────────────────────────
def get_top_restaurants(
    area: str = None,
    cuisine: str = None,
    min_votes: int = 50,
    top_n: int = 10
) -> str:
    """
    Get the top rated restaurants using a reliability score that
    combines both rating AND number of votes.

    Use this when the user asks:
    - 'What are the best restaurants in Koramangala?'
    - 'Top rated Chinese restaurants in Bengaluru?'
    - 'Best places to eat in Indiranagar?'

    A restaurant with 4.5 rating and 2000 votes ranks higher than
    one with 4.9 rating and 10 votes — because more votes = more reliable.

    Args:
        area:       Optional neighbourhood filter e.g. 'Koramangala'
        cuisine:    Optional cuisine filter e.g. 'Italian'
        min_votes:  Minimum votes required, default 50 (filters out
                    unreliable ratings from very few reviews)
        top_n:      Number of top restaurants to return, default 10
    """
    conditions = ["rate IS NOT NULL", "votes >= %s"]
    params = [min_votes]

    if area:
        conditions.append("LOWER(location) LIKE LOWER(%s)")
        params.append(f"%{area}%")

    if cuisine:
        conditions.append("LOWER(cuisines) LIKE LOWER(%s)")
        params.append(f"%{cuisine}%")

    where_clause = "WHERE " + " AND ".join(conditions)

  
    sql = f"""
        SELECT
            name,
            location,
            cuisines,
            rate,
            votes,
            approx_cost_for_two,
            online_order,
            book_table,
            ROUND(
                (rate * 0.7 + (LOG(votes + 1) / LOG(10)) * 0.3)::numeric
            , 3) as reliability_score
        FROM restaurants
        {where_clause}
        ORDER BY reliability_score DESC
        LIMIT %s
    """
    params.append(top_n)

    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            results = rows_to_dict(cursor)

        if not results:
            return json.dumps({
                "found": 0,
                "message": "No restaurants found. Try lowering min_votes."
            })

        return json.dumps({
            "found": len(results),
            "ranked_by": "reliability_score (rating + votes combined)",
            "restaurants": results
        }, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})


# COMPARE AREAS 
def compare_areas(area_1: str, area_2: str) -> str:
    """
    Compare two Bengaluru neighbourhoods across multiple dimensions:
    average rating, average cost, cuisine variety, restaurant count,
    and online ordering availability.

    Use this when the user asks things like:
    - 'Koramangala vs Indiranagar — which is better for dinner?'
    - 'Compare BTM and HSR for food options'
    - 'Is Whitefield or Marathahalli better for eating out?'

    Args:
        area_1: First neighbourhood to compare e.g. 'Koramangala'
        area_2: Second neighbourhood to compare e.g. 'Indiranagar'
    """
    def get_area_stats(cursor, area: str) -> dict:
        cursor.execute("""
            SELECT
                COUNT(*) as total_restaurants,
                ROUND(AVG(rate)::numeric, 2) as avg_rating,
                ROUND(AVG(approx_cost_for_two)::numeric, 0) as avg_cost,
                SUM(online_order) as online_ordering_count,
                SUM(book_table) as table_booking_count,
                COUNT(DISTINCT cuisines) as cuisine_variety,
                MAX(rate) as highest_rating,
                MIN(approx_cost_for_two) as cheapest_option
            FROM restaurants
            WHERE LOWER(location) LIKE LOWER(%s)
        """, (f"%{area}%",))
        row = cursor.fetchone()
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))

    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            stats_1 = get_area_stats(cursor, area_1)
            stats_2 = get_area_stats(cursor, area_2)

        if stats_1["total_restaurants"] == 0:
            return json.dumps({"error": f"No restaurants found for '{area_1}'"})
        if stats_2["total_restaurants"] == 0:
            return json.dumps({"error": f"No restaurants found for '{area_2}'"})

        # Determine winner per category
        def winner(val1, val2, higher_is_better=True):
            if val1 is None or val2 is None:
                return "tie"
            if higher_is_better:
                return area_1 if val1 > val2 else area_2 if val2 > val1 else "tie"
            else:
                return area_1 if val1 < val2 else area_2 if val2 < val1 else "tie"

        comparison = {
            "area_1": area_1,
            "area_2": area_2,
            "stats": {
                area_1: stats_1,
                area_2: stats_2
            },
            "winners": {
                "more_restaurants":   winner(stats_1["total_restaurants"], stats_2["total_restaurants"]),
                "higher_avg_rating":  winner(stats_1["avg_rating"], stats_2["avg_rating"]),
                "more_affordable":    winner(stats_1["avg_cost"], stats_2["avg_cost"], higher_is_better=False),
                "more_online_options": winner(stats_1["online_ordering_count"], stats_2["online_ordering_count"]),
                "more_cuisine_variety": winner(stats_1["cuisine_variety"], stats_2["cuisine_variety"])
            }
        }

        return json.dumps(comparison, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})


