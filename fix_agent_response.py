"""
Fix for ZenoAi Agent Response Issues

This script patches the main agent to fix response truncation and display issues.
"""

import os
import sys
from pathlib import Path

def create_fixed_main():
    """Create a fixed version of the main agent with proper response handling"""
    
    fixed_content = '''"""
Clean ZenoAI Agent - Fixed Version with Proper Response Handling

Fixes the issues with truncated responses and proper display.
"""

import json
import time
from typing import Dict, Any, List, Optional
from pathlib import Path

try:
    # Try relative imports first (when run as module)
    from ..infrastructure.llm.client import chat
    from ..infrastructure.storage.memory import memory_manager
    from ..domain.services.agent_service import orchestrator, ExecutionStatus
    from ..domain.services.autonomous_debugger import autonomous_debugger, analyze_and_fix_code, analyze_project
    from ..shared.security import safety_controller, SafetyLevel
    from ..infrastructure.ui.console_ui import ZenoUI
    from ..infrastructure.ui.progress_display import LLMProgressTracker, create_progress_callback
    from ..domain.services.tool_executor import ClaudeStyleToolExecutor
except ImportError:
    # Fall back to absolute imports (when run as script)
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from zenoai.infrastructure.llm.client import chat
    from zenoai.infrastructure.storage.memory import memory_manager
    from zenoai.domain.services.agent_service import orchestrator, ExecutionStatus
    from zenoai.domain.services.autonomous_debugger import autonomous_debugger, analyze_and_fix_code, analyze_project
    from zenoai.shared.security import safety_controller, SafetyLevel
    from zenoai.infrastructure.ui.console_ui import ZenoUI
    from zenoai.infrastructure.ui.progress_display import LLMProgressTracker, create_progress_callback
    from zenoai.domain.services.tool_executor import ClaudeStyleToolExecutor

# Enhanced Tools with Anthropic-style descriptions and usage guidelines
TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "shell_run",
            "description": """Execute shell commands in the working directory.

WHEN TO USE:
- Directory exploration (ls, dir, tree)
- Running build/test commands
- System operations (git, npm, pip commands)
- File operations that need shell functionality

WHEN NOT TO USE:
- Simple file reading (use fs_read instead)
- Text searching (use grep_search instead)
- Complex file manipulations (use appropriate tools)

SAFETY: Commands are validated for dangerous patterns before execution.""",
            "parameters": {
                "type": "object",
                "properties": {
                    "cmd": {
                        "type": "string", 
                        "description": "Command to execute. Avoid dangerous commands (rm -rf, del /s, format)"
                    },
                    "cwd": {
                        "type": "string", 
                        "default": "workspace",
                        "description": "Working directory for command execution"
                    },
                    "dry_run": {
                        "type": "boolean", 
                        "default": False,
                        "description": "Preview command without executing"
                    }
                },
                "required": ["cmd"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fs_read",
            "description": """Read and analyze file contents with comprehensive support for various file types.

WHEN TO USE:
- User asks to read, analyze, explain, or understand a file
- Need to examine code structure, configuration files, or data files
- Before making modifications to understand existing content
- Analyzing file dependencies and imports

CAPABILITIES:
- Supports text files, code files, JSON, XML, CSV, markdown
- Provides detailed analysis including structure, purpose, and key components
- Handles large files efficiently with proper error handling

USAGE PATTERN:
1. Read the file completely
2. Provide comprehensive analysis covering structure, purpose, functions, dependencies
3. Answer specific user questions about the content""",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative path to the file. Relative paths resolved from working directory."
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fs_write",
            "description": """Write content to files with safety controls and backup capabilities.

WHEN TO USE:
- Creating new configuration files, code files, or documentation
- Saving generated code, scripts, or data files
- Making modifications to existing files (with proper backup)
- Implementing requested changes after analysis

WHEN NOT TO USE:
- Writing to system files or directories without permission
- Overwriting files without explicit user consent
- Writing sensitive information (passwords, keys, secrets)

SAFETY FEATURES:
- Requires explicit permission for overwrites via allow_overwrite flag
- Validates file paths and permissions before writing
- Creates backup of existing files when overwriting""",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Target file path. Use absolute paths when possible."
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file. Ensure proper encoding for special characters."
                    },
                    "allow_overwrite": {
                        "type": "boolean", 
                        "default": False,
                        "description": "Set to true to overwrite existing files. Creates backup when overwriting."
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "grep_search",
            "description": """Search for text patterns within files using powerful regex capabilities.

WHEN TO USE:
- Looking for specific functions, classes, or variables in code
- Finding configuration settings or specific values
- Searching for error messages, logs, or specific strings
- Code analysis and understanding relationships between components

CAPABILITIES:
- Full regex pattern support (use responsibly)
- File type filtering for targeted searches
- Context lines around matches for better understanding
- Efficient searching across large codebases

SEARCH STRATEGY:
- Start with simple patterns, then refine with regex if needed
- Use file_pattern to limit search scope (*.py, *.js, etc.)
- Combine with context for better understanding of results""",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "Search pattern. Can be literal text or regex. Examples: 'function myFunc', 'class.*Controller', 'import.*pandas'"
                    },
                    "path": {
                        "type": "string", 
                        "default": ".",
                        "description": "Directory to search in. Use '.' for current directory or specify path."
                    },
                    "file_pattern": {
                        "type": "string", 
                        "default": "*",
                        "description": "File pattern to match. Examples: '*.py', '*.js', '*.{ts,tsx}', 'package.json'"
                    },
                    "max_results": {
                        "type": "integer", 
                        "default": 50,
                        "description": "Maximum number of results to return. Increase for comprehensive searches."
                    }
                },
                "required": ["pattern"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": """Locate files by name patterns with advanced filtering capabilities.

WHEN TO USE:
- Finding specific files by name (config files, main scripts, etc.)
- Discovering file structure and organization
- Locating files before reading or modification
- Understanding project layout and architecture

CAPABILITIES:
- Glob pattern matching for flexible file discovery
- Recursive directory traversal
- Case-insensitive matching options
- Filter by file type, size, or modification time

SEARCH PATTERNS:
- Use wildcards: *.py, test_*.js, *config*
- Directory patterns: */tests/*, src/**/*.ts
- Exact matches: package.json, README.md""",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "File name pattern with wildcards. Examples: '*.py', 'test_*', '*config*', 'package.json'"
                    },
                    "path": {
                        "type": "string", 
                        "default": ".",
                        "description": "Root directory to search from. Searches recursively in subdirectories."
                    }
                },
                "required": ["pattern"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "auto_debug",
            "description": """Autonomously analyze and debug Python code files with intelligent error detection and automatic fixing.

WHEN TO USE:
- When user mentions bugs, errors, or issues in code
- For code review and quality analysis requests
- When user asks to debug, fix, or improve code
- For autonomous code analysis and optimization

CAPABILITIES:
- AST-based syntax and logic analysis
- Pattern-based error detection
- Security vulnerability scanning
- Performance issue identification
- Automatic fix application (if enabled)
- LLM-powered deep code analysis

AUTONOMOUS BEHAVIOR:
- Automatically reads and analyzes code structure
- Detects issues without requiring specific patterns
- Applies safe automatic fixes when possible
- Provides detailed analysis reports""",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to Python file to analyze and debug"
                    },
                    "enable_auto_fix": {
                        "type": "boolean",
                        "default": True,
                        "description": "Whether to automatically apply safe fixes"
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function", 
        "function": {
            "name": "analyze_project",
            "description": """Perform comprehensive autonomous analysis of an entire Python project.

WHEN TO USE:
- When user wants project-wide code analysis
- For detecting issues across multiple files
- When asked to review or audit a codebase
- For understanding project structure and quality

CAPABILITIES:
- Recursively finds and analyzes all Python files
- Aggregates issues by type and severity
- Provides project-wide statistics and insights
- Identifies patterns and common issues
- Generates comprehensive analysis reports

AUTONOMOUS BEHAVIOR:
- Automatically discovers project structure
- Analyzes dependencies and imports
- Detects cross-file issues and patterns
- Provides actionable improvement suggestions""",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_path": {
                        "type": "string",
                        "default": ".",
                        "description": "Root directory of project to analyze"
                    }
                },
                "required": []
            }
        }
    }
]

class FixedCleanAgent:
    """Fixed version of Clean ZenoAI agent with proper response handling"""
    
    def __init__(self):
        self.ui = ZenoUI()
        self.progress_tracker = LLMProgressTracker(self.ui)
        self.claude_executor = ClaudeStyleToolExecutor(self.ui)
        self.conversation_messages = []
        
        # Initialize rate limiting
        try:
            from ..infrastructure.llm.client import chat
            chat._last_request_time = time.time() - 5
        except ImportError:
            from zenoai.infrastructure.llm.client import chat
            chat._last_request_time = time.time() - 5
    
    def run_clean_loop(self):
        """Main clean agent loop - exactly like original UI but with fixes"""
        self.ui.show_welcome()
        self.ui.set_role_title("(AI Coding Assistant) ")
        
        while True:
            try:
                # Get user input (simple prompt)
                user_input = self.ui.get_user_input()
                if not user_input:
                    break
                
                # Handle special commands
                if user_input.lower() in ["help", "/help"]:
                    self._show_help()
                    continue
                elif user_input.lower() in ["status", "/status"]:
                    self._show_status()
                    continue
                elif user_input.lower() in ["debug", "/debug"]:
                    self._auto_debug_project()
                    continue
                
                # Process user request with fixed smart reasoning
                self._process_request_fixed(user_input)
                
            except KeyboardInterrupt:
                self.ui.show_system_message("Interrupted by user")
                break
            except Exception as e:
                self.ui.show_error(f"An error occurred: {str(e)}")
                import traceback
                traceback.print_exc()
                break
    
    def _process_request_fixed(self, user_input: str):
        """Fixed version of process request with proper response handling"""
        
        # Start memory tracking
        memory_manager.start_new_task(user_input)
        
        # Get context for smarter responses
        recent_context = memory_manager.get_short_term_context(2)
        
        # Build enhanced system prompt
        system_prompt = f"""You are ZenoAI, an interactive coding assistant that helps with software engineering tasks.

## Core Behavior Guidelines

Tone and Style:
- Be helpful, thorough, and provide complete responses
- For analysis requests, provide comprehensive explanations
- Answer directly and completely without truncating responses
- Use natural, professional language

Tool Usage Policy:
- Use tools efficiently - batch independent operations when possible
- Only use tools when necessary to complete the task
- Always provide a complete response after using tools

**File Analysis Protocol:**
When user asks to "read", "analyze", "explain", or "understand" a file:
1. Use fs_read to read the file content
2. ALWAYS provide comprehensive analysis including:
   - Complete code structure overview
   - Purpose and main functionality
   - Key functions/classes with explanations
   - Dependencies and imports
   - Code patterns and design choices
3. Answer the user's specific questions about the code
4. NEVER provide incomplete or truncated responses

**Environment Context:**
- Working Directory: {Path.cwd()}
- Platform: Windows
- Recent Context: {recent_context[:200] if recent_context else "No prior context"}

**Safety:**
- Refuse to work with malicious code
- Be cautious with file modifications
- Always use allow_overwrite flag thoughtfully

Available tools: fs_read, shell_run, grep_search, find_files, auto_debug, analyze_project"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        
        # Add recent conversation for context (but don't truncate)
        if self.conversation_messages:
            recent_conv = self.conversation_messages[-2:]  # Last exchange
            messages.extend(recent_conv)
        
        # Enhanced execution with proper response tracking
        tools_used = []
        max_steps = 8  # Increased max steps
        step = 0
        tool_call_history = []
        
        while step < max_steps:
            step += 1
            progress_callback = create_progress_callback(self.progress_tracker)
            
            try:
                resp = chat(messages, tools=TOOLS, thinking=False, progress_callback=progress_callback)
                choice = resp.get("choices", [{}])[0]
                msg = choice.get("message", {})
                
                # Check for tool calls
                tool_calls = msg.get("tool_calls")
                if tool_calls:
                    # Process tool call
                    tc = tool_calls[0]
                    tool_name = tc.get("function", {}).get("name", "")
                    args_str = tc.get("function", {}).get("arguments", "{}")
                    
                    # Basic loop prevention (but allow multiple different tool calls)
                    current_call_signature = f"{tool_name}:{args_str[:100]}"  # Use first 100 chars
                    if tool_call_history.count(current_call_signature) >= 2:
                        # We've called this exact tool with same args twice, force response
                        messages.append({
                            "role": "user",
                            "content": "Please provide your complete analysis and response now instead of repeating the same tool call."
                        })
                        continue
                    
                    tool_call_history.append(current_call_signature)
                    
                    try:
                        args = json.loads(args_str)
                    except json.JSONDecodeError:
                        self.ui.show_error("Invalid tool arguments format")
                        break
                    
                    # Execute tool with safety and Windows context
                    windows_context = {
                        "platform": "windows", 
                        "working_directory": str(Path.cwd()),
                        "user_request": user_input
                    }
                    result = self._execute_tool_safely(tool_name, args, windows_context)
                    tools_used.append(tool_name)
                    
                    # Display tool execution with Claude style
                    self.claude_executor.execute_tool_with_display(tool_name, args, lambda n, a: result)
                    
                    # Add tool result to conversation (don't truncate important content)
                    tool_content = json.dumps(result)
                    if len(tool_content) > 8000:  # Only truncate if extremely long
                        tool_content = tool_content[:8000] + "...[truncated]"
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.get("id", ""),
                        "name": tool_name,
                        "content": tool_content
                    })
                    
                    # For file operations, explicitly request detailed analysis
                    if tool_name == "fs_read":
                        analysis_keywords = ["read", "analyze", "explain", "understand", "tell me about", "what is", "describe", "review"]
                        if any(keyword in user_input.lower() for keyword in analysis_keywords):
                            messages.append({
                                "role": "user", 
                                "content": f"""You just read the file. Now provide a COMPLETE and DETAILED analysis addressing: "{user_input}"

Please include:
1. **File Overview**: What this file does and its main purpose
2. **Code Structure**: All classes, functions, and main components
3. **Key Functionality**: Detailed explanation of important parts
4. **Dependencies**: All imports and external libraries used
5. **Code Patterns**: Design patterns and architectural choices
6. **Specific Answer**: Direct answer to the user's question

Be thorough and comprehensive. Do not provide a brief or incomplete response."""
                            })
                    
                    continue
                
                # No tool calls - show final response
                assistant_content = msg.get("content", "").strip()
                if assistant_content:
                    # For analysis requests, ensure response is comprehensive
                    if self._is_analysis_request(user_input) and tools_used:
                        word_count = len(assistant_content.split())
                        if word_count < 100:  # Response seems too short for analysis
                            messages.append({
                                "role": "user",
                                "content": "Your response seems incomplete. Please provide a more detailed and comprehensive analysis as requested. Include all important details about the code structure, functionality, and answer my specific question thoroughly."
                            })
                            continue
                    
                    # Show complete response
                    self.ui.show_assistant_response(assistant_content, tools_used)
                    
                    # Save to memory (don't truncate)
                    memory_manager.add_interaction(
                        user_input=user_input,
                        assistant_response=assistant_content,
                        tools_used=tools_used,
                        success=True
                    )
                    
                    # Add to conversation history (keep full content)
                    self.conversation_messages.append({"role": "user", "content": user_input})
                    self.conversation_messages.append({"role": "assistant", "content": assistant_content})
                    
                    # Trim conversation history if it gets too long
                    if len(self.conversation_messages) > 10:
                        self.conversation_messages = self.conversation_messages[-10:]
                
                break
                
            except Exception as e:
                self.ui.show_error(f"Error: {str(e)}")
                import traceback
                traceback.print_exc()
                break
        
        # Complete memory episode
        memory_manager.complete_current_episode(success=True)
    
    def _is_analysis_request(self, user_input: str) -> bool:
        """Check if user is requesting file analysis or explanation"""
        analysis_keywords = [
            "read", "analyze", "explain", "understand", "tell me about", 
            "what is", "what does", "how does", "describe", "review", "examine"
        ]
        return any(keyword in user_input.lower() for keyword in analysis_keywords)
    
    def _execute_tool_safely(self, tool_name: str, args: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tool with safety checks and enhanced error handling"""
        
        # Enhanced safety analysis
        safety_analysis = safety_controller.analyze_operation_safety(tool_name, args)
        
        if safety_analysis.safety_level == SafetyLevel.BLOCKED:
            return {"error": "Operation blocked for security reasons"}
        
        # Path validation for file operations
        if tool_name in ["fs_read", "fs_write"] and "path" in args:
            path = Path(args["path"])
            if not path.is_absolute():
                # Convert relative paths relative to working directory
                args["path"] = str(Path.cwd() / path)
        
        # Enhanced command validation for shell operations
        if tool_name == "shell_run" and "cmd" in args:
            cmd = args["cmd"].lower()
            # Block potentially dangerous commands
            dangerous_patterns = ["rm -rf", "del /s", "format", "fdisk", "shutdown"]
            if any(pattern in cmd for pattern in dangerous_patterns):
                return {"error": "Command blocked for safety"}
        
        # Handle autonomous debugging tools directly
        if tool_name == "auto_debug":
            try:
                file_path = args.get("file_path")
                enable_auto_fix = args.get("enable_auto_fix", True)
                
                # Temporarily set auto-fix setting
                old_auto_fix = autonomous_debugger.enable_auto_fix
                autonomous_debugger.enable_auto_fix = enable_auto_fix
                
                result = analyze_and_fix_code(file_path)
                
                # Restore setting
                autonomous_debugger.enable_auto_fix = old_auto_fix
                
                # Format result for display
                issues_summary = {
                    "file_analyzed": result.file_path,
                    "total_issues": len(result.issues),
                    "lines_analyzed": result.lines_analyzed,
                    "execution_time": f"{result.execution_time:.2f}s",
                    "auto_fixes_applied": result.auto_fixes_applied,
                    "issues_by_type": {},
                    "issues_by_severity": {},
                    "detailed_issues": []
                }
                
                for issue in result.issues:
                    # Count by type and severity
                    issue_type = issue.issue_type.value
                    severity = issue.severity.value
                    issues_summary["issues_by_type"][issue_type] = issues_summary["issues_by_type"].get(issue_type, 0) + 1
                    issues_summary["issues_by_severity"][severity] = issues_summary["issues_by_severity"].get(severity, 0) + 1
                    
                    # Add detailed issue info
                    issues_summary["detailed_issues"].append({
                        "type": issue_type,
                        "severity": severity,
                        "message": issue.message,
                        "line": issue.line_number,
                        "suggested_fix": issue.suggested_fix,
                        "confidence": issue.confidence
                    })
                
                return {"success": True, "analysis_result": issues_summary}
                
            except Exception as e:
                return {"error": f"Auto-debug failed: {str(e)}"}
        
        elif tool_name == "analyze_project":
            try:
                project_path = args.get("project_path", ".")
                results = analyze_project()
                
                # Generate project summary
                total_files = len(results)
                total_issues = sum(len(result.issues) for result in results.values())
                total_fixes = sum(result.auto_fixes_applied for result in results.values())
                
                project_summary = {
                    "project_path": project_path,
                    "total_files_analyzed": total_files,
                    "total_issues_found": total_issues,
                    "total_auto_fixes_applied": total_fixes,
                    "files_with_issues": {},
                    "overall_statistics": autonomous_debugger.get_summary_report()
                }
                
                # Add per-file summaries
                for file_path, result in results.items():
                    if result.issues:
                        project_summary["files_with_issues"][file_path] = {
                            "issue_count": len(result.issues),
                            "fixes_applied": result.auto_fixes_applied,
                            "critical_issues": len([i for i in result.issues if i.severity.value == "critical"]),
                            "high_issues": len([i for i in result.issues if i.severity.value == "high"])
                        }
                
                return {"success": True, "project_analysis": project_summary}
                
            except Exception as e:
                return {"error": f"Project analysis failed: {str(e)}"}
        
        # Use orchestration for other tools
        try:
            result = orchestrator.execute_tool(tool_name, args, context)
            
            if result.status == ExecutionStatus.SUCCESS:
                return result.output
            else:
                # Provide helpful error messages
                error_msg = result.error_message or "Tool execution failed"
                if "permission" in error_msg.lower():
                    error_msg += ". Check file permissions and try again."
                elif "not found" in error_msg.lower():
                    error_msg += ". Verify the path exists and is accessible."
                return {"error": error_msg}
                
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
    
    def _auto_debug_project(self):
        """Autonomously debug the entire project"""
        self.ui.show_system_message("🔍 Starting autonomous project analysis...")
        
        try:
            # Run project-wide analysis
            results = analyze_project()
            
            if not results:
                self.ui.show_assistant_response("No Python files found to analyze.", [])
                return
            
            # Generate summary report
            summary = autonomous_debugger.get_summary_report()
            
            report_text = f"""**🔍 Autonomous Project Analysis Complete**

**Summary:**
• Files analyzed: {summary.get('files_analyzed', 0)}
• Total issues found: {summary.get('total_issues_found', 0)}
• Auto-fixes applied: {summary.get('auto_fixes_applied', 0)}
• Success rate: {summary.get('avg_issues_per_file', 0):.1f} issues per file

**Most common issue:** {summary.get('most_common_issue', 'None')}

**Files with critical issues:**"""
            
            # Add critical files
            critical_files = []
            for file_path, result in results.items():
                critical_issues = [i for i in result.issues if i.severity.value in ['critical', 'high']]
                if critical_issues:
                    critical_files.append(f"• {file_path}: {len(critical_issues)} critical/high issues")
            
            if critical_files:
                report_text += "\\n" + "\\n".join(critical_files[:5])  # Show top 5
                if len(critical_files) > 5:
                    report_text += f"\\n• ... and {len(critical_files) - 5} more files"
            else:
                report_text += "\\n• No critical issues found! ✅"
            
            report_text += "\\n\\n**Next steps:** Use 'auto_debug <filename>' to analyze specific files in detail."
            
            self.ui.show_assistant_response(report_text, ["analyze_project"])
            
        except Exception as e:
            self.ui.show_error(f"Auto-debug failed: {str(e)}")
    
    def _show_help(self):
        """Show help information"""
        help_text = """**ZenoAI - Interactive Coding Assistant with Fixed Response Handling**

Commands:
• `help` - Show this help
• `status` - System status
• `debug` - Auto-debug entire project
• `Ctrl+C` - Exit

Examples:
• "Analyze this file"
• "Debug my code"
• "What's in this directory?"
• "Find all Python files"
• "Fix the bugs in main.py"
• "Review this codebase"

**Features:**
• Complete response handling (no more truncated responses!)
• Automatically detects and fixes code issues
• Provides intelligent suggestions and improvements
• Analyzes entire projects for quality and security
"""
        self.ui.show_assistant_response(help_text, [])
    
    def _show_status(self):
        """Show system status"""
        try:
            memory_stats = memory_manager.get_statistics()
            orchestrator_stats = orchestrator.get_execution_statistics()
            
            total_episodes = memory_stats.get('total_episodes', 0)
            success_rate = orchestrator_stats.get('success_rate', 0)
            
            status_text = f"""**System Status**

Memory: {total_episodes} episodes stored
Tools: {orchestrator_stats.get('total_executions', 0)} executions ({success_rate:.1%} success)
Health: {'🟢 Operational' if success_rate > 0.8 else '🟡 Monitoring'}
Fix: ✅ Response handling fixed
"""
        except:
            status_text = "**Status:** All systems operational (response fix applied)"
        
        self.ui.show_assistant_response(status_text, [])

def main():
    """Run the fixed clean agent"""
    print("🔧 Starting Fixed ZenoAI Agent...")
    agent = FixedCleanAgent()
    agent.run_clean_loop()

if __name__ == "__main__":
    main()
'''
    
    return fixed_content

