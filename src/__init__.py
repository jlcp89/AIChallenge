"""Iteration harness for the Lean AI Challenge.

The submission is `recipe.md` (prose). This package exists ONLY to iterate.
Nothing in `src/` is graded or shipped.
"""

SCHEMA_COLUMNS = (
    "Vendor Name",
    "Date",
    "Category",
    "Subtotal",
    "Tax",
    "Tip",
    "Total",
)

CATEGORIES = (
    "Meals & Dining",
    "Transportation",
    "Lodging",
    "Office Supplies",
    "Fuel",
    "Other",
)

PRICING_PER_M_TOKENS = {
    "gpt-4.1-nano": {"input": 0.10, "output": 0.40},
    "gemini-2.5-flash": {"input": 0.30, "output": 2.50},
    "local": {"input": 0.05, "output": 0.20},
}
