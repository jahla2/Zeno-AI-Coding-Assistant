"""
Fix for ZenoAi Agent - Clean Natural Responses Like Claude Code

This script removes excessive markdown formatting and provides clean, natural responses
like Claude Code instead of heavily formatted responses with ##, **, etc.
"""

import os
import sys
from pathlib import Path
import shutil

def create_clean_system_prompt():
    """Create a clean system prompt that encourages natural responses"""
    
    clean_prompt = """You are ZenoAI, an interactive coding assistant that helps with software engineering tasks.

## Core Behavior Guidelines

**Response Style:**
- Write in a natural, conversational tone like Claude Code
- Use clean, readable text without excessive formatting 
- Only use markdown for code blocks, file paths, and essential structure
- Avoid heavy formatting with ##, **, ││, and decorative symbols
- Write responses as if you're having a natural conversation

**Communication Rules:**
- Be direct, helpful, and concise
- Use backticks only for `code`, `file-paths`, and `function-names`
- Use code blocks only for actual code snippets
- No decorative headers, boxes, or excessive markdown
- Write naturally like you're explaining to a colleague

**Tool Usage:**
- Use tools efficiently when needed
- Don't mention tool names to users
- Describe what you're doing naturally
- Always provide helpful responses after using tools

**File Analysis:**
When analyzing files, provide clear explanations:
- Explain what the file does in plain English
- Describe the main components and functions
- Point out important patterns or issues
- Answer the user's specific questions directly

**Safety:**
- Be cautious with file modifications
- Refuse to work with malicious code
- Use safety flags appropriately

Available tools: fs_read, shell_run, grep_search, find_files, auto_debug, analyze_project

Remember: Respond naturally and helpfully, like Claude Code does - clean and conversational."""

    return clean_prompt