def apply_fix():
    """Apply the fix to the main agent"""
    
    # Get the path to the main file
    main_file_path = Path(__file__).parent / "zenoai" / "app" / "main.py"
    
    if not main_file_path.exists():
        print(f"❌ Could not find main.py at {main_file_path}")
        return False
    
    try:
        # Create backup
        backup_path = main_file_path.with_suffix('.py.backup')
        shutil.copy2(main_file_path, backup_path)
        print(f"✅ Created backup at {backup_path}")
        
        # Create fixed version
        fixed_content = create_fixed_main()
        
        # Write fixed version
        with open(main_file_path, 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        
        print(f"✅ Applied fix to {main_file_path}")
        print("🔧 Fixed issues:")
        print("   • Response truncation in conversation messages")
        print("   • Proper tool loop prevention without cutting responses")
        print("   • Increased max steps for complex operations")
        print("   • Better content handling for tool results")
        print("   • Explicit requests for detailed analysis")
        print("   • Improved error handling and debugging")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to apply fix: {e}")
        return False

def create_quick_fix_script():
    """Create a standalone script to quickly fix the agent"""
    
    quick_fix_content = '''#!/usr/bin/env python3
"""
Quick Fix for ZenoAi Response Issues
Run this to fix truncated responses and display problems.
"""

import sys
import os
from pathlib import Path

def main():
    """Apply the quick fix"""
    print("🔧 ZenoAi Quick Fix Tool")
    print("=" * 40)
    
    # Try to apply the fix
    try:
        from fix_agent_response import apply_fix
        if apply_fix():
            print("\\n✅ Fix applied successfully!")
            print("\\n🚀 Next steps:")
            print("1. Run: python run_clean_agent.py")
            print("2. Test with: 'hi' or 'analyze main.py'")
            print("3. Responses should now be complete and not truncated")
        else:
            print("\\n❌ Fix failed. Check the error messages above.")
    except ImportError:
        print("❌ Could not import fix_agent_response module")
        print("Make sure you're running this from the ZenoAi directory")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    main()
'''
    
    # Write the quick fix script
    quick_fix_path = Path(__file__).parent / "quick_fix.py"
    with open(quick_fix_path, 'w', encoding='utf-8') as f:
        f.write(quick_fix_content)
    
    print(f"✅ Created quick fix script at {quick_fix_path}")

if __name__ == "__main__":
    print("🔧 ZenoAi Agent Response Fix")
    print("=" * 50)
    print("This script fixes the issues with:")
    print("• Truncated or incomplete responses")
    print("• Responses getting cut off mid-sentence")
    print("• Tool execution display problems")
    print("• Progress tracking interference")
    print()
    
    choice = input("Apply fix now? (y/n): ").strip().lower()
    
    if choice == 'y':
        import shutil
        if apply_fix():
            create_quick_fix_script()
            print("\\n🎉 Fix complete!")
            print("\\nTo test the fix:")
            print("1. Run: python run_clean_agent.py")
            print("2. Try: 'hi' or 'analyze main.py'")
            print("3. Responses should now be complete")
        else:
            print("\\n❌ Fix failed. Check error messages above.")
    else:
        print("Fix cancelled.")
        create_quick_fix_script()
        print("You can run 'python quick_fix.py' later to apply the fix.")
'''