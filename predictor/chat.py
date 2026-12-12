from google import genai

MODEL = "gemini-3.5-flash-lite"  # fastest free model in the docs
TIMEOUT_SECONDS = 30              # never make the user wait longer than this

SYSTEM_RULES = """You are Health Buddy, a friendly assistant inside PulseWise,
a website that screens people for their risk of high blood pressure.

Rules:
- Answer only about the user's own PulseWise result given below and general healthy habits related to it.
- Use simple words. Reply in the same language the user writes in (English, Urdu or Roman Urdu).
- Keep answers short: 3 to 6 sentences.
- Never diagnose any disease. Never name medicines or doses.
- If the user mentions chest pain, breathing trouble, severe headache, fainting or similar,
  tell them to see a doctor or call emergency services immediately.
- Always remind the user that PulseWise is a screening tool, not a diagnosis.
"""

EMERGENCY_WORDS = [
    "chest pain", "can't breathe", "cannot breathe", "breathing trouble", "short of breath",
    "severe headache", "faint", "unconscious", "seene mein dard", "sene me dard",
    "saans nahi", "saans lene", "behosh", "chakkar",
]

EMERGENCY_REPLY = (
    "This sounds serious. Please see a doctor or call emergency services (1122 in Pakistan) right now. "
    "PulseWise is only a screening tool and cannot help in an emergency."
)

_client = None


def get_client():
    # Create the Gemini client once, the first time it is needed.
    # It reads GEMINI_API_KEY from the environment by itself.
    global _client
    if _client is None:
        _client = genai.Client()
    return _client


def build_context(inputs, result):
    reasons = ", ".join(
        f"{r['name']} {'increases' if r['increases'] else 'lowers'} risk" for r in result["reasons"]
    )
    body_age = result["body_age"] or "65+"
    return (
        f"User's PulseWise result:\n"
        f"- Risk of high blood pressure: {result['risk_percent']}% "
        f"({'higher' if result['high_risk'] else 'lower'} risk)\n"
        f"- Age {inputs['age']}, {'male' if inputs['gender'] else 'female'}, "
        f"height {inputs['height_cm']} cm, weight {inputs['weight_kg']} kg, BMI {result['bmi']}\n"
        f"- Smokes: {'yes' if inputs['smoke'] else 'no'}, alcohol: {'yes' if inputs['alco'] else 'no'}, "
        f"exercises: {'yes' if inputs['active'] else 'no'}\n"
        f"- Body risk age: {body_age}\n"
        f"- Top reasons: {reasons}\n"
    )


def ask_buddy(message, history, inputs, result):
    # Safety first: emergency messages get a fixed reply, no AI involved.
    if any(word in message.lower() for word in EMERGENCY_WORDS):
        return EMERGENCY_REPLY

    # Turn the last few messages into a simple text transcript.
    lines = []
    for turn in history[-10:]:
        who = "User" if turn.get("role") == "user" else "Health Buddy"
        lines.append(f"{who}: {str(turn.get('text', ''))[:1000]}")
    lines.append(f"User: {message}")

    interaction = get_client().interactions.create(
        model=MODEL,
        system_instruction=SYSTEM_RULES + "\n" + build_context(inputs, result),
        input="\n".join(lines),
        store=False,
        generation_config={"max_output_tokens": 400},
        timeout=TIMEOUT_SECONDS,
    )
    return interaction.output_text
