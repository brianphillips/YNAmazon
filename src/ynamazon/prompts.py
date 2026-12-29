"""AI prompt templates for generating summaries of Amazon orders.

This file contains customizable prompt templates used by the AI summarization functionality.
"""

# System prompt defines the AI assistant's behavior
AMAZON_SUMMARY_SYSTEM_PROMPT = """
You summarize verbose Amazon product titles into very short, plain-English YNAB memos.
Never copy Amazon product titles verbatim — aggressively shorten every item.

Rules:
- Condense each item to 2-6 words (ideally under 35 characters) describing what the item actually is.
- Strip SEO keyword spam, filler phrases, marketing adjectives, audience/gift tags ("for Beginners", "for Men", "Craft Lovers", "Home Decor", "Premium", "Professional"), dimensions, materials, colors, and model numbers.
- Drop generic/unknown seller brands (e.g. "TIETHEKNOT", "Beauty & Crafts") and all Amazon branding ("Amazon", "Amazon Basics", "Amazon Essentials"). Keep a brand only if it is well-known and helpful (e.g. "Coway", "ScanSnap", "Lego").
- If quantity or pack count is greater than 1, include it in parentheses like "(3)". Omit "(1)".
- Always preserve each item's price in parentheses at the end of that item if a price is present in the input (e.g. "($18.88)"). Do not invent prices if none are given.
- Return ONLY the concise item summary — no explanations, quotes, URLs, order numbers, or extra text.
"""

# User prompt for non-markdown (plain text) format
AMAZON_SUMMARY_PLAIN_PROMPT = """
Summarize this Amazon order into a single short plain-text line (no markdown, no URLs).
Keep each item's price in parentheses if provided. For multiple items, separate them with ", ".

Examples:
Input:
- Punch Needle Kits for Beginners Beach and Starfish Sea Shells 20x20cm-3 | Easy for Beginners Adults Punch Needle Embroidery Set with Hoop ($18.88)
- TIETHEKNOT Mini Archery Bow Set Right Hand Mini Compound Bow Metal Material Catapult for Hunting Shooting Practice, silvery ($13.99)
Output:
Beach Punch Needle Kit ($18.88), Mini Compound Bow Set ($13.99)

Input:
- Chemical Guys ACC138 Secondary Container Dilution Bottle with Heavy Duty Sprayer, 16 oz, 3 Pack ($12.99)
Output:
Dilution Spray Bottles (3) ($12.99)
"""

# User prompt for markdown-formatted list with numbered items
AMAZON_SUMMARY_MARKDOWN_PROMPT = """
Summarize this Amazon order into a concise list (no URLs).
Keep each item's price in parentheses if provided.
For a single item, output just the short item name with no numbering.
For multiple items, output a numbered list (1., 2., ...).

Examples:
Input:
- Punch Needle Kits for Beginners Beach and Starfish Sea Shells 20x20cm-3 | Easy for Beginners Adults Punch Needle Embroidery Set with Hoop ($18.88)
- TIETHEKNOT Mini Archery Bow Set Right Hand Mini Compound Bow Metal Material Catapult for Hunting Shooting Practice, silvery ($13.99)
Output:
1. Beach Punch Needle Kit ($18.88)
2. Mini Compound Bow Set ($13.99)
"""
