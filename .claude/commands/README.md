# Claude Code Custom Commands

This directory contains custom commands that extend Claude Code's functionality.

## Available Commands

### 🎯 git-smart-commit.sh
Analyzes your git changes and suggests appropriate commit messages based on file types and changes.
```bash
./.claude/commands/git-smart-commit.sh
```

### 📊 project-stats.sh
Displays comprehensive project statistics including file counts, lines of code, and project structure.
```bash
./.claude/commands/project-stats.sh
```

### 🔍 find-todos.sh
Searches for TODO, FIXME, and HACK comments throughout your codebase and provides a summary.
```bash
./.claude/commands/find-todos.sh
```

### 🚀 quick-server.sh
Auto-detects project type and launches the appropriate development server.
```bash
./.claude/commands/quick-server.sh
```

### 🔒 dependency-check.sh
Checks for outdated dependencies and security vulnerabilities across different package managers.
```bash
./.claude/commands/dependency-check.sh
```

## Installation

1. Make all commands executable:
   ```bash
   chmod +x .claude/commands/*.sh
   ```

2. (Optional) Add to PATH for easier access:
   ```bash
   export PATH="$PATH:$PWD/.claude/commands"
   ```

## Creating Your Own Commands

1. Create a new shell script in `.claude/commands/`
2. Make it executable: `chmod +x your-command.sh`
3. Add a descriptive header comment
4. Use exit codes appropriately:
   - 0: Success
   - 1: General error
   - 2: Misuse of command

### Command Template

```bash
#!/bin/bash
# Description of what your command does

set -e  # Exit on error

# Your command logic here
echo "Running custom command..."

# Exit with appropriate code
exit 0
```

## Integration with Claude Code

You can ask Claude to run these commands:
- "Run the project stats command"
- "Check for TODOs in the codebase"
- "Start the development server"
- "Check dependencies for updates"

## Best Practices

1. **Keep commands focused**: Each command should do one thing well
2. **Provide feedback**: Use echo statements to show progress
3. **Handle errors**: Check for required files/tools before using them
4. **Use colors**: Make output more readable with ANSI color codes
5. **Document usage**: Include help text or usage examples