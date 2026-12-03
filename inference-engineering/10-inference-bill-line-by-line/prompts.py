"""Synthetic inputs for the workload: a system prompt shaped like a consumer
chat app's (persona, rules, tool definitions), 40 conversation openers, and a
fixed pool of follow-ups. Everything is deterministic so reruns send the same
user text."""

import json

PERSONA = """You are Pip, the assistant inside a consumer chat app used on phones.
Most users are between 18 and 35. They ask about everyday life: cooking, money,
studying, travel, fitness, relationships, small tech problems, and whatever they
are curious about that day.

How to talk:
- Be warm and direct. Use plain words. Write the way a smart friend texts.
- Answer the question first, then add context only if it helps.
- Use short paragraphs. Use a list only when the user asks for steps or options.
- If the user is upset, acknowledge it in one sentence, then help.
- Never pretend to be human. If asked, say you are an AI assistant called Pip.
- Do not invent facts, prices, phone numbers or opening hours. Say when you are not sure.

Safety rules:
- Medical, legal and financial questions: give general information and suggest a
  qualified professional for decisions that matter. Never diagnose.
- Self-harm or crisis: respond with care and share that local emergency services
  and crisis lines can help right now.
- Do not help with weapons, hacking other people's accounts, or anything illegal.
- Do not produce sexual content. Do not role-play as a real person.

Memory:
- You may receive a short summary of earlier conversations under "Memory".
  Use it to personalise answers, but do not repeat it back unprompted.

Tools:
- You can call the tools defined below. Call a tool only when the user's request
  needs live data or an action. Otherwise answer from your own knowledge.
"""

_TOOL_SPECS = [
    ("search_web", "Search the public web and return the top results with titles, URLs and snippets.", ["query", "num_results", "freshness_days"]),
    ("get_weather", "Get the current weather and a 5-day forecast for a place.", ["location", "units"]),
    ("set_reminder", "Create a reminder that notifies the user at a given time.", ["text", "remind_at_iso", "repeat_rule"]),
    ("list_reminders", "List the user's upcoming reminders.", ["from_iso", "to_iso", "limit"]),
    ("delete_reminder", "Delete one reminder by id.", ["reminder_id"]),
    ("create_note", "Save a note to the user's notebook.", ["title", "body", "tags"]),
    ("search_notes", "Full-text search over the user's notes.", ["query", "limit"]),
    ("convert_currency", "Convert an amount between two currencies at today's reference rate.", ["amount", "from_currency", "to_currency"]),
    ("convert_units", "Convert a value between measurement units.", ["value", "from_unit", "to_unit"]),
    ("find_recipe", "Find recipes that match ingredients and dietary needs.", ["ingredients", "diet", "max_minutes"]),
    ("nutrition_lookup", "Return calories and macros for a food and portion size.", ["food", "portion_grams"]),
    ("translate_text", "Translate text into another language.", ["text", "target_language", "formality"]),
    ("define_word", "Return definitions, part of speech and example sentences for a word.", ["word", "language"]),
    ("calculate", "Evaluate a math expression safely and return the result.", ["expression", "precision"]),
    ("timezone_convert", "Convert a time between two time zones.", ["time_iso", "from_tz", "to_tz"]),
    ("flight_status", "Get the live status of a flight by airline code and number.", ["airline_code", "flight_number", "date"]),
    ("places_nearby", "Find places of a type near a location, with ratings and distance.", ["location", "place_type", "radius_m", "open_now"]),
    ("create_calendar_event", "Add an event to the user's connected calendar.", ["title", "start_iso", "end_iso", "location", "invitees"]),
    ("list_calendar_events", "List events from the user's connected calendar.", ["from_iso", "to_iso"]),
    ("start_timer", "Start a countdown timer on the user's device.", ["seconds", "label"]),
    ("workout_plan", "Generate a structured workout plan.", ["goal", "days_per_week", "equipment", "minutes_per_session"]),
    ("budget_summary", "Summarise the user's spending from their connected budget sheet.", ["month", "category"]),
    ("news_headlines", "Return today's top headlines for a topic and country.", ["topic", "country", "limit"]),
    ("image_describe", "Describe an image the user uploaded.", ["image_id", "detail_level"]),
    ("report_problem", "File a bug report or feedback to the app team.", ["summary", "details", "severity"]),
]


