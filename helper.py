import os
import warnings
import logging
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv

# Code starts from here ------------------
load_dotenv()

warnings.filterwarnings('ignore')
logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
client = MongoClient(MONGO_URI)

db = client.chatdb
state_collection = db.user_state
messages_collection = db.messages

def save_message(user_id:str, role:str, text:str, emotion:str):
    """Save a single message to MongoDB"""
    messages_collection.insert_one({
        "user_id": user_id,
        "role": role,
        "text": text,
        "emotion": emotion,
        "created_at": datetime.utcnow()
    })

def get_last_messages(user_id:str, limit:int=10):
    """Retrieve last 10 messages for context"""
    last_messages = list(messages_collection.find(
        {"user_id": user_id}
    ).sort("created_at", -1).limit(limit))
    last_messages.reverse()
    return last_messages