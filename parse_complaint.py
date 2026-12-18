import json, sys
from azure_client import client, DEPLOYMENT

schema = {
    "name": "complaint",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "issue_type": {"type": "string", "enum": ["missing", "damaged", "pilfered", "delayed", "other"]},
            "flight_number": {"type": ["string", "null"]},
            "bag_tag": {"type": ["string", "null"]},
            "bag_colour": {"type": ["string", "null"]},
            "bag_brand": {"type": ["string", "null"]},
            "bag_type": {"type": ["string", "null"]},
            "distinctive_marks": {"type": "array", "items": {"type": "string"}},
            "contact_preference": {"type": ["string", "null"]},
            "sentiment": {"type": "string", "enum": ["calm", "frustrated", "angry"]},
            "missing_info": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["issue_type", "flight_number", "bag_tag", "bag_colour", "bag_brand",
                     "bag_type", "distinctive_marks", "contact_preference",
                     "sentiment", "missing_info"],
        "additionalProperties": False,
    },
}

SYSTEM = (
    "You extract baggage complaint details for an airline baggage services team. "
    "Use only facts stated by the passenger; use null when not stated. Never guess "
    "flight numbers or tag numbers. In missing_info, list what an agent still needs "
    "to ask to open a file (e.g. flight number, bag tag, contact details)."
)

text = open(sys.argv[1], encoding="utf-8").read()

r = client.chat.completions.create(
    model=DEPLOYMENT,
    temperature=0,
    response_format={"type": "json_schema", "json_schema": schema},
    messages=[{"role": "system", "content": SYSTEM},
              {"role": "user", "content": text}],
)

print(json.dumps(json.loads(r.choices[0].message.content), indent=2, ensure_ascii=False))
print("Tokens:", r.usage.total_tokens)