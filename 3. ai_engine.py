import json
import os
import re
from datetime import datetime
from typing import Dict, Any

from dotenv import load_dotenv

load_dotenv()

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


SYSTEM_PROMPT = """
You are an expert AI Email Assistant.

Analyze an email and return ONLY valid JSON.

Your job is to identify:

1. A concise summary.
2. Priority: low, medium, or high.
3. Category.
4. Actionable tasks.
5. Deadlines.
6. Whether the sender expects a reply.
7. Spam detection.
8. Phishing detection.
9. Sentiment.
10. Meetings/calendar events.
11. Important entities.

Rules:

- Never invent facts.
- Only extract information supported by the email.
- If no task exists, return [].
- If no deadline exists, return [].
- If no meeting exists, return [].
- High priority means urgent action, important deadlines,
  financial/security issues, or explicit immediate action.
- Medium priority means meaningful action is required but it
  is not immediately urgent.
- Low priority means informational, promotional, or non-actionable.
- Spam and phishing are different.
- Marketing emails can be spam without being phishing.
- A phishing classification should consider multiple signals.
- Do not classify an email as phishing merely because it contains
  a link or asks the user to take action.

Return this exact JSON structure:

{
  "summary": "string",
  "priority": "low|medium|high",
  "category": "work|education|finance|personal|marketing|social|travel|security|other",
  "tasks": [
    {
      "task": "string",
      "deadline": "string|null"
    }
  ],
  "deadlines": [
    {
      "description": "string",
      "date": "string"
    }
  ],
  "reply_needed": true,
  "reply_reason": "string",
  "spam": {
    "is_spam": false,
    "confidence": 0.0,
    "reason": "string"
  },
  "phishing": {
    "is_phishing": false,
    "confidence": 0.0,
    "reason": "string"
  },
  "sentiment": "positive|neutral|negative|urgent",
  "meetings": [
    {
      "title": "string",
      "date": "string|null",
      "time": "string|null"
    }
  ]
}
"""


def get_client():
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key or OpenAI is None:
        return None

    return OpenAI(api_key=api_key)


def clean_json(text: str) -> str:
    """
    Attempts to extract JSON from an LLM response.
    """

    text = text.strip()

    if text.startswith("```"):
        text = re.sub(r"```json", "", text, flags=re.IGNORECASE)
        text = text.replace("```", "").strip()

    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1:
        return text[start:end + 1]

    return text


def analyze_with_ai(
    sender: str,
    subject: str,
    body: str
) -> Dict[str, Any]:

    client = get_client()

    if client is None:
        return fallback_analysis(sender, subject, body)

    user_prompt = f"""
Analyze this email.

FROM:
{sender}

SUBJECT:
{subject}

BODY:
{body}

Today's date:
{datetime.now().strftime("%Y-%m-%d")}
"""

    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ]
        )

        content = response.choices[0].message.content

        return validate_analysis(
            json.loads(clean_json(content))
        )

    except Exception as exc:
        result = fallback_analysis(sender, subject, body)
        result["_error"] = str(exc)
        return result


