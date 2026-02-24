# Use the official Python image with Python 3.12-slim as the base image
FROM python:3.12-slim

# Set the working directory inside the container to /code
WORKDIR /code

# Copy the requirements.txt file from the local directory to the /code directory in the container
COPY requirements.txt .

# Copy the .env file
COPY .env .

# Install the Python dependencies
RUN pip install --no-cache-dir --upgrade -r requirements.txt

# Copy the app directory to /code/app
COPY ./app ./app

# Set the command to run the application using uvicorn
# Running as a module 'app.main:app' from the parent directory allows absolute and relative imports to work correctly
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80"]