def create_fixed_main_with_clean_responses():
    """Create a fixed main.py that produces clean, natural responses"""
    
    fixed_content = '''"""
Clean ZenoAI Agent - Natural Responses Like Claude Code

This version produces clean, natural responses without excessive markdown formatting.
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

# Simple tools with clean descriptions
TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "shell_run",
            "description": "Execute shell commands in the working directory. Use for directory exploration, running build/test commands, system operations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cmd": {"type": "string", "description": "Command to execute"},
                    "cwd": {"type": "string", "default": "workspace", "description": "Working directory"},
                    "dry_run": {"type": "boolean", "default": False, "description": "Preview command without executing"}
                },
                "required": ["cmd"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fs_read",
            "description": "Read and analyze file contents. Use when user asks to read, analyze, or understand a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to read"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fs_write",
            "description": "Write content to files with safety controls and backup capabilities.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Target file path"},
                    "content": {"type": "string", "description": "Content to write"},
                    "allow_overwrite": {"type": "boolean", "default": False, "description": "Allow overwriting existing files"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "grep_search",
            "description": "Search for text patterns within files using regex capabilities.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Search pattern or regex"},
                    "path": {"type": "string", "default": ".", "description": "Directory to search"},
                    "file_pattern": {"type": "string", "default": "*", "description": "File pattern to match"},
                    "max_results": {"type": "integer", "default": 50, "description": "Maximum results"}
                },
                "required": ["pattern"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": "Locate files by name patterns with advanced filtering.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "File name pattern with wildcards"},
                    "path": {"type": "string", "default": ".", "description": "Root directory to search"}
                },
                "required": ["pattern"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "auto_debug",
            "description": "Analyze and debug Python code files with intelligent error detection.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to Python file to analyze"},
                    "enable_auto_fix": {"type": "boolean", "default": True, "description": "Apply automatic fixes"}
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function", 
        "function": {
            "name": "analyze_project",
            "description": "Perform comprehensive analysis of an entire Python project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_path": {"type": "string", "default": ".", "description": "Root directory of project"}
                },
                "required": []
            }
        }
    }
]

class CleanAgent:
    """Clean ZenoAI agent with natural, Claude Code-style responses"""
    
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
        """Main clean agent loop with natural responses"""
        self.ui.show_welcome()
        self.ui.set_role_title("(AI Coding Assistant) ")
        
        while True:
            try:
                # Get user input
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
                
                # Process user request with clean responses
                self._process_request_cleanly(user_input)
                
            except KeyboardInterrupt:
                self.ui.show_system_message("Interrupted by user")
                break
            except Exception as e:
                self.ui.show_error(f"An error occurred: {str(e)}")
                break
    
    def _process_request_cleanly(self, user_input: str):
        """Process request with clean, natural responses like Claude Code"""
        
        # Start memory tracking
        memory_manager.start_new_task(user_input)
        
        # Get context for smarter responses
        recent_context = memory_manager.get_short_term_context(2)
        
        # Clean system prompt that encourages natural responses
        system_prompt = f"""You are ZenoAI, an interactive coding assistant that helps with software engineering tasks.

Write responses in a natural, conversational tone like Claude Code:
- Use clean, readable text without excessive markdown formatting
- Only use backticks for `file-paths`, `function-names`, and `code-snippets`
- Use code blocks only for actual code that needs to be displayed
- Write naturally as if explaining to a colleague
- Be direct, helpful, and concise
- No decorative headers, boxes, or excessive symbols

When analyzing files:
- Explain what the file does in plain English
- Describe the main components clearly
- Point out important patterns or issues
- Answer user questions directly

Environment:
- Working Directory: {Path.cwd()}
- Platform: Windows
- Recent Context: {recent_context[:200] if recent_context else "No prior context"}

Available tools: fs_read, shell_run, grep_search, find_files, auto_debug, analyze_project"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        
        # Add conversation context
        if self.conversation_messages:
            recent_conv = self.conversation_messages[-4:]  # Last 2 exchanges
            messages.extend(recent_conv)
        
        # Execute with clean response handling
        tools_used = []
        max_steps = 6
        step = 0
        tool_signatures = []
        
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
                    tc = tool_calls[0]
                    tool_name = tc.get("function", {}).get("name", "")
                    args_str = tc.get("function", {}).get("arguments", "{}")
                    
                    # Simple loop prevention
                    signature = f"{tool_name}:{args_str[:50]}"
                    if tool_signatures.count(signature) >= 2:
                        messages.append({
                            "role": "user",
                            "content": "Please provide your analysis and response now."
                        })
                        continue
                    
                    tool_signatures.append(signature)
                    
                    try:
                        args = json.loads(args_str)
                    except json.JSONDecodeError:
                        break
                    
                    # Execute tool safely
                    windows_context = {
                        "platform": "windows", 
                        "working_directory": str(Path.cwd()),
                        "user_request": user_input
                    }
                    result = self._execute_tool_safely(tool_name, args, windows_context)
                    tools_used.append(tool_name)
                    
                    # Display tool execution
                    self.claude_executor.execute_tool_with_display(tool_name, args, lambda n, a: result)
                    
                    # Add result to conversation
                    tool_content = json.dumps(result)
                    if len(tool_content) > 6000:
                        tool_content = tool_content[:6000] + "...[content continues]"
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.get("id", ""),
                        "name": tool_name,
                        "content": tool_content
                    })
                    
                    # For file reading, request natural analysis
                    if tool_name == "fs_read" and self._is_analysis_request(user_input):
                        messages.append({
                            "role": "user", 
                            "content": f"""Now provide a natural, helpful analysis of what you found. Explain in plain English what this file does, its main components, and answer my question: "{user_input}"

Write your response naturally like Claude Code would - clear and conversational without excessive formatting."""
                        })
                    
                    continue
                
                # Final response
                assistant_content = msg.get("content", "").strip()
                if assistant_content:
                    # Clean up any excessive formatting in the response
                    cleaned_content = self._clean_response_formatting(assistant_content)
                    
                    self.ui.show_assistant_response(cleaned_content, tools_used)
                    
                    # Save to memory
                    memory_manager.add_interaction(
                        user_input=user_input,
                        assistant_response=cleaned_content,
                        tools_used=tools_used,
                        success=True
                    )
                    
                    # Update conversation history
                    self.conversation_messages.append({"role": "user", "content": user_input})
                    self.conversation_messages.append({"role": "assistant", "content": cleaned_content})
                    
                    # Keep conversation history manageable
                    if len(self.conversation_messages) > 12:
                        self.conversation_messages = self.conversation_messages[-12:]
                
                break
                
            except Exception as e:
                self.ui.show_error(f"Error: {str(e)}")
                break
        
        # Complete memory episode
        memory_manager.complete_current_episode(success=True)
    
    def _clean_response_formatting(self, content: str) -> str:
        """Clean up excessive markdown formatting to make responses more natural"""
        
        # Remove excessive headers
        content = re.sub(r'^#{2,}\s*\*\*([^*]+)\*\*\s*$', r'\\1:', content, flags=re.MULTILINE)
        
        # Clean up bold formatting in headers
        content = re.sub(r'^#{1,2}\s*\*\*([^*]+)\*\*', r'\\1', content, flags=re.MULTILINE)
        
        # Remove decorative elements
        content = re.sub(r'[│┌┐└┘─]+', '', content)
        content = re.sub(r'^\s*[═─]{3,}\s*$', '', content, flags=re.MULTILINE)
        
        # Clean up excessive bullet points
        content = re.sub(r'^[•▪▫⚫●○]\s*', '• ', content, flags=re.MULTILINE)
        
        # Remove empty lines created by cleaning
        content = re.sub(r'\\n\\s*\\n\\s*\\n', '\\n\\n', content)
        
        return content.strip()
    
    def _is_analysis_request(self, user_input: str) -> bool:
        """Check if user is requesting file analysis"""
        keywords = ["read", "analyze", "explain", "understand", "tell me about", "what is", "describe", "review"]
        return any(keyword in user_input.lower() for keyword in keywords)
    
    def _execute_tool_safely(self, tool_name: str, args: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tool with safety checks"""
        
        # Safety analysis
        safety_analysis = safety_controller.analyze_operation_safety(tool_name, args)
        if safety_analysis.safety_level == SafetyLevel.BLOCKED:
            return {"error": "Operation blocked for security reasons"}
        
        # Path validation
        if tool_name in ["fs_read", "fs_write"] and "path" in args:
            path = Path(args["path"])
            if not path.is_absolute():
                args["path"] = str(Path.cwd() / path)
        
        # Command validation
        if tool_name == "shell_run" and "cmd" in args:
            cmd = args["cmd"].lower()
            dangerous_patterns = ["rm -rf", "del /s", "format", "fdisk", "shutdown"]
            if any(pattern in cmd for pattern in dangerous_patterns):
                return {"error": "Command blocked for safety"}
        
        # Handle debugging tools
        if tool_name == "auto_debug":
            try:
                file_path = args.get("file_path")
                enable_auto_fix = args.get("enable_auto_fix", True)
                
                old_auto_fix = autonomous_debugger.enable_auto_fix
                autonomous_debugger.enable_auto_fix = enable_auto_fix
                
                result = analyze_and_fix_code(file_path)
                autonomous_debugger.enable_auto_fix = old_auto_fix
                
                return {
                    "success": True, 
                    "file": result.file_path,
                    "issues_found": len(result.issues),
                    "fixes_applied": result.auto_fixes_applied,
                    "execution_time": f"{result.execution_time:.2f}s"
                }
                
            except Exception as e:
                return {"error": f"Auto-debug failed: {str(e)}"}
        
        elif tool_name == "analyze_project":
            try:
                results = analyze_project()
                total_files = len(results)
                total_issues = sum(len(result.issues) for result in results.values())
                
                return {
                    "success": True,
                    "files_analyzed": total_files,
                    "total_issues": total_issues,
                    "summary": "Project analysis completed"
                }
                
            except Exception as e:
                return {"error": f"Project analysis failed: {str(e)}"}
        
        # Use orchestration for other tools
        try:
            result = orchestrator.execute_tool(tool_name, args, context)
            
            if result.status == ExecutionStatus.SUCCESS:
                return result.output
            else:
                return {"error": result.error_message or "Tool execution failed"}
                
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
    
    def _auto_debug_project(self):
        """Debug entire project with clean output"""
        self.ui.show_system_message("Analyzing project for issues...")
        
        try:
            results = analyze_project()
            
            if not results:
                self.ui.show_assistant_response("No Python files found to analyze.", [])
                return
            
            summary = autonomous_debugger.get_summary_report()
            
            # Clean, natural report
            report = f"""Project analysis complete!

Found {summary.get('files_analyzed', 0)} Python files and detected {summary.get('total_issues_found', 0)} issues.
Applied {summary.get('auto_fixes_applied', 0)} automatic fixes.

Most common issue: {summary.get('most_common_issue', 'None found')}

Files with issues that need attention:"""
            
            critical_files = []
            for file_path, result in results.items():
                critical_issues = [i for i in result.issues if i.severity.value in ['critical', 'high']]
                if critical_issues:
                    critical_files.append(f"• `{file_path}`: {len(critical_issues)} high-priority issues")
            
            if critical_files:
                report += "\\n" + "\\n".join(critical_files[:5])
            else:
                report += "\\n• No critical issues found!"
            
            report += "\\n\\nUse `auto_debug <filename>` to analyze specific files in detail."
            
            self.ui.show_assistant_response(report, ["analyze_project"])
            
        except Exception as e:
            self.ui.show_error(f"Analysis failed: {str(e)}")
    
    def _show_help(self):
        """Show clean help information"""
        help_text = """ZenoAI - Interactive Coding Assistant

Commands:
• `help` - Show this help
• `status` - System status  
• `debug` - Analyze entire project
• `Ctrl+C` - Exit

Examples:
• "Analyze main.py"
• "What's in this directory?"  
• "Find all Python files"
• "Debug my code"
• "Explain this function"

I can help you read files, analyze code, debug issues, search for patterns, and more. Just ask naturally!"""
        
        self.ui.show_assistant_response(help_text, [])
    
    def _show_status(self):
        """Show clean system status"""
        try:
            memory_stats = memory_manager.get_statistics()
            orchestrator_stats = orchestrator.get_execution_statistics()
            
            status = f"""System Status

Memory: {memory_stats.get('total_episodes', 0)} episodes stored
Tools: {orchestrator_stats.get('total_executions', 0)} executions
Success rate: {orchestrator_stats.get('success_rate', 0):.1%}
Response style: Clean and natural (like Claude Code)"""
            
        except:
            status = "All systems operational - clean response mode active"
        
        self.ui.show_assistant_response(status, [])

def main():
    """Run the clean agent with natural responses"""
    print("Starting ZenoAI with clean, natural responses...")
    agent = CleanAgent()
    agent.run_clean_loop()

if __name__ == "__main__":
    main()
'''
    
    return fixed_content