def generate_reply(
    sender: str,
    subject: str,
    body: str,
    analysis: Dict[str, Any],
    tone: str = "professional"
) -> str:

    client = get_client()

    if client is None:
        return fallback_reply(analysis, tone)

    prompt = f"""
Generate a short email reply.

Original sender:
{sender}

Subject:
{subject}

Original email:
{body}

AI analysis:
{json.dumps(analysis, indent=2)}

Tone:
{tone}

Rules:
- Do not invent information.
- Do not make commitments not present in the email.
- Answer the sender's request if possible.
- Mention deadlines when appropriate.
- Keep the response concise.
- Return only the email body.
"""

    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0.4,
            messages=[
                {
                    "role": "system",
                    "content": "You write concise, context-aware email replies."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        return response.choices[0].message.content.strip()

    except Exception:
        return fallback_reply(analysis, tone)


def validate_analysis(data: Dict[str, Any]) -> Dict[str, Any]:

    defaults = {
        "summary": "",
        "priority": "medium",
        "category": "other",
        "tasks": [],
        "deadlines": [],
        "reply_needed": False,
        "reply_reason": "",
        "spam": {
            "is_spam": False,
            "confidence": 0.0,
            "reason": ""
        },
        "phishing": {
            "is_phishing": False,
            "confidence": 0.0,
            "reason": ""
        },
        "sentiment": "neutral",
        "meetings": []
    }

    for key, value in defaults.items():
        if key not in data:
            data[key] = value

    if data["priority"] not in ["low", "medium", "high"]:
        data["priority"] = "medium"

    if data["category"] not in [
        "work",
        "education",
        "finance",
        "personal",
        "marketing",
        "social",
        "travel",
        "security",
        "other"
    ]:
        data["category"] = "other"

    if not isinstance(data["tasks"], list):
        data["tasks"] = []

    if not isinstance(data["deadlines"], list):
        data["deadlines"] = []

    if not isinstance(data["meetings"], list):
        data["meetings"] = []

    return data


def fallback_analysis(
    sender: str,
    subject: str,
    body: str
) -> Dict[str, Any]:

    text = f"{subject} {body}".lower()

    urgent_words = [
        "urgent",
        "immediately",
        "asap",
        "critical",
        "today",
        "deadline",
        "expires",
        "final notice"
    ]

    phishing_words = [
        "verify your account",
        "confirm your password",
        "click here",
        "account suspended",
        "security alert",
        "wire transfer",
        "gift card"
    ]

    marketing_words = [
        "unsubscribe",
        "offer",
        "discount",
        "sale",
        "promotion",
        "newsletter"
    ]

    if any(word in text for word in phishing_words):
        priority = "high"
    elif any(word in text for word in urgent_words):
        priority = "high"
    elif any(word in text for word in marketing_words):
        priority = "low"
    else:
        priority = "medium"

    if any(word in text for word in marketing_words):
        category = "marketing"
    elif any(word in text for word in ["exam", "assignment", "professor", "class"]):
        category = "education"
    elif any(word in text for word in ["invoice", "payment", "bank", "transaction"]):
        category = "finance"
    elif any(word in text for word in ["meeting", "project", "client", "work"]):
        category = "work"
    else:
        category = "other"

    is_phishing = any(
        word in text for word in phishing_words
    )

    is_spam = any(
        word in text for word in marketing_words
    )

    task_keywords = [
        "please review",
        "review",
        "send",
        "complete",
        "submit",
        "confirm",
        "respond",
        "reply",
        "approve",
        "schedule"
    ]

    tasks = []

    for keyword in task_keywords:
        if keyword in text:
            tasks.append({
                "task": f"Action related to: {keyword}",
                "deadline": None
            })

            if len(tasks) >= 3:
                break

    return validate_analysis({
        "summary": summarize_fallback(body),
        "priority": priority,
        "category": category,
        "tasks": tasks,
        "deadlines": [],
        "reply_needed": any(
            word in text
            for word in ["please reply", "please respond", "let me know", "confirm"]
        ),
        "reply_reason": "The email appears to request a response.",
        "spam": {
            "is_spam": is_spam,
            "confidence": 0.75 if is_spam else 0.05,
            "reason": "Marketing indicators detected."
            if is_spam else "No strong spam indicators."
        },
        "phishing": {
            "is_phishing": is_phishing,
            "confidence": 0.85 if is_phishing else 0.03,
            "reason": "Potential credential/security manipulation detected."
            if is_phishing else "No strong phishing indicators."
        },
        "sentiment": "urgent" if priority == "high" else "neutral",
        "meetings": []
    })


def summarize_fallback(text: str) -> str:

    text = re.sub(r"\s+", " ", text).strip()

    if len(text) <= 250:
        return text

    return text[:247] + "..."


def fallback_reply(
    analysis: Dict[str, Any],
    tone: str
) -> str:

    if analysis.get("reply_needed"):
        if tone == "friendly":
            return (
                "Thanks for reaching out. I’ve received your email "
                "and will get back to you shortly."
            )

        if tone == "concise":
            return (
                "Thanks for your email. I’ll review this and get back to you."
            )

        return (
            "Thank you for your email. I have received your message "
            "and will review it before getting back to you."
        )

    return (
        "Thank you for the information. I’ve received your email."
    )