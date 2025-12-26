#!/bin/bash
# Quick development server launcher with auto-detection

echo "🚀 Quick Server Launcher"
echo "======================="
echo ""

# Function to check if port is in use
check_port() {
    lsof -i :$1 >/dev/null 2>&1
}

# Default port
PORT=3000

# Check for package.json (Node.js project)
if [ -f "package.json" ]; then
    echo "📦 Node.js project detected"
    
    # Check for common dev scripts
    if grep -q "\"dev\":" package.json; then
        echo "▶️  Running: npm run dev"
        npm run dev
    elif grep -q "\"start\":" package.json; then
        echo "▶️  Running: npm start"
        npm start
    elif grep -q "\"serve\":" package.json; then
        echo "▶️  Running: npm run serve"
        npm run serve
    else
        echo "❌ No dev script found in package.json"
        echo "💡 Add a 'dev' or 'start' script to package.json"
    fi

# Check for Python project
elif [ -f "requirements.txt" ] || [ -f "setup.py" ] || [ -f "pyproject.toml" ]; then
    echo "🐍 Python project detected"
    
    if [ -f "manage.py" ]; then
        echo "▶️  Django project - running: python manage.py runserver"
        python manage.py runserver
    elif [ -f "app.py" ] || [ -f "main.py" ]; then
        if grep -q "flask" requirements.txt 2>/dev/null; then
            echo "▶️  Flask project detected"
            FLASK_APP=${FLASK_APP:-app.py}
            flask run --debug
        elif grep -q "fastapi" requirements.txt 2>/dev/null; then
            echo "▶️  FastAPI project detected"
            uvicorn main:app --reload
        else
            echo "▶️  Starting Python HTTP server on port $PORT"
            python -m http.server $PORT
        fi
    else
        echo "▶️  Starting Python HTTP server on port $PORT"
        python -m http.server $PORT
    fi

# Check for Go project
elif [ -f "go.mod" ]; then
    echo "🐹 Go project detected"
    
    if [ -f "main.go" ]; then
        echo "▶️  Running: go run main.go"
        go run main.go
    else
        echo "❌ No main.go file found"
    fi

# Check for static files
elif [ -f "index.html" ]; then
    echo "📄 Static HTML project detected"
    
    # Check which server is available
    if command -v python3 &> /dev/null; then
        echo "▶️  Starting Python HTTP server on port $PORT"
        python3 -m http.server $PORT
    elif command -v python &> /dev/null; then
        echo "▶️  Starting Python HTTP server on port $PORT"
        python -m SimpleHTTPServer $PORT
    elif command -v npx &> /dev/null; then
        echo "▶️  Starting http-server on port $PORT"
        npx http-server -p $PORT
    else
        echo "❌ No suitable static server found"
        echo "💡 Install Python or Node.js to serve static files"
    fi

else
    echo "❓ No recognized project type found"
    echo ""
    echo "Supported project types:"
    echo "  • Node.js (package.json)"
    echo "  • Python (requirements.txt, setup.py)"
    echo "  • Go (go.mod)"
    echo "  • Static HTML (index.html)"
fi