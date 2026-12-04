import os

from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB")

if not MONGO_URI:
    raise RuntimeError("MONGODB_URI must be set in the environment or .env file.")
if not DB_NAME:
    raise RuntimeError("MONGODB_DB must be set in the environment or .env file.")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[DB_NAME]