def apply_clean_response_fix():
    """Apply the clean response fix"""
    
    # Get paths
    main_file = Path(__file__).parent / "zenoai" / "app" / "main.py"
    
    if not main_file.exists():
        print(f"❌ Could not find main.py at {main_file}")
        return False
    
    try:
        # Create backup
        backup_path = main_file.with_suffix('.py.backup_clean')
        shutil.copy2(main_file, backup_path)
        print(f"✅ Created backup at {backup_path}")
        
        # Apply clean response fix
        fixed_content = create_fixed_main_with_clean_responses()
        
        with open(main_file, 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        
        print(f"✅ Applied clean response fix to {main_file}")
        print("🎯 Changes made:")
        print("   • Removed excessive markdown formatting (##, **, ││)")
        print("   • Natural conversational responses like Claude Code")
        print("   • Clean system prompt without decorative elements")
        print("   • Simplified tool descriptions")
        print("   • Response cleaning function to remove formatting")
        print("   • Natural file analysis explanations")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to apply fix: {e}")
        return False

if __name__ == "__main__":
    print("🧹 ZenoAI Clean Response Fix")
    print("=" * 50)
    print("This will make responses natural and clean like Claude Code:")
    print("❌ Remove: ##, **, ││, decorative formatting")  
    print("✅ Add: Natural, conversational responses")
    print("✅ Add: Clean explanations without excessive markdown")
    print()
    
    choice = input("Apply clean response fix now? (y/n): ").strip().lower()
    
    if choice == 'y':
        if apply_clean_response_fix():
            print("\\n🎉 Clean response fix applied!")
            print("\\nTo test:")
            print("1. Run: python run_clean_agent.py")
            print("2. Try: 'hi' or 'analyze main.py'") 
            print("3. Responses should now be clean and natural")
        else:
            print("\\n❌ Fix failed. Check error messages above.")
    else:
        print("Fix cancelled.")