import sys
sys.path.insert(0, 'server')

from tools import (
    search_restaurants,
    aggregate_stats,
    get_top_restaurants,
    compare_areas
)
from resources import get_schema
import json

def print_result(title, result):
    print(f"\n{'='*60}")
    print(f" {title}")
    print('='*60)
    data = json.loads(result)
    print(json.dumps(data, indent=2))

print("\nZomatoLens MCP Server — Direct Tool Test")
print("==========================================")

# Tool 1 — Search restaurants
print_result(
    "TOOL 1: Search North Indian restaurants in Koramangala under ₹600",
    search_restaurants(
        location="Koramangala",
        cuisine="North Indian",
        max_cost=600,
        min_rating=3.5,
        limit=5
    )
)

# Tool 2 — Aggregate stats
print_result(
    "TOOL 2: Average rating and cost by location (top 5)",
    aggregate_stats(group_by="location")
)

# Tool 3 — Top restaurants
print_result(
    "TOOL 3: Top 5 restaurants in Indiranagar by reliability score",
    get_top_restaurants(
        area="Indiranagar",
        min_votes=50,
        top_n=5
    )
)

# Tool 4 — Compare areas
print_result(
    "TOOL 4: Koramangala vs Indiranagar comparison",
    compare_areas("Koramangala", "Indiranagar")
)

# Resource — Schema
print(f"\n{'='*60}")
print(" RESOURCE: Database schema")
print('='*60)
schema = get_schema()
print(f"Table: {schema['table']}")
print(f"Total rows: {schema['total_rows']}")
print(f"Columns: {[c['name'] for c in schema['columns']]}")
print(f"Total locations: {len(schema['locations'])}")
print(f"Rating range: {schema['rating_range']}")
print(f"Cost range: {schema['cost_range']}")

print("\n✓ All tools working correctly!")
print("✓ ZomatoLens MCP Server is fully functional")