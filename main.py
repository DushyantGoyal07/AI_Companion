import warnings
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from companion import detect_mood, get_memory_context, generate_reply, get_or_create_companion_mood
from helper import save_message

warnings.filterwarnings("ignore")

# --- Configure Logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Companion",
    description="API for the AI Companion for conversation",
    version="1.0.0"
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins. In production, specify your frontend's domain(s)
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, OPTIONS, etc.)
    allow_headers=["*"],  # Allows all headers
)

# Payload
class MessageRequest(BaseModel):
    user_id:str
    user_message:str

class MessageResponse(BaseModel):
    agent_response: str
    user_id: str
    state: dict

@app.post('/chat', response_model=MessageResponse)
def chat(payload: MessageRequest):
    save_message(
        user_id=payload.user_id,
        role='User',
        text=payload.user_message,
        emotion='unknown'
    )

    emotion = detect_mood(payload.user_message)
    memory = get_memory_context(user_id=payload.user_id)

    mood_name, mood_prompt = get_or_create_companion_mood(payload.user_id)

    reply = generate_reply(
        message=payload.user_message,
        emotion=emotion,
        memory=memory,
        mood_prompt=mood_prompt
    )

    state = {
        "emotion": emotion,
        "companion_mood": mood_name,
        "memory_used": bool(memory)
    }

    save_message(
        user_id=payload.user_id,
        role='Bot',
        text=reply,
        emotion=emotion
    )

    logger.info("=========Memory Context==========")
    logger.info(payload.user_message)
    logger.info(memory)
    print(memory)

    return MessageResponse(
        agent_response=reply,
        user_id=payload.user_id,
        state=state
    )