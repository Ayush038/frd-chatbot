import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()


class MongoService:

    def __init__(self):

        uri = os.getenv("MONGO_URI")

        if not uri:
            raise RuntimeError("MONGO_URI missing in .env")

        self.client = MongoClient(uri)

        self.db = self.client["frd_chatbot"]

        print("MongoDB connected successfully")


mongo = MongoService()