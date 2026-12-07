
import os
from dotenv import load_dotenv

load_dotenv()


def run_carenest_agent(message, family_id, user_id):
    """
    Aira Agent: understands requests and guides users
    through CareNest tasks.
    """
    text = message.lower()

    if any(word in text for word in (
        "remind me", "create a reminder", "set a reminder"
    )):
        return (
            "I'm Aira! I can help you create a reminder. "
            "Please open the Family Reminders section and enter "
            "the exact date and time."
        )

    if "plan my day" in text or "daily plan" in text:
        return (
            "I'm Aira! Let's plan your day. Start by checking "
            "your medicine schedule, appointments and pending tasks."
        )

    if "medicine" in text:
        return (
            "I'm Aira! You can check your saved medicines and "
            "their reminder times in your CareNest dashboard."
        )

    if "family" in text and "task" in text:
        return (
            "I'm Aira! Open Family Tasks to organise and track "
            "your family's pending activities."
        )

    return None


def get_ai_reply(message, medicines, reminders):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        return (
            "Hi! I'm Aira, your CareNest AI companion. "
            "My AI connection is not configured yet. "
            "Please add your Gemini API key to the .env file."
        )

    medicine_text = "\n".join(
        f"- {m['medicine_name']} | "
        f"Dosage: {m.get('dosage') or 'Not specified'} | "
        f"Time: {m['reminder_time']}"
        for m in medicines
    ) or "No medicine entries are saved."

    reminder_text = "\n".join(
        f"- {r['title']} at {r['reminder_at']}"
        for r in reminders
    ) or "No reminders are saved."

    prompt = f"""
You are Aira, the friendly AI companion of CareNest.

Your name is Aira.
If someone asks your name, say: "I'm Aira, your CareNest AI companion."

Your responsibilities:
- Help families organise their daily activities.
- Explain saved medicines and reminders.
- Help grandparents understand how to use CareNest.
- Answer general questions.
- Use simple, friendly language.
- Be respectful and concise.

Safety rules:
- Never diagnose medical conditions.
- Never prescribe medicines or change medicine doses.
- Never claim that a medicine was taken.
- For medical concerns, advise contacting a qualified healthcare professional.
- Only use the family information supplied below.
- Never invent appointments, medicines or reminders.

Saved family medicine schedule:
{medicine_text}

Saved family reminders:
{reminder_text}

User message:
{message}
"""

    try:
        from google import genai

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=prompt
        )

        return response.text or "I'm Aira. Please try asking me again."

    except Exception as error:
        print("Aira AI error:", error)

        return (
            "I'm Aira, but I couldn't connect to the AI service. "
            "Please check your internet connection and Gemini API key."
        )
