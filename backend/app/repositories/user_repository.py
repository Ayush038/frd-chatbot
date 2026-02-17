from datetime import datetime


class UserRepository:

    def __init__(self, db):
        self.collection = db["users"]

    def create_user(self, user_data: dict):
        user_data["created_at"] = datetime.utcnow()
        return self.collection.insert_one(user_data)

    def find_by_username(self, username: str):
        return self.collection.find_one({"username": username})

    def find_by_email(self, email: str):
        return self.collection.find_one({"email": email})