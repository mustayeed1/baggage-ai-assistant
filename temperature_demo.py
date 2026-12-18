import os
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI

load_dotenv()
client = AzureOpenAI(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    azure_ad_token_provider=get_bearer_token_provider(DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"),
    api_version="2024-10-21",
)

prompt = "Suggest a name for an AI assistant for airport baggage teams. One name only."

for temperature in [0.0, 1.2]:
    print(f"\n--- temperature {temperature} ---")
    for _ in range(3):
        response = client.chat.completions.create(
            model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature, max_tokens=20
     )
    
    print(response.choices[0].message.content)
    print()