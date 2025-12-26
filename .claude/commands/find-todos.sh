#!/bin/bash
# Find and organize TODO/FIXME comments in the codebase

echo "🔍 Searching for TODOs and FIXMEs..."
echo "===================================="
echo ""

# Define colors for output
RED='\033[0;31m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Search for different TODO patterns
TODO_COUNT=0
FIXME_COUNT=0
HACK_COUNT=0

# Find TODOs
echo -e "${YELLOW}📌 TODO items:${NC}"
while IFS= read -r line; do
    echo "  $line"
    ((TODO_COUNT++))
done < <(grep -rn "TODO\|todo" . --include="*.js" --include="*.ts" --include="*.jsx" --include="*.tsx" \
    --include="*.py" --include="*.go" --include="*.rs" --include="*.java" \
    --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=dist --exclude-dir=build 2>/dev/null | \
    grep -v "Binary file" | head -20)

[ $TODO_COUNT -gt 20 ] && echo "  ... and $((TODO_COUNT - 20)) more"
echo ""

# Find FIXMEs
echo -e "${RED}⚠️  FIXME items:${NC}"
while IFS= read -r line; do
    echo "  $line"
    ((FIXME_COUNT++))
done < <(grep -rn "FIXME\|fixme" . --include="*.js" --include="*.ts" --include="*.jsx" --include="*.tsx" \
    --include="*.py" --include="*.go" --include="*.rs" --include="*.java" \
    --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=dist --exclude-dir=build 2>/dev/null | \
    grep -v "Binary file" | head -10)

[ $FIXME_COUNT -gt 10 ] && echo "  ... and $((FIXME_COUNT - 10)) more"
echo ""

# Find HACKs
echo -e "${BLUE}🔧 HACK items:${NC}"
while IFS= read -r line; do
    echo "  $line"
    ((HACK_COUNT++))
done < <(grep -rn "HACK\|hack" . --include="*.js" --include="*.ts" --include="*.jsx" --include="*.tsx" \
    --include="*.py" --include="*.go" --include="*.rs" --include="*.java" \
    --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=dist --exclude-dir=build 2>/dev/null | \
    grep -v "Binary file" | head -5)

[ $HACK_COUNT -gt 5 ] && echo "  ... and $((HACK_COUNT - 5)) more"
echo ""

# Summary
echo "📊 Summary:"
echo "  Total TODOs: $TODO_COUNT"
echo "  Total FIXMEs: $FIXME_COUNT"
echo "  Total HACKs: $HACK_COUNT"
echo "  ────────────────"
echo "  Total items: $((TODO_COUNT + FIXME_COUNT + HACK_COUNT))"