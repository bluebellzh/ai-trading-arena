#!/bin/bash
# Smart git commit command that analyzes changes and suggests commit messages

set -e

# Check if there are changes to commit
if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "📊 Analyzing changes..."
    
    # Get list of modified files
    MODIFIED_FILES=$(git diff --name-only && git diff --cached --name-only | sort -u)
    
    # Count changes
    ADDITIONS=$(git diff --stat | tail -1 | awk '{print $4}')
    DELETIONS=$(git diff --stat | tail -1 | awk '{print $6}')
    
    echo "📝 Modified files:"
    echo "$MODIFIED_FILES" | sed 's/^/  - /'
    echo ""
    echo "📈 Changes: +${ADDITIONS:-0} -${DELETIONS:-0}"
    echo ""
    
    # Analyze file types
    if echo "$MODIFIED_FILES" | grep -q "\.md$"; then
        SUGGESTION="docs: update documentation"
    elif echo "$MODIFIED_FILES" | grep -q "test"; then
        SUGGESTION="test: update tests"
    elif echo "$MODIFIED_FILES" | grep -q "\.json$\|\.yaml$\|\.yml$"; then
        SUGGESTION="chore: update configuration"
    else
        SUGGESTION="feat: update implementation"
    fi
    
    echo "💡 Suggested commit type: $SUGGESTION"
    echo ""
    echo "Usage: git add . && git commit -m \"your message\""
else
    echo "✅ No changes to commit"
fi