# Clean Start Script for FastAPI Docker

# 1. Stop and remove existing containers with the same name
docker stop fastapi-app-container 2>$null
docker rm fastapi-app-container 2>$null

# 2. Build the image fresh (to pick up code changes)
docker build -t fastapi-app .

# 3. Run the container on port 8000
docker run -d -p 8000:80 --name fastapi-app-container fastapi-app

Write-Host "------------------------------------------------"
Write-Host "Container started on http://localhost:8000"
Write-Host "Try visiting: http://localhost:8000/"
Write-Host "Try visiting: http://localhost:8000/docs"
Write-Host "------------------------------------------------"
Write-Host "To see logs, run: docker logs -f fastapi-app-container"
