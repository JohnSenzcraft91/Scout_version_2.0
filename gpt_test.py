from openai import AzureOpenAI

# Create AzureOpenAI client
client = AzureOpenAI(
    azure_endpoint="https://szc-azure-openai.openai.azure.com/",
    api_key="c9085fe1ee6f4f9e8bb27361673cff9f",
    api_version="2024-05-01-preview",
)

# System prompt
pre_text_1 = """
You are an AI assistant to extract important information from the given news. The reply must be in JSON structure with the keys -> "news date", "news source", "news summary", "entities", "location", "type", "timeline", "size", "industry", "sector", "product". There can be multiple news. Do not include any preamble. The result should be in JSON only.
"""

# Input news
text = """
Apple Inc. announced a new line of MacBook Pro laptops during a press event in Cupertino on April 24, 2025. The devices feature the new M4 chip, expected to improve performance by 35%. Analysts say this move is likely to influence the semiconductor and consumer electronics markets significantly.
"""

# Send request
response = client.chat.completions.create(
    model="gpt4odeployment",  # <-- use your Azure deployment name
    messages=[
        {"role": "system", "content": pre_text_1},
        {"role": "user", "content": text}
    ],
    temperature=0.1,
    top_p=0.95,
)

# Print the response
print(response.choices[0].message.content)
