from fastapi import FastAPI
from mapwithlist import generate_mapwithlist
import pymongo
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI()

@app.get('/map')
def generate():
    generate_mapwithlist()
    return ""

# New, safer register/login endpoints that accept JSON and hash passwords
from pydantic import BaseModel
from werkzeug.security import generate_password_hash, check_password_hash
from fastapi import HTTPException, status

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str


import json
import threading
import os

class LocalUserStore:
    def __init__(self, path='local_users.json'):
        self.path = path
        self.lock = threading.Lock()
        if not os.path.exists(self.path):
            with open(self.path, 'w') as f:
                json.dump([], f)

    def find_one(self, query):
        email = query.get('Email')
        with open(self.path, 'r') as f:
            users = json.load(f)
        for u in users:
            if u.get('Email') == email:
                return u
        return None

    def insert_one(self, doc):
        with self.lock:
            with open(self.path, 'r') as f:
                users = json.load(f)
            users.append(doc)
            with open(self.path, 'w') as f:
                json.dump(users, f)
        class Res:
            acknowledged = True
        return Res()


def get_user_collection():
    try:
        print('get_user_collection: attempting MongoDB connection...')
        client = pymongo.MongoClient("mongodb+srv://vision:vision@BlitzMed.fmvuepr.mongodb.net/test", serverSelectionTimeoutMS=2000)
        # ensure server is reachable
        client.admin.command('ping')
        print('get_user_collection: MongoDB reachable')
        db = client["ambulance"]
        return db["userlogin"]
    except Exception as e:
        print('get_user_collection: MongoDB not reachable:', e)
        print('get_user_collection: falling back to LocalUserStore')
        # Fallback to local file-backed store when MongoDB is unavailable
        return LocalUserStore()


@app.post('/register')
def register_user(req: RegisterRequest):
    mycol = get_user_collection()
    # debug info
    print('register: using', type(mycol))
    email = req.email.strip().lower()
    if mycol.find_one({"Email": email}):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    hashed = generate_password_hash(req.password)
    doc = {"Name": req.name.strip(), "Email": email, "Password": hashed}
    res = mycol.insert_one(doc)
    if getattr(res, 'acknowledged', True):
        return {"success": True, "message": "Registered"}
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Registration failed")


@app.post('/login')
def login_user(req: LoginRequest):
    mycol = get_user_collection()
    print('login: using', type(mycol))
    email = req.email.strip().lower()
    user = mycol.find_one({"Email": email})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if check_password_hash(user.get("Password", ""), req.password):
        return {"success": True, "message": "Login successful", "name": user.get("Name")}
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

# Booking support: accepts POST /book and stores bookings locally when DB is unavailable
from uuid import uuid4
from typing import Optional
class BookingRequest(BaseModel):
    name: str
    email: str
    phone: str
    hospital: Optional[str] = None
    ambulance_type: Optional[str] = None


class LocalBookingStore:
    def __init__(self, path='bookings.json'):
        self.path = path
        self.lock = threading.Lock()
        if not os.path.exists(self.path):
            with open(self.path, 'w') as f:
                json.dump([], f)

    def insert_one(self, doc):
        with self.lock:
            with open(self.path, 'r') as f:
                bookings = json.load(f)
            bookings.append(doc)
            with open(self.path, 'w') as f:
                json.dump(bookings, f)
        class Res:
            acknowledged = True
        return Res()


def get_booking_store():
    # Try MongoDB 'bookings' collection first
    try:
        client = pymongo.MongoClient("mongodb+srv://vision:vision@BlitzMed.fmvuepr.mongodb.net/test", serverSelectionTimeoutMS=2000)
        client.admin.command('ping')
        db = client["ambulance"]
        return db["bookings"]
    except Exception:
        return LocalBookingStore()


@app.post('/book')
def book(req: BookingRequest):
    store = get_booking_store()
    booking_id = uuid4().hex[:12].upper()
    doc = {
        'booking_id': booking_id,
        'name': req.name.strip(),
        'email': req.email.strip().lower(),
        'phone': req.phone.strip(),
        'hospital': req.hospital or 'Unknown',
        'ambulance_type': req.ambulance_type or 'Standard',
        'driver': {'name': 'Shubham', 'phone': '94630364311'},
    }
    res = store.insert_one(doc)
    if getattr(res, 'acknowledged', True):
        return {'success': True, 'booking': doc}
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='Booking failed')

@app.get('/bookings')
def get_bookings(email: str):
    """
    Return bookings for the given email. Falls back to local bookings.json if MongoDB is unavailable.
    """
    try:
        client = pymongo.MongoClient("mongodb+srv://vision:vision@BlitzMed.fmvuepr.mongodb.net/test", serverSelectionTimeoutMS=2000)
        client.admin.command('ping')
        db = client["ambulance"]
        col = db["bookings"]
        docs = list(col.find({"email": email.strip().lower()}, {"_id": 0}))
        return {"bookings": docs}
    except Exception:
        # fallback to local file-backed store
        try:
            with open('bookings.json', 'r') as f:
                bookings = json.load(f)
        except Exception:
            bookings = []
        filtered = [b for b in bookings if b.get('email', '').strip().lower() == email.strip().lower()]
        return {"bookings": filtered}

origins = ['*']

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files after API routes so API endpoints take precedence
from fastapi.responses import FileResponse
import os

@app.get('/')
def read_root():
    if os.path.exists('index.html'):
        return FileResponse('index.html')
    return {'message': 'Index not found'}

app.mount('/', StaticFiles(directory='.', html=True), name='static')