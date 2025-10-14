from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import bcrypt
import jwt
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

security = HTTPBearer()

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Models
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: str
    name: str
    email: EmailStr
    phone: str
    created_at: datetime

class Service(BaseModel):
    id: str
    name: str
    description: str
    price: float
    duration: int  # in minutes
    category: str
    image: str  # base64 image

class BookingCreate(BaseModel):
    service_id: str
    user_id: str
    date: str
    time: str
    address: str
    notes: Optional[str] = ""

class Booking(BaseModel):
    id: str
    service_id: str
    user_id: str
    date: str
    time: str
    address: str
    notes: str
    status: str  # pending, confirmed, completed, cancelled
    created_at: datetime

# Helper functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str) -> str:
    expiration = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    token = jwt.encode(
        {'user_id': user_id, 'exp': expiration},
        SECRET_KEY,
        algorithm=ALGORITHM
    )
    return token

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get('user_id')
        if not user_id:
            raise HTTPException(status_code=401, detail='Invalid token')
        return user_id
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid token')

# Initialize default services
async def init_services():
    count = await db.services.count_documents({})
    if count == 0:
        services = [
            {
                'id': str(uuid.uuid4()),
                'name': 'Hair Styling',
                'description': 'Professional hair styling, cutting, and treatment',
                'price': 599.0,
                'duration': 60,
                'category': 'Hair',
                'image': ''
            },
            {
                'id': str(uuid.uuid4()),
                'name': 'Bridal Makeup',
                'description': 'Complete bridal makeup with hair styling',
                'price': 2999.0,
                'duration': 120,
                'category': 'Makeup',
                'image': ''
            },
            {
                'id': str(uuid.uuid4()),
                'name': 'Manicure & Pedicure',
                'description': 'Complete nail care with spa treatment',
                'price': 799.0,
                'duration': 90,
                'category': 'Nails',
                'image': ''
            },
            {
                'id': str(uuid.uuid4()),
                'name': 'Facial Treatment',
                'description': 'Deep cleansing facial with massage',
                'price': 1299.0,
                'duration': 75,
                'category': 'Facial',
                'image': ''
            },
            {
                'id': str(uuid.uuid4()),
                'name': 'Body Spa',
                'description': 'Relaxing full body massage and spa',
                'price': 1999.0,
                'duration': 90,
                'category': 'Spa',
                'image': ''
            },
            {
                'id': str(uuid.uuid4()),
                'name': 'Party Makeup',
                'description': 'Glamorous makeup for parties and events',
                'price': 1499.0,
                'duration': 60,
                'category': 'Makeup',
                'image': ''
            }
        ]
        await db.services.insert_many(services)

@app.on_event('startup')
async def startup_event():
    await init_services()

# Routes
@api_router.get("/")
async def root():
    return {"message": "Yes Madam App API"}

# Auth routes
@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({'email': user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail='Email already registered')
    
    # Create user
    user_id = str(uuid.uuid4())
    user = {
        'id': user_id,
        'name': user_data.name,
        'email': user_data.email,
        'phone': user_data.phone,
        'password': hash_password(user_data.password),
        'created_at': datetime.utcnow()
    }
    
    await db.users.insert_one(user)
    
    token = create_token(user_id)
    
    return {
        'token': token,
        'user': {
            'id': user_id,
            'name': user_data.name,
            'email': user_data.email,
            'phone': user_data.phone
        }
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({'email': credentials.email})
    if not user or not verify_password(credentials.password, user['password']):
        raise HTTPException(status_code=401, detail='Invalid email or password')
    
    token = create_token(user['id'])
    
    return {
        'token': token,
        'user': {
            'id': user['id'],
            'name': user['name'],
            'email': user['email'],
            'phone': user['phone']
        }
    }

# Services routes
@api_router.get("/services", response_model=List[Service])
async def get_services():
    services = await db.services.find().to_list(100)
    return [Service(**service) for service in services]

@api_router.get("/services/{service_id}", response_model=Service)
async def get_service(service_id: str):
    service = await db.services.find_one({'id': service_id})
    if not service:
        raise HTTPException(status_code=404, detail='Service not found')
    return Service(**service)

# Booking routes
@api_router.post("/bookings")
async def create_booking(booking_data: BookingCreate, user_id: str = Depends(get_current_user)):
    booking_id = str(uuid.uuid4())
    booking = {
        'id': booking_id,
        'service_id': booking_data.service_id,
        'user_id': user_id,
        'date': booking_data.date,
        'time': booking_data.time,
        'address': booking_data.address,
        'notes': booking_data.notes,
        'status': 'pending',
        'created_at': datetime.utcnow()
    }
    
    await db.bookings.insert_one(booking)
    
    return {'id': booking_id, 'message': 'Booking created successfully', 'status': 'pending'}

@api_router.get("/bookings")
async def get_user_bookings(user_id: str = Depends(get_current_user)):
    bookings = await db.bookings.find({'user_id': user_id}).sort('created_at', -1).to_list(100)
    
    # Fetch service details for each booking
    result = []
    for booking in bookings:
        service = await db.services.find_one({'id': booking['service_id']})
        result.append({
            'id': booking['id'],
            'service': Service(**service) if service else None,
            'date': booking['date'],
            'time': booking['time'],
            'address': booking['address'],
            'notes': booking['notes'],
            'status': booking['status'],
            'created_at': booking['created_at']
        })
    
    return result

@api_router.get("/user/profile")
async def get_profile(user_id: str = Depends(get_current_user)):
    user = await db.users.find_one({'id': user_id})
    if not user:
        raise HTTPException(status_code=404, detail='User not found')
    
    return {
        'id': user['id'],
        'name': user['name'],
        'email': user['email'],
        'phone': user['phone'],
        'created_at': user['created_at']
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()