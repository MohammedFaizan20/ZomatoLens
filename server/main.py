import sys
import os
import json


sys.path.insert(0, os.path.dirname(__file__))

from mcp.server.fastmcp import FastMCP
from tools import (
    search_restaurants,
    aggregate_stats,
    get_top_restaurants,
    compare_areas
)
from resources import get_schema
from prompts import restaurant_insight_prompt


mcp = FastMCP("ZomatoLens")




@mcp.tool()
def search_restaurants_tool(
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

    Use this when the user wants to find or discover restaurants
    matching specific criteria like location, cuisine, budget, or rating.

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
    return search_restaurants(
        location=location,
        cuisine=cuisine,
        max_cost=max_cost,
        min_rating=min_rating,
        online_order=online_order,
        book_table=book_table,
        limit=limit
    )


@mcp.tool()
def aggregate_stats_tool(
    group_by: str,
    location: str = None,
    cuisine: str = None
) -> str:
    """
    Get aggregated statistics about restaurants grouped by a category.

    Use this when the user asks analytical questions like:
    - Which area has the best rated restaurants?
    - What is the average cost by location?
    - Which cuisine type is most common?
    - How many restaurants are in each area?

    Args:
        group_by: Column to group results by. Must be one of:
                  'location', 'cuisines', 'rest_type', 'meal_type', 'area'
        location: Optional filter to a specific neighbourhood
        cuisine:  Optional filter to a specific cuisine type
    """
    return aggregate_stats(
        group_by=group_by,
        location=location,
        cuisine=cuisine
    )


@mcp.tool()
def get_top_restaurants_tool(
    area: str = None,
    cuisine: str = None,
    min_votes: int = 50,
    top_n: int = 10
) -> str:
    """
    Get the top rated restaurants using a reliability score that
    combines both rating AND number of votes.

    Use this when the user asks for the best restaurants:
    - Best restaurants in Koramangala
    - Top rated Chinese restaurants in Bengaluru
    - Best places to eat in Indiranagar

    A restaurant with 4.5 rating and 2000 votes ranks higher than
    one with 4.9 rating and 10 votes — more votes means more reliable.

    Args:
        area:      Optional neighbourhood filter e.g. 'Koramangala'
        cuisine:   Optional cuisine filter e.g. 'Italian'
        min_votes: Minimum number of votes required, default 50
        top_n:     Number of results to return, default 10
    """
    return get_top_restaurants(
        area=area,
        cuisine=cuisine,
        min_votes=min_votes,
        top_n=top_n
    )


@mcp.tool()
def compare_areas_tool(area_1: str, area_2: str) -> str:
    """
    Compare two Bengaluru neighbourhoods across multiple dimensions:
    average rating, average cost, cuisine variety, restaurant count,
    and online ordering availability.

    Use this when the user asks comparison questions like:
    - Koramangala vs Indiranagar — which is better for dinner?
    - Compare BTM and HSR for food options
    - Is Whitefield or Marathahalli better for eating out?

    Args:
        area_1: First neighbourhood to compare e.g. 'Koramangala'
        area_2: Second neighbourhood to compare e.g. 'Indiranagar'
    """
    return compare_areas(area_1=area_1, area_2=area_2)




@mcp.resource("zomato://schema")
def schema_resource() -> str:
    """
    Returns the complete database schema for the restaurants table.
    Includes column names, data types, all valid locations, sample
    cuisines, and rating/cost ranges. Claude reads this to understand
    the structure of the data before writing queries.
    """
    schema = get_schema()
    return json.dumps(schema, indent=2)




@mcp.prompt()
def restaurant_insight(area: str = None) -> list[dict]:
    """
    Generate a business intelligence report about Bengaluru restaurants.
    Analyses ratings, costs, cuisine trends, and area comparisons.
    Optionally focus on a specific neighbourhood by providing area name.

    Args:
        area: Optional neighbourhood to focus the report on
    """
    return restaurant_insight_prompt(area=area)



if __name__ == "__main__":
    print("ZomatoLens MCP Server starting...", file=sys.stderr)
    mcp.run(transport="stdio")