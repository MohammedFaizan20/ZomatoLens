import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv
import os

# ─── 1. LOAD ENVIRONMENT VARIABLES ───────────────────────────────────────────
load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# ─── 2. LOAD RAW CSV ─────────────────────────────────────────────────────────
print("Loading raw CSV...")
df = pd.read_csv("data/zomato.csv", encoding="latin-1")
print(f"Raw shape: {df.shape}")

# ─── 3. DROP COLUMNS WE DON'T NEED ───────────────────────────────────────────
# These columns add no value to natural language queries
cols_to_drop = ["url", "address", "phone", "dish_liked", "reviews_list", "menu_item"]
df = df.drop(columns=cols_to_drop)
print(f"After dropping unused columns: {df.shape}")

# ─── 4. RENAME COLUMNS ───────────────────────────────────────────────────────
# Clean column names — no spaces, no brackets, all lowercase
df = df.rename(columns={
    "approx_cost(for two people)": "approx_cost_for_two",
    "listed_in(type)":             "meal_type",
    "listed_in(city)":             "area"
})

# ─── 5. CLEAN THE RATE COLUMN ────────────────────────────────────────────────
# Raw values look like "4.1/5" or "NEW" or "-"
# We extract just the number before the slash
def clean_rate(val):
    if pd.isnull(val):
        return None
    val = str(val).strip()
    if val in ["NEW", "-", "nan"]:
        return None
    try:
        return float(val.split("/")[0])
    except:
        return None

df["rate"] = df["rate"].apply(clean_rate)
print(f"Rate sample after cleaning: {df['rate'].dropna().head(5).tolist()}")

# ─── 6. CLEAN THE COST COLUMN ────────────────────────────────────────────────
# Raw values look like "800" or "1,200" — remove commas, convert to integer
def clean_cost(val):
    if pd.isnull(val):
        return None
    val = str(val).strip().replace(",", "")
    try:
        return int(val)
    except:
        return None

df["approx_cost_for_two"] = df["approx_cost_for_two"].apply(clean_cost)
print(f"Cost sample after cleaning: {df['approx_cost_for_two'].dropna().head(5).tolist()}")

# ─── 7. CLEAN ONLINE ORDER AND BOOK TABLE ────────────────────────────────────
# Convert "Yes"/"No" strings to 1/0 integers for easier SQL queries
df["online_order"] = df["online_order"].map({"Yes": 1, "No": 0})
df["book_table"]   = df["book_table"].map({"Yes": 1, "No": 0})

# ─── 8. CLEAN REST TYPE ──────────────────────────────────────────────────────
# 227 missing values — fill with "Unknown" instead of dropping rows
df["rest_type"] = df["rest_type"].fillna("Unknown")

# ─── 9. DROP ROWS WITH MISSING CRITICAL VALUES ───────────────────────────────
# We can't do meaningful queries without these columns
before = len(df)
df = df.dropna(subset=["location", "cuisines", "name"])
after = len(df)
print(f"Dropped {before - after} rows with missing location/cuisines/name")

# ─── 10. CLEAN TEXT COLUMNS ──────────────────────────────────────────────────
# Strip extra whitespace from string columns
str_cols = ["name", "location", "cuisines", "rest_type", "meal_type", "area"]
for col in str_cols:
    df[col] = df[col].str.strip()

# ─── 11. REMOVE DUPLICATES ───────────────────────────────────────────────────
before = len(df)
df = df.drop_duplicates(subset=["name", "location"])
after = len(df)
print(f"Dropped {before - after} duplicate restaurants")

# ─── 12. FINAL SHAPE AND SUMMARY ─────────────────────────────────────────────
print(f"\nFinal shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")
print(f"\nMissing values after cleaning:\n{df.isnull().sum()}")
print(f"\nSample data:\n{df.head(3)}")

# ─── 13. LOAD INTO POSTGRESQL ────────────────────────────────────────────────
print("\nConnecting to PostgreSQL...")
connection_string = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(connection_string)

print("Loading data into PostgreSQL table 'restaurants'...")
df.to_sql(
    name="restaurants",       # table name in your database
    con=engine,               # connection to your postgres db
    if_exists="replace",      # drop and recreate table if it exists
    index=False,              # don't write pandas row numbers as a column
    chunksize=1000            # write 1000 rows at a time, not all at once
)

print(f"Done. {len(df)} restaurants loaded into zomato_lens.restaurants")
engine.dispose()