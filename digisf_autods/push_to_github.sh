#!/bin/bash
# DigiSF AutoDS - Push to GitHub Script
# Run this script to push the project to GitHub

echo "============================================================"
echo "Pushing DigiSF AutoDS to GitHub"
echo "============================================================"
echo ""

# Navigate to the project directory
cd "$(dirname "$0")"

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo "ERROR: Git is not installed. Please install Git first."
    exit 1
fi

# Initialize git if not already initialized
if [ ! -d ".git" ]; then
    echo "Initializing git repository..."
    git init
    git add -A
    git commit -m "Initial commit: DigiSF AutoDS - Autonomous Data Science Agent

Features:
- Multi-model LLM support (Qwen via Baseten, Mistral)
- Autonomous data science pipeline (EDA, ML, DL models)
- Retro mainframe web interface with FastAPI
- WebSocket real-time streaming
- RAG-powered chatbot with ChromaDB
- LLM Council for hypothesis generation
- MCP server support (Word documents, filesystem, etc.)
- File upload and dataset management
- Comprehensive analysis and reporting"
    echo ""
fi

# Add remote if not exists
if ! git remote -v | grep -q "origin"; then
    echo "Adding GitHub remote..."
    git remote add origin https://github.com/adhimiw/autods.git
fi

echo "Configuring git user..."
git config user.name "adhimiw"
git config user.email "adhithanraja6@gmail.com"

echo ""
echo "============================================================"
echo "READY TO PUSH TO GITHUB"
echo "============================================================"
echo ""
echo "The following changes will be pushed:"
echo "  Remote: https://github.com/adhimiw/autods.git"
echo "  Branch: master (or main)"
echo ""
echo "You will be prompted for your GitHub credentials."
echo "If you have 2FA enabled, use a Personal Access Token as password."
echo ""
echo "To avoid entering credentials each time:"
echo "  1. Generate a Personal Access Token at:"
echo "     https://github.com/settings/tokens"
echo "  2. Use the token as your password when prompted"
echo "  3. Or set up SSH keys"
echo ""
echo "============================================================"
echo ""

# Push to GitHub
git push -u origin master

if [ $? -eq 0 ]; then
    echo ""
    echo "============================================================"
    echo "✅ SUCCESS! Project pushed to GitHub!"
    echo "============================================================"
    echo ""
    echo "Your project is now available at:"
    echo "https://github.com/adhimiw/autods"
    echo ""
else
    echo ""
    echo "============================================================"
    echo "⚠️  Push failed. Check the error messages above."
    echo "============================================================"
fi
