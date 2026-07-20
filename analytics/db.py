"""
MongoDB connection helper.
Provides a lazy singleton client — no crash at import if Mongo is not running.
"""
from pymongo import MongoClient
from django.conf import settings

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        _client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=3000)
        _db = _client[settings.MONGO_DB_NAME]
    return _db


def get_collection(name: str):
    return get_db()[name]
