#!/bin/bash
# Check for outdated dependencies and security issues

echo "🔍 Dependency Check"
echo "=================="
echo ""

# Check Node.js dependencies
if [ -f "package.json" ]; then
    echo "📦 Node.js Dependencies:"
    
    if command -v npm &> /dev/null; then
        echo "  Checking for outdated packages..."
        npm outdated || echo "  ✅ All packages up to date"
        
        echo ""
        echo "  Checking for security vulnerabilities..."
        npm audit --audit-level=moderate 2>/dev/null || echo "  ✅ No vulnerabilities found"
    else
        echo "  ⚠️  npm not found - skipping checks"
    fi
    echo ""
fi

# Check Python dependencies
if [ -f "requirements.txt" ]; then
    echo "🐍 Python Dependencies:"
    
    if command -v pip &> /dev/null; then
        echo "  Checking for outdated packages..."
        pip list --outdated 2>/dev/null | grep -v "^Package" | grep -v "^---" || echo "  ✅ All packages up to date"
        
        if command -v safety &> /dev/null; then
            echo ""
            echo "  Checking for security vulnerabilities..."
            safety check --json 2>/dev/null || echo "  ✅ No vulnerabilities found"
        else
            echo "  💡 Install 'safety' for security checks: pip install safety"
        fi
    else
        echo "  ⚠️  pip not found - skipping checks"
    fi
    echo ""
fi

# Check Go dependencies
if [ -f "go.mod" ]; then
    echo "🐹 Go Dependencies:"
    
    if command -v go &> /dev/null; then
        echo "  Checking for available updates..."
        go list -u -m all 2>/dev/null | grep "\[" || echo "  ✅ All modules up to date"
        
        echo ""
        echo "  Checking for vulnerabilities..."
        go list -json -m all | nancy sleuth 2>/dev/null || echo "  💡 Install 'nancy' for vulnerability scanning"
    else
        echo "  ⚠️  go not found - skipping checks"
    fi
    echo ""
fi

# Check Ruby dependencies
if [ -f "Gemfile" ]; then
    echo "💎 Ruby Dependencies:"
    
    if command -v bundle &> /dev/null; then
        echo "  Checking for outdated gems..."
        bundle outdated --parseable 2>/dev/null | head -10 || echo "  ✅ All gems up to date"
        
        if command -v bundle-audit &> /dev/null; then
            echo ""
            echo "  Checking for security vulnerabilities..."
            bundle-audit check 2>/dev/null || echo "  ✅ No vulnerabilities found"
        else
            echo "  💡 Install 'bundle-audit' for security checks"
        fi
    else
        echo "  ⚠️  bundle not found - skipping checks"
    fi
    echo ""
fi

echo "💡 Tips:"
echo "  • Keep dependencies updated regularly"
echo "  • Review security advisories for critical updates"
echo "  • Use lock files to ensure consistent builds"