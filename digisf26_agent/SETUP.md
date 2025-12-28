# Setup Guide for DIGISF'26 Data Intelligence Agent

This guide provides detailed instructions for setting up the proof of concept system for the DIGISF'26 conference demonstration.

## System Requirements

### Hardware Requirements
- CPU: 4 cores minimum (8 cores recommended)
- RAM: 8GB minimum (16GB recommended)
- Storage: 2GB free space

### Software Requirements
- Python 3.11 or higher
- Node.js 18 or higher
- Git
- Web browser (Chrome/Firefox/Edge)

## Step 1: System Preparation

### Update Package Lists

```bash
# For Ubuntu/Debian
sudo apt update && sudo apt upgrade -y

# For macOS
brew update && brew upgrade

# For Windows
# Use Windows Terminal or Command Prompt as Administrator
```

### Install Python 3.11

```bash
# Ubuntu/Debian
sudo apt install python3.11 python3.11-venv python3.11-dev -y

# macOS
brew install python@3.11

# Windows
# Download from https://www.python.org/downloads/
```

### Install Node.js 18

```bash
# Using nvm (recommended)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash
source ~/.bashrc
nvm install 18
nvm use 18

# Or download from https://nodejs.org/
```

## Step 2: Project Setup

### Clone the Repository

```bash
git clone <repository-url>
cd digisf26_agent
```

### Create Python Virtual Environment

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip
```

### Install Backend Dependencies

```bash
pip install -r requirements.txt
```

### Install Frontend Dependencies

```bash
cd ../frontend
npm install
```

## Step 3: Environment Configuration

### Create Environment File

```bash
cd backend
cp .env.example .env
```

### Configure Environment Variables

Edit the `.env` file:

```env
# Mistral API Configuration
MISTRAL_API_KEY=your-api-key-here

# Get your API key from: https://console.mistral.ai/

# Server Configuration
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0

# Database Configuration (SQLite for demo)
DATABASE_URL=sqlite:///db.sqlite3

# ChromaDB Configuration
CHROMA_PERSIST_DIR=./chroma_db

# File Storage Configuration
UPLOAD_DIR=./storage/uploads
```

### Get Your Mistral API Key

1. Visit [Mistral Console](https://console.mistral.ai)
2. Sign in or create an account
3. Navigate to API Keys section
4. Create a new API key
5. Copy the key to your `.env` file

## Step 4: Database Setup

### Initialize Django Database

```bash
cd backend
python manage.py migrate
```

### Create Superuser (Optional)

```bash
python manage.py createsuperuser
# Follow prompts to create admin user
```

## Step 5: ChromaDB Setup

### Create Storage Directories

```bash
mkdir -p ./chroma_db
mkdir -p ./storage/uploads
```

### Verify ChromaDB Installation

```bash
python -c "import chromadb; print(chromadb.__version__)"
```

## Step 6: Running the Application

### Terminal 1: Start Backend Server

```bash
cd backend
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

Expected output:
```
Watching for file changes with StatReloader
December 29, 2025 - INFO - Starting development server at http://0.0.0.0:8000/
```

### Terminal 2: Start Frontend Development Server

```bash
cd frontend
npm run dev
```

Expected output:
```
  VITE v5.0.0  ready in 300 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
```

## Step 7: Verify Installation

### Health Check

```bash
curl http://localhost:8000/api/health/
```

Expected response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2025-12-29T..."
}
```

### Access the Application

1. Open your web browser
2. Navigate to http://localhost:5173
3. You should see the login page
4. Enter your Mistral API key
5. Click "Start Session"

## Step 8: Testing the System

### Test 1: Document Upload

1. Click on "Data" tab
2. Click the upload area
3. Select a CSV file
4. Click "Upload & Index"
5. Verify the document appears in the list

### Test 2: Chat Interaction

1. Click on "Chat" tab
2. Type: "What data have I uploaded?"
3. Press Enter or click Send
4. Wait for the response

### Test 3: Token Visualization

1. After a few interactions, click "Tokens" tab
2. Verify token statistics are displayed
3. Check cost breakdown

## Common Issues and Solutions

### Issue 1: Port Already in Use

```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill <PID>

# Or use a different port
python manage.py runserver 0.0.0.0:8001
```

### Issue 2: Python Version Not Found

```bash
# Check Python version
python3.11 --version

# Create virtual environment with specific Python
python3.11 -m venv venv
```

### Issue 3: npm install Fails

```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Issue 4: Mistral API Key Invalid

```bash
# Verify your API key
curl -H "Authorization: Bearer YOUR_API_KEY" \
  https://api.mistral.ai/v1/models
```

### Issue 5: ChromaDB Connection Error

```bash
# Check ChromaDB is installed
pip show chromadb

# Reinstall if needed
pip install --upgrade chromadb

# Clear ChromaDB directory
rm -rf ./chroma_db
mkdir ./chroma_db
```

## Production Deployment Considerations

### For Conference Demo

1. **Use a reverse proxy** (nginx/Apache)
2. **Enable HTTPS** with SSL certificates
3. **Set DEBUG=False** in production
4. **Use a production database** (PostgreSQL)
5. **Set up proper logging**

### Example Nginx Configuration

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /ws/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Development Tips

### Enable Debug Logging

```python
# In backend/settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        '': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}
```

### Hot Reload

Both Django and Vite support hot reload:
- Django: Automatic on file changes
- Vite: Automatic on React component changes

### Database Console

```bash
cd backend
python manage.py dbshell
```

## Security Checklist for Demo

- [ ] API keys stored in `.env` (not committed to git)
- [ ] `.env` added to `.gitignore`
- [ ] DEBUG mode disabled for production
- [ ] CORS configured for specific origins
- [ ] File upload size limits set
- [ ] Rate limiting enabled

## Support

For issues during setup:
1. Check the logs in backend terminal
2. Verify all prerequisites are installed
3. Ensure ports 8000 and 5173 are available
4. Check your Mistral API key is valid

## Quick Reference Commands

```bash
# Setup
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate

# Run backend
cd backend
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000

# Run frontend
cd frontend
npm run dev

# Health check
curl http://localhost:8000/api/health/

# Create session
curl -X POST http://localhost:8000/api/session/ \
  -H "Content-Type: application/json" \
  -d '{"api_key": "your-key"}'
```

---

For questions or issues, refer to the main README or contact the development team.
