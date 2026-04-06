

from tools import aggregate_stats, get_top_restaurants
import json


def restaurant_insight_prompt(area: str = None) -> list[dict]:
    """
    Generates a structured prompt that tells Claude to produce a
    business intelligence report about Bengaluru restaurants.

    If area is provided, the report focuses on that neighbourhood.
    If no area is given, it covers all of Bengaluru.

    Returns a list of messages in the MCP prompt format.
    """

    
    stats_by_location = json.loads(aggregate_stats(group_by="location"))
    stats_by_cuisine  = json.loads(aggregate_stats(group_by="cuisines"))

    if area:
        top_restaurants = json.loads(get_top_restaurants(area=area, top_n=5))
        focus = f"Focus specifically on the {area} neighbourhood in Bengaluru."
        area_data = f"\nTop restaurants in {area}:\n{json.dumps(top_restaurants, indent=2)}"
    else:
        top_restaurants = json.loads(get_top_restaurants(top_n=5))
        focus = "Cover all of Bengaluru."
        area_data = f"\nTop restaurants in Bengaluru:\n{json.dumps(top_restaurants, indent=2)}"

    # prompt text with injected data  
    prompt_text = f"""
You are a food industry analyst producing a business intelligence 
report about Bengaluru's restaurant scene using real Zomato data.

{focus}

Use the following real data to produce your analysis:

Restaurant statistics by location:
{json.dumps(stats_by_location, indent=2)}

Restaurant statistics by cuisine:
{json.dumps(stats_by_cuisine, indent=2)}

{area_data}

Produce a structured report with these exact sections:

1. MARKET OVERVIEW
   - Total restaurants analysed
   - Average rating and cost across the dataset
   - Online ordering adoption rate

2. TOP 3 INSIGHTS
   - Three non-obvious findings a restaurant entrepreneur should know
   - Each insight must be backed by a specific number from the data

3. BEST AREAS TO OPEN A RESTAURANT
   - Top 3 locations based on rating, cost balance, and competition
   - One sentence of reasoning per location

4. CUISINE OPPORTUNITY
   - Which cuisine types are underrepresented but highly rated
   - Where the best value-for-money options are

5. RECOMMENDATION
   - One specific, actionable recommendation for someone opening
     a new restaurant in Bengaluru today

Keep the tone professional but approachable. Use actual numbers 
from the data. Do not make up statistics.
"""

    # MCP prompt format — a list of role/content message pairs
    return [
        {
            "role": "user",
            "content": prompt_text.strip()
        }
    ]


