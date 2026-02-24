from pydantic import BaseModel, EmailStr
from typing import Optional, List

# --- User Schemas ---

class UserBase(BaseModel):
    name: str
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    username: str  # We'll support 'username' for OAuth2 compatibility or generic 'name'
    password: str

class UserOut(UserBase):
    id: int
    is_admin: bool

    class Config:
        from_attributes = True

# --- Token Schemas ---

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# --- Book Schemas ---

class BookBase(BaseModel):
    title: str
    author: str
    description: str
    published_year: Optional[int] = None
    genre: Optional[str] = None

class BookCreate(BookBase):
    pass

class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    description: Optional[str] = None
    published_year: Optional[int] = None
    genre: Optional[str] = None

class BookOut(BookBase):
    id: int

    class Config:
        from_attributes = True
