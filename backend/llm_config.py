import os
from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()

# llama3-70b-8192 was decommissioned  replacement is llama-3.3-70b-versatile
GROQ_MODEL = "llama-3.3-70b-versatile"


def get_llm(temperature: float = 0.3) -> ChatGroq:
    return ChatGroq(
        model=GROQ_MODEL,
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=temperature,
    )
