from pydantic  import BaseModel
from typing import Literal
from dotenv import load_dotenv
from google import genai
from google.genai import types
import os
from supabase import create_client, Client



load_dotenv()

gemini_api_key = os.getenv("GEMINI_API_KEY") 
client = genai.Client(api_key=gemini_api_key)
url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_SECRET_KEY")
supabase: Client = create_client(url, key)
CHAT_CONFIDENCE = 0.7


class Fact(BaseModel):
    category: Literal ["account", "preference"]
    key: Literal ["company", "plan", "team_size", "reply_style", "language", "timezone"]
    value: str
    statement: str
    evidence_quote: str

def save_facts(customer_id, message_id, facts):
    rows = []

    if not facts:
        return
    conflicts = []
    for fact in facts:
        # To Be continue
        res = supabase.table("memories").select("id,value").eq("customer_id", customer_id).eq("source_message_id", message_id).eq("status", "active").execute()

        if not res.data:
            rows.append({
            "customer_id": customer_id,
            "source_message_id": message_id,
            "category": fact.category,
            "key": fact.key,
            "value": fact.value,
            "statement": fact.statement,
            "evidence_quote": fact.evidence_quote,
            "confidence": CHAT_CONFIDENCE
        })

        else:
            pass



    data = supabase.table("memories").insert(rows).execute()

    if data.data:
        print("Success!")
    else:
        print("Error")

def load_memories(customer_id):
    response = supabase.table("memories").select("id, key, value, statement").eq("status","active").eq("customer_id", customer_id).execute()
    rows = response.data
    return rows

        

        




def extract_facts(message:str):

    response = client.models.generate_content(
        model = "gemini-3.5-flash-lite",
        contents=message,
        config=types.GenerateContentConfig(
            system_instruction="""
You are a customer fact extraction system.

Your task is to extract facts about the customer from a single message.

RULES:
1. Extract only facts the customer explicitly states about themselves or their company.
2. Ignore questions, greetings, and one-off requests or instructions—unless they state an ongoing user preference (such as a preferred reply style or format), which counts as a fact.
3. Do not infer, assume, or invent facts.
4. Use only the predefined keys below. Never create new keys.
5. The evidence_quote must be copied word for word from the original message.
6. Every extracted fact must have direct supporting evidence.
7. If no qualifying facts are found, return an empty list.
8. Do not extract facts about other people.

ALLOWED KEYS:
- company
- plan
- team_size
- reply_style
- language
- timezone

ALLOWED CATEGORIES:
- account
- preference

OUTPUT FORMAT:
Return valid JSON only, without Markdown or explanations.

Example:
[
    {
        "key": "company",
        "value": "Example Company",
        "evidence_quote": "I work at Example Company.",
        "category": "account",
        "statement": "The customer works at Example Company." 
    }
]

If no facts are found, return:
[]

IMPORTANT:
- Always use the exact allowed key names.
- Never invent or rename keys.
- Never paraphrase evidence_quote.
- Preserve the original meaning of extracted values.
"""
        , response_mime_type = "application/json",
        response_schema = list[Fact]
        )
    )

    return response.parsed


if __name__ == "__main__":
    print(load_memories(1))
#     messages = ["Hi! I run Bright Bakery. We're on the Pro plan and we have 4 people on the team. Also, please always reply in short bullet points, I read on my phone.", "Can I get my money back?"
# , "Quick question about seats. Oh btw, we downgraded to Starter last week."]
#     for message in messages:
#         facts = extract_facts(message)
#         if not facts:
#             print("(No facts)")
#         else:
#             for fact in facts:
#                 print(f"Key: {fact.key}")
#                 print(f"Value: {fact.value}")
#                 print(f"Evidence: {fact.evidence_quote}")
#                 print("-" * 40)



