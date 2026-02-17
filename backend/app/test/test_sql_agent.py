from dotenv import load_dotenv
load_dotenv()
from app.services.mongo_service import mongo

db = mongo.db

db["users"].create_index("username", unique=True)
db["users"].create_index("email", unique=True)

print("Indexes created successfully")