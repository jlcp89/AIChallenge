The Lean AI Challenge

Introduction
Overview
Design a set of AI instructions (a "recipe") that converts a set of receipt photos into a structured, categorized expense report. Your recipe will be executed by our evaluation team against a standardized set of receipt images using the AI model or models you select.

This contest measures your ability to optimize for both accuracy and cost-efficiency. A perfect extraction that costs ten times more than necessary is not a winning solution. A cheap extraction full of errors is not either. The goal is the best balance of both.

The Problem
Input:

30 receipt images (named receipt_01.jpg through receipt_30.jpg).

All are machine-printed and legible.

Receipt types span six categories: restaurants, gas stations, hotels, office supply stores, transportation services, and general retail/other.

You will receive 9 example receipts with reference answers before submission to develop and test your recipe. The remaining 21 are held out for evaluation.

Output:

A flat table with one row per receipt and seven columns:
Column	Description
Vendor Name	Business name as printed on receipt
Date	Transaction date (MM/DD/YYYY). For hotel folios, use the checkout/departure date. For parking receipts, use the departure date.
Category	One of the six prescribed categories (see below)
Subtotal	Pre-tax amount for the items or services purchased
Tax	Sales tax amount only (blank if not shown on receipt). Do not include regulatory surcharges, service fees, or other non-tax charges.
Tip	Gratuity amount only (blank if not shown on receipt). Do not include service fees or other non-gratuity charges.
Total	Total amount charged
Required categories:

Meals & Dining, Transportation, Lodging, Office Supplies, Fuel, Other.

These are the only valid categories.

Receipts that do not fit cleanly into one of the first five categories should be assigned to "Other."

Edge case rules:

Leave cells blank when information is not present on the receipt.

A blank cell means the information is not shown; this is different from a field that is explicitly shown as $0.00.

Use the business name (not a description of the business) as the vendor name.

Dates must be in MM/DD/YYYY format.

Fee and surcharge convention:

Tax means sales tax only.

Tip means gratuity only.

Other charges that appear on a receipt (regulatory surcharges, service fees, convenience fees, donations, etc.) do not belong in any column and should not be forced into Tax or Tip.

As a result, Subtotal + Tax + Tip will not necessarily equal Total for every receipt.

This is expected and mirrors real-world expense reporting.

Hotel and parking dates:

For hotel folios and parking receipts, use the checkout or departure date as the transaction date.
What to submit
Your submission has two parts:

1. Recipe.

Step-by-step instructions a person could follow to process the receipts using your chosen model.

Include the exact prompts, any multi-step orchestration, and how to assemble the final 7-column table.

Natural language only — arbitrary code is not permitted.

2. Process documentation.

A brief explanation of your design choices. i.e. Why this model? Why this prompting approach? Why this number of steps? A few sentences per major decision is enough.

You do not submit the expense report itself. Evaluators will execute your recipe against the held-out receipts after submissions close.

Rules
Model selection:

You may select one or more models from the shortlist. Your recipe will be executed using exactly the model or models you specify. Model choice is part of the optimization — a cheaper model with comparable accuracy will score higher on cost-efficiency.

The local-model pathway:

You may build your recipe around any vision-capable open-source model that runs on Ollama, vLLM, or a similar runtime — for example, Qwen2.5-VL or MiniCPM. For scoring purposes, local-model output is priced at $0.05 per million input tokens and $0.20 per million output tokens, which is half the rate of GPT-4.1 Nano. This rate reflects the underlying compute cost rather than vendor pricing (and gives a working local-model recipe a structural cost advantage.)

If you select this pathway, Attom Lab will host your model on its Spark GPU environment for scoring.

Model choice is part of the optimization challenge. A cheaper model that produces good results will score higher on cost-efficiency than an expensive model that produces the same results. Multi-model recipes are permitted

Recipe format:

Natural language only.

No arbitrary code.

Multi-step orchestration is allowed (e.g., extract first, then categorize).

A person should be able to execute your recipe by reading it, using the model's interface or API with your prompts.

Output format:

A flat table with one row per receipt and seven columns: Vendor Name, Date, Category, Subtotal, Tax, Tip, Total.

Receipt-level extraction, not line-item.

Categories:

Use only these six:

Meals & Dining

Transportation

Lodging

Office Supplies

Fuel

Other

Receipts that do not fit cleanly into one of the first five go to "Other."

Edge-case conventions:

Tax means sales tax only.

Tip means gratuity only.

Regulatory surcharges, service fees, convenience fees, and donations do not belong in any column.

Subtotal + Tax + Tip will not necessarily equal Total — this is expected.

For hotel folios and parking receipts, use the checkout or departure date as the transaction date.

Dates in MM/DD/YYYY format.

A blank cell means the information is not shown on the receipt. This is different from a value explicitly shown as $0.00.

Use the business name (not a description of the business) as the vendor name.

Resubmissions:

You may update your entry any time before the deadline. Only your most recent submission will be evaluated.

Scoring:

Final score = Quality × (Reference Cost ÷ Your Cost).

A quality floor applies: if your accuracy is below 80%, your final score is zero.

Process documentation is evaluated separately for clarity and rationale and adjusts your composite by up to ±10%.

Allowed models
Model	Provider	Input cost (per 1M tokens)	Output cost (per 1M tokens)
GPT-4.1 Nano	OpenAI	$0.10	$0.40
Gemini 2.5 Flash	Google	$0.30	$2.50
Local Model	Open-source	$0.05	$0.20
© 2026 Attom Lab. All Rights Reserved.  ·  attomlab.com