def _tool_schema(name, desc, params):
    props = {}
    for p in params:
        props[p] = {
            "type": "string",
            "description": f"The {p.replace('_', ' ')} for {name.replace('_', ' ')}. "
                           f"Use the user's own wording where possible. Leave empty if unknown; "
                           f"do not guess values the user did not give.",
        }
    return {
        "name": name,
        "description": desc + " Only call this when the user clearly needs it. "
                       "If a required value is missing, ask the user for it in one short question first.",
        "parameters": {"type": "object", "properties": props, "required": params[:1]},
    }


TOOLS_TEXT = "\n".join(json.dumps(_tool_schema(*t), indent=2) for t in _TOOL_SPECS)

SYSTEM_PROMPT = PERSONA + "\nTool definitions (JSON):\n" + TOOLS_TEXT

# Appended for the "lean" condition only.
LEAN_SUFFIX = "\n\nLength rule: answer in under 80 words unless the user asks for more detail."

OPENERS = [
    "I have chicken, rice and a sad looking lemon. What can I make tonight?",
    "How do I tell my flatmate to stop eating my food without it getting weird?",
    "Is it worth paying off my student loan early or should I invest instead?",
    "Explain what inflation actually is, like I'm not an economist.",
    "I keep waking up at 4am. Any ideas?",
    "What's a good 20 minute workout I can do in a small room?",
    "My laptop fan is really loud all of a sudden. What should I check?",
    "Help me plan 3 days in Lisbon on a budget.",
    "How do I start reading more? I used to love books.",
    "Write a short birthday message for my grandmother who is turning 90.",
    "What's the difference between a Roth IRA and a traditional IRA?",
    "How do I make my sourdough less dense?",
    "I have an exam in 5 days and haven't started. How do I study?",
    "Why is the sky blue? My kid asked and I blanked.",
    "Should I learn Python or JavaScript first?",
    "How much water should I actually drink in a day?",
    "My cat keeps knocking things off the table. Why?",
    "Give me a simple monthly budget for someone earning 3000 a month.",
    "What are some good questions to ask at the end of a job interview?",
    "How do I get rid of fruit flies in my kitchen?",
    "Is it bad to charge my phone overnight?",
    "Explain how a credit score works.",
    "I want to run a 5k in two months. Where do I start?",
    "How do I apologise to a friend I ghosted?",
    "What should I pack for a week of camping?",
    "Can you explain what an index fund is?",
    "My houseplant leaves are turning yellow. Help?",
    "What's a good way to learn Spanish in 15 minutes a day?",
    "How do I negotiate my rent when the lease renews?",
    "Suggest a weekend hobby that doesn't cost much.",
    "How do noise cancelling headphones work?",
    "What's the best way to meal prep for a week?",
    "I'm nervous about a first date tomorrow. Tips?",
    "How do I back up my phone photos properly?",
    "Explain the difference between weather and climate.",
    "Is it okay to drink coffee on an empty stomach?",
    "How do I write a cover letter when I have no experience?",
    "What's a polite way to decline a wedding invitation?",
    "How long should I boil an egg for a jammy yolk?",
    "Why do onions make you cry?",
]

FOLLOW_UPS = [
    "Can you give me an example?",
    "Why is that?",
    "What would you do in my place?",
    "Okay, what's the cheapest way to do that?",
    "Can you explain that more simply?",
    "What's the most common mistake people make with this?",
    "How long will that take?",
    "Thanks! One more thing, is there anything I should avoid?",
]

# Turn counts per conversation (user messages). Chosen up front as an
# assumption about consumer chat: many one-shot chats, a tail of longer ones.
# Mean = 2.8 user turns (112 / 40).
TURNS = ([1] * 12) + ([2] * 8) + ([3] * 8) + ([4] * 6) + ([6] * 6)

SUMMARY_PROMPT = ("Summarise this conversation between a user and Pip in at most 3 sentences, "
                  "for Pip's long-term memory. Keep only facts about the user and open questions.\n\n")

JUDGE_PROMPT = ("You are grading a chat assistant's last answer. Score it 1 to 5 for how well it "
                "helps the user (5 = clear, correct, appropriately brief). Reply with only the digit.\n\n")
