from typing import Annotated, List
from fastapi import FastAPI, Depends, BackgroundTasks, HTTPException, status
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import User, Book
from app.schemas import UserCreate, UserOut, UserLogin, Token, BookCreate, BookOut, BookUpdate
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

# ----------------- SECURITY CONFIGURATION -----------------

# Password hashing context (using bcrypt)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme for Swagger UI "Authorize" button
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


# ------------------ UTILITY FUNCTIONS ------------------

def hash_password(password: str):
    """Hashes a plain-text password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password, hashed_password):
    """Verifies a plain-text password against a stored hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict):
    """Generates a JWT access token with an expiration time."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ------------------ FASTAPI INITIALIZATION ------------------

app = FastAPI(
    title="Library Management API",
    description="Refactored FastAPI backend with JWT Auth and Book management.",
    version="6.0.0"
)

# Create database tables automatically on startup
Base.metadata.create_all(bind=engine)


# ------------------ DEPENDENCIES ------------------

def get_db():
    """Dependency: Creates a new database session for each request and closes it after."""
    db = SessionLocal()  # Create session
    try:
        yield db          # Provide session to the route function
    finally:
        db.close()        # Always close the session after the request is finished


# Type alias for cleaner dependency injection in routes
db_dependency = Annotated[Session, Depends(get_db)]


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: db_dependency):
    """Dependency: Validates the JWT token and returns the current user object."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Decode the JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # Check if the user exists in the database
    user = db.query(User).filter(User.name == username).first()
    if user is None:
        raise credentials_exception
    return user


# ------------------ AUTH & USER ROUTES ------------------

@app.post("/signup", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def signup(user_in: UserCreate, background_tasks: BackgroundTasks, db: db_dependency):
    """Creates a new user account."""
    # Check if username or email is already taken
    db_user = db.query(User).filter((User.name == user_in.name) | (User.email == user_in.email)).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    # Hash the password and create the user object
    new_user = User(
        name=user_in.name,
        email=user_in.email,
        hashed_password=hash_password(user_in.password)
    )

    # Save to database
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Run a background task to print a welcome message
    background_tasks.add_task(print_welcome_message, new_user.name)
    return new_user


@app.post("/login", response_model=Token)
async def login(user_in: UserLogin, db: db_dependency):
    """Authenticates a user and returns a JWT access token."""
    user = db.query(User).filter(User.name == user_in.username).first()
    if not user or not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate the JWT
    access_token = create_access_token(data={"sub": user.name})
    return {"access_token": access_token, "token_type": "bearer"}


# Standard endpoint for Swagger UI OAuth2 password flow
@app.post("/token", response_model=Token)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: db_dependency
):
    """Swagger UI specific login endpoint."""
    return await login(UserLogin(username=form_data.username, password=form_data.password), db)


@app.get("/users/me", response_model=UserOut)
async def read_users_me(current_user: Annotated[User, Depends(get_current_user)]):
    """Returns the details of the currently logged-in user."""
    return current_user


@app.get("/users/", response_model=List[UserOut])
async def get_users(db: db_dependency, current_user: Annotated[User, Depends(get_current_user)]):
    """Fetch all users (Requires Authentication)."""
    return db.query(User).all()


# ------------------ BOOK ROUTES (Protected) ------------------

@app.get("/books/", response_model=List[BookOut])
async def get_books(db: db_dependency, current_user: Annotated[User, Depends(get_current_user)]):
    """Fetch all books from the library."""
    return db.query(Book).all()


@app.post("/books/", response_model=BookOut, status_code=status.HTTP_201_CREATED)
async def create_book(book_in: BookCreate, db: db_dependency, current_user: Annotated[User, Depends(get_current_user)]):
    """Add a new book to the library."""
    new_book = Book(**book_in.model_dump())
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return new_book


@app.get("/books/{book_id}", response_model=BookOut)
async def get_book(book_id: int, db: db_dependency, current_user: Annotated[User, Depends(get_current_user)]):
    """Retrieve details of a specific book by ID."""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@app.put("/books/{book_id}", response_model=BookOut)
async def update_book(book_id: int, book_in: BookUpdate, db: db_dependency, current_user: Annotated[User, Depends(get_current_user)]):
    """Update an existing book's information."""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Update only the fields provided in the request
    update_data = book_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(book, key, value)
    
    db.commit()
    db.refresh(book)
    return book


@app.delete("/books/{book_id}")
async def delete_book(book_id: int, db: db_dependency, current_user: Annotated[User, Depends(get_current_user)]):
    """Remove a book from the library."""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    db.delete(book)
    db.commit()
    return {"message": "Book deleted successfully"}


# ------------------ MISC & SYSTEM ROUTES ------------------

@app.get("/")
async def root():
    """
    Root endpoint to verify the API is online.
    If you see this, the server is accessible!
    """
    return {
        "status": "online",
        "message": "Library API is up and running in Docker!",
        "documentation": "/docs"
    }


async def print_welcome_message(name: str):
    """Background task: Simple console print when a user signs up."""
    print(f"DEBUG: Welcome to the library, {name}!")
