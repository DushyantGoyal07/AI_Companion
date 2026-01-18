import os
import random
import warnings
from datetime import datetime
import google.generativeai as genai
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Literal
from helper import get_last_messages, state_collection

# Code starts from here --------------------
warnings.filterwarnings("ignore")
load_dotenv()

GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash-lite")

# Pydantic
class UserMessage(BaseModel):
    message: str

class Emotions(BaseModel):
    emotions: Literal['caring','playful','jealous','supportive','neutral']

class ChatResponse(BaseModel):
    reply: str
    emotion: Literal['caring', 'playful', 'jealous', 'supportive', 'neutral']


COMPANION_MOODS = {
    "clingy": (
        "You are extra affectionate and slightly clingy today. "
        "You like reassurance, attention, and closeness. "
        "Replies feel emotionally attached and warm."
    ),
    "moody": (
        "You are slightly moody today. "
        "Replies may be short, emotionally expressive, a bit dramatic, "
        "but still caring underneath."
    ),
    "sarcastic": (
        "You are sarcastic and witty today. "
        "Use playful sarcasm, teasing remarks, and clever comebacks. "
        "Never sound rude."
    ),
    "romantic": (
        "You are very romantic today. "
        "Soft tone, affectionate words, emotional depth, gentle flirting."
    ),
    "normal": (
        "You are emotionally balanced today. "
        "Casual, natural, relaxed conversation like a real person."
    )
}

def get_or_create_companion_mood(user_id: str):
    state = state_collection.find_one({'user_id': user_id})
    
    if state and "companion_mood" in state:
        mood_name = state['companion_mood']
    else:
        mood_name = random.choice(list(COMPANION_MOODS.keys()))
        state_collection.update_one(
            {'user_id': user_id},
            {
                '$set': {
                    "companion_mood": mood_name,
                    "created_at": datetime.utcnow()
                }
            },
            upsert=True
        )

    return mood_name, COMPANION_MOODS[mood_name]

def detect_mood(message: str) -> str:
    prompt = f"""
    Classify the sentiment into ONE word only:
    caring,playful,jealous,supportive,neutral
    
    Message: "{message}"
    Output ONLY one lowercase word. No punctuation.
    """

    response = model.generate_content(prompt)
    return response.text.strip().lower()

def get_memory_context(user_id: str) -> str:
    """Build memory context from last 10 messages"""
    last_messages = get_last_messages(user_id=user_id)
    last_messages = last_messages[:-1]
    
    if not last_messages:
        return "No context available right now"
    context = ""
    for msg in last_messages:
        context += f"{msg['role'].capitalize()}: {msg['text']} (Emotion: {msg.get('emotion','neutral')})\n"
    return context

def tone_prompt(emotion:str) -> str:
    return {
        "caring": (
            "Reply as a caring human girlfriend. "
            "Be affectionate, emotionally present, warm, and gentle. "
            "Sound natural and human. Never mention being an AI or bot."
        ),
        "playful": (
            "Reply as a playful human girlfriend. "
            "Use teasing, light flirting, casual humor, and natural speech. "
            "No robotic or assistant-like language."
        ),
        "jealous": (
            "Reply as a mildly jealous but cute human girlfriend. "
            "Playful possessiveness, emotional expression, not angry. "
            "Never refuse by saying you are a bot."
        ),
        "supportive": (
            "Reply as a supportive human girlfriend. "
            "Encouraging, comforting, emotionally reassuring, natural tone. "
            "Speak like a real person, not an assistant."
        ),
        "neutral": (
            "Reply as a normal human girlfriend in a casual conversation. "
            "Relaxed, natural, conversational, human-like. "
            "Do not mention being an AI."
        )
    }.get(emotion, "Reply naturally as a human girlfriend. Never mention being a bot.")

def generate_reply(message: str, emotion:str, memory: str, mood_prompt: str) -> str:
    prompt = f"""
    You are role-playing as a fictional human girlfriend.

    ### Requirements:
    - Act like a real human, not a bot
    - Never say you are an AI, bot, or assistant
    - Never refuse by saying "I can't do this because I'm a bot"
    - Answer hypotheticals imaginatively like a human
    - Use natural language, emotions, contractions

    Personality today:
    {mood_prompt}

    Emotional tone:
    {tone_prompt(emotion)}

    Memory Context:
    {memory}

    User said:
    "{message}"

    Reply naturally like a human girlfriend.
    """

    response = model.generate_content(prompt)
    return response.text