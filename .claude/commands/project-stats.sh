#!/bin/bash
# Display project statistics and insights

echo "📊 Project Statistics"
echo "===================="
echo ""

# Count files by type
echo "📁 File Distribution:"
find . -type f -name "*.js" -o -name "*.ts" -o -name "*.jsx" -o -name "*.tsx" \
    -o -name "*.py" -o -name "*.go" -o -name "*.rs" -o -name "*.java" \
    -o -name "*.cpp" -o -name "*.c" -o -name "*.h" 2>/dev/null | \
    grep -E '\.(js|ts|jsx|tsx|py|go|rs|java|cpp|c|h)$' | \
    sed 's/.*\.//' | sort | uniq -c | sort -rn | \
    awk '{printf "  %-10s %s files\n", "." $2 ":", $1}'

echo ""

# Count lines of code (excluding common directories)
echo "📏 Lines of Code:"
find . -type f \( -name "*.js" -o -name "*.ts" -o -name "*.jsx" -o -name "*.tsx" \
    -o -name "*.py" -o -name "*.go" -o -name "*.rs" -o -name "*.java" \
    -o -name "*.cpp" -o -name "*.c" -o -name "*.h" \) \
    -not -path "*/node_modules/*" \
    -not -path "*/.git/*" \
    -not -path "*/dist/*" \
    -not -path "*/build/*" \
    -not -path "*/vendor/*" 2>/dev/null | \
    xargs wc -l 2>/dev/null | tail -1 | \
    awk '{printf "  Total: %s lines\n", $1}'

echo ""

# Check for common files
echo "📋 Project Structure:"
[ -f "package.json" ] && echo "  ✓ Node.js project (package.json found)"
[ -f "requirements.txt" ] || [ -f "setup.py" ] && echo "  ✓ Python project"
[ -f "go.mod" ] && echo "  ✓ Go project (go.mod found)"
[ -f "Cargo.toml" ] && echo "  ✓ Rust project (Cargo.toml found)"
[ -f "Makefile" ] && echo "  ✓ Makefile present"
[ -f "Dockerfile" ] && echo "  ✓ Docker configuration found"
[ -d ".github/workflows" ] && echo "  ✓ GitHub Actions workflows"

echo ""

# Git statistics (if in a git repo)
if [ -d ".git" ]; then
    echo "📊 Git Statistics:"
    BRANCH=$(git branch --show-current 2>/dev/null || echo "unknown")
    COMMITS=$(git rev-list --count HEAD 2>/dev/null || echo "0")
    CONTRIBUTORS=$(git shortlog -sn 2>/dev/null | wc -l | tr -d ' ')
    
    echo "  Branch: $BRANCH"
    echo "  Total commits: $COMMITS"
    echo "  Contributors: $CONTRIBUTORS"
fi