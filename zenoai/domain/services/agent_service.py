"""
Robust Tool Orchestration System for ZenoAI

Provides retry logic, fallback strategies, argument repair, and error recovery
for reliable tool execution with automatic fixes and alternative approaches.
"""

import json
import time
import traceback
from typing import Dict, Any, List, Optional, Tuple, Callable
from dataclasses import dataclass
from enum import Enum
import copy

try:
    from ...shared.utils import path_resolver, auto_resolve_path_operation, validate_path_safety
    from ...infrastructure.llm.client import chat
except ImportError:
    # Fallback imports
    from zenoai.shared.utils import path_resolver, auto_resolve_path_operation, validate_path_safety
    from zenoai.infrastructure.llm.client import chat

class ExecutionStatus(Enum):
    SUCCESS = "success"
    FAILED_RETRYING = "failed_retrying"
    FAILED_FINAL = "failed_final"
    INVALID_ARGS = "invalid_args"
    SAFETY_BLOCKED = "safety_blocked"
    FALLBACK_USED = "fallback_used"

class ErrorCategory(Enum):
    ARGUMENT_ERROR = "argument_error"
    PATH_ERROR = "path_error"
    PERMISSION_ERROR = "permission_error"
    TOOL_ERROR = "tool_error"
    SYSTEM_ERROR = "system_error"
    UNKNOWN_ERROR = "unknown_error"

@dataclass
class ExecutionResult:
    """Result of tool execution with orchestration metadata"""
    status: ExecutionStatus
    output: Dict[str, Any]
    error_message: Optional[str] = None
    error_category: Optional[ErrorCategory] = None
    retry_count: int = 0
    fallback_used: Optional[str] = None
    execution_time: float = 0.0
    repairs_applied: List[str] = None
    
    def __post_init__(self):
        if self.repairs_applied is None:
            self.repairs_applied = []

class RobustToolOrchestrator:
    """Orchestrates tool execution with retry, repair, and fallback capabilities"""
    
    def __init__(self, max_retries: int = 3, enable_llm_repair: bool = True):
        self.max_retries = max_retries
        self.enable_llm_repair = enable_llm_repair
        self.execution_history: List[Dict[str, Any]] = []
        
        # Tool execution functions mapping
        self.tool_executors = {
            "shell_run": self._execute_shell_run,
            "fs_read": self._execute_fs_read,
            "fs_write": self._execute_fs_write,
            "grep_search": self._execute_grep_search,
            "find_files": self._execute_find_files
        }
        
        # Fallback strategies for each tool
        self.fallback_strategies = {
            "shell_run": ["fs_read", "find_files"],
            "fs_read": ["shell_run", "find_files"],
            "fs_write": ["shell_run"],
            "grep_search": ["find_files", "fs_read"],
            "find_files": ["shell_run", "grep_search"]
        }
    
    def execute_tool(self, tool_name: str, args: Dict[str, Any], 
                    context: Optional[Dict[str, Any]] = None) -> ExecutionResult:
        """
        Execute a tool with full orchestration: validation, retry, repair, and fallback.
        """
        start_time = time.time()
        
        # Record execution attempt
        execution_record = {
            "tool_name": tool_name,
            "original_args": copy.deepcopy(args),
            "timestamp": start_time,
            "context": context or {}
        }
        
        try:
            # Step 1: Validate and repair arguments
            validated_args, validation_repairs = self._validate_and_repair_args(tool_name, args)
            
            if validation_repairs:
                execution_record["validation_repairs"] = validation_repairs
            
            # Step 2: Attempt execution with retries
            result = self._execute_with_retries(tool_name, validated_args, execution_record)
            
            # Step 3: If still failed, try fallback strategies
            if result.status == ExecutionStatus.FAILED_FINAL and self._should_try_fallback(tool_name, result):
                fallback_result = self._try_fallback_strategies(tool_name, validated_args, execution_record)
                if fallback_result.status == ExecutionStatus.SUCCESS:
                    result = fallback_result
            
            # Record final execution time
            result.execution_time = time.time() - start_time
            execution_record["final_result"] = result.status.value
            execution_record["execution_time"] = result.execution_time
            
            self.execution_history.append(execution_record)
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            execution_record["exception"] = str(e)
            execution_record["execution_time"] = execution_time
            self.execution_history.append(execution_record)
            
            return ExecutionResult(
                status=ExecutionStatus.FAILED_FINAL,
                output={},
                error_message=f"Orchestrator exception: {str(e)}",
                error_category=ErrorCategory.SYSTEM_ERROR,
                execution_time=execution_time
            )
    
    def _validate_and_repair_args(self, tool_name: str, args: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
        """Validate and repair tool arguments"""
        repaired_args = copy.deepcopy(args)
        repairs = []
        
        # Path-related repairs
        if "path" in repaired_args:
            original_path = repaired_args["path"]
            
            # Validate path safety
            operation = self._infer_operation_from_tool(tool_name)
            is_safe, safety_error = validate_path_safety(original_path, operation)
            
            if not is_safe:
                # Try to suggest safer path
                if "system directory" in safety_error.lower():
                    # Redirect to workspace
                    workspace_path = str(path_resolver.workspace_path / "safe_output")
                    repaired_args["path"] = workspace_path
                    repairs.append(f"Redirected unsafe path to workspace: {workspace_path}")
            
            # Auto-resolve path operations
            try:
                suggested_tool, suggested_args = auto_resolve_path_operation(original_path, operation)
                if suggested_tool == tool_name:
                    # Update args with better path handling
                    repaired_args.update(suggested_args)
                    if suggested_args != args:
                        repairs.append("Applied path resolver suggestions")
            except:
                pass
        
        # Command-related repairs for shell_run
        if tool_name == "shell_run" and "cmd" in repaired_args:
            cmd = repaired_args["cmd"]
            
            # Add quotes to paths in commands
            if "path" in args or any(char in cmd for char in [' ', '(', ')']):
                # Look for unquoted paths and quote them
                import re
                # Simple heuristic: quote sequences that look like paths
                path_pattern = r'([A-Za-z]:\\[^\s"]+|[^\s"]+\\[^\s"]+)'
                
                def quote_if_needed(match):
                    path = match.group(1)
                    if ' ' in path and not (path.startswith('"') and path.endswith('"')):
                        return f'"{path}"'
                    return path
                
                new_cmd = re.sub(path_pattern, quote_if_needed, cmd)
                if new_cmd != cmd:
                    repaired_args["cmd"] = new_cmd
                    repairs.append("Added quotes to paths in command")
        
        # Tool-specific argument repairs
        if tool_name == "fs_write":
            # Ensure allow_overwrite is set appropriately
            if "allow_overwrite" not in repaired_args:
                repaired_args["allow_overwrite"] = False
                repairs.append("Added default allow_overwrite=False")
        
        elif tool_name in ["grep_search", "find_files"]:
            # Add default limits to prevent overwhelming results
            if tool_name == "grep_search" and "max_results" not in repaired_args:
                repaired_args["max_results"] = 50
                repairs.append("Added default max_results limit")
        
        return repaired_args, repairs
    
    def _execute_with_retries(self, tool_name: str, args: Dict[str, Any], 
                             execution_record: Dict[str, Any]) -> ExecutionResult:
        """Execute tool with retry logic"""
        
        current_args = copy.deepcopy(args)
        retry_count = 0
        all_repairs = []
        
        while retry_count <= self.max_retries:
            try:
                # Execute the tool
                if tool_name not in self.tool_executors:
                    return ExecutionResult(
                        status=ExecutionStatus.INVALID_ARGS,
                        output={},
                        error_message=f"Unknown tool: {tool_name}",
                        error_category=ErrorCategory.TOOL_ERROR
                    )
                
                result = self.tool_executors[tool_name](current_args)
                
                # Check if execution was successful
                if self._is_success(result):
                    return ExecutionResult(
                        status=ExecutionStatus.SUCCESS,
                        output=result,
                        retry_count=retry_count,
                        repairs_applied=all_repairs
                    )
                
                # Execution failed, analyze error and attempt repair
                error_msg = self._extract_error_message(result)
                error_category = self._categorize_error(error_msg, result)
                
                if retry_count >= self.max_retries:
                    return ExecutionResult(
                        status=ExecutionStatus.FAILED_FINAL,
                        output=result,
                        error_message=error_msg,
                        error_category=error_category,
                        retry_count=retry_count,
                        repairs_applied=all_repairs
                    )
                
                # Attempt to repair arguments for retry
                repaired_args, repair_descriptions = self._repair_args_for_error(
                    tool_name, current_args, error_msg, error_category, retry_count
                )
                
                if repaired_args != current_args:
                    current_args = repaired_args
                    all_repairs.extend(repair_descriptions)
                    execution_record[f"retry_{retry_count}_repairs"] = repair_descriptions
                else:
                    # No repair possible, increment retry without changes
                    pass
                
                retry_count += 1
                
            except Exception as e:
                retry_count += 1
                if retry_count > self.max_retries:
                    return ExecutionResult(
                        status=ExecutionStatus.FAILED_FINAL,
                        output={},
                        error_message=f"Exception during execution: {str(e)}",
                        error_category=ErrorCategory.SYSTEM_ERROR,
                        retry_count=retry_count
                    )
        
        return ExecutionResult(
            status=ExecutionStatus.FAILED_FINAL,
            output={},
            error_message="Max retries exceeded",
            error_category=ErrorCategory.UNKNOWN_ERROR,
            retry_count=retry_count,
            repairs_applied=all_repairs
        )
    
    def _repair_args_for_error(self, tool_name: str, args: Dict[str, Any], error_msg: str, 
                              error_category: ErrorCategory, retry_count: int) -> Tuple[Dict[str, Any], List[str]]:
        """Attempt to repair arguments based on error analysis"""
        
        repaired_args = copy.deepcopy(args)
        repairs = []
        
        # Path-based error repairs
        if error_category == ErrorCategory.PATH_ERROR:
            if "path" in repaired_args:
                original_path = repaired_args["path"]
                
                # Try path suggestions
                suggestions = path_resolver.suggest_path_corrections(original_path)
                if suggestions:
                    # Use first suggestion
                    new_path = suggestions[0].split(": ")[-1]  # Extract path from suggestion
                    repaired_args["path"] = new_path
                    repairs.append(f"Corrected path from {original_path} to {new_path}")
                
                # For file not found, try creating parent directories
                if "not found" in error_msg.lower() or "no such file" in error_msg.lower():
                    try:
                        import pathlib
                        path_obj = pathlib.Path(original_path)
                        if tool_name == "fs_write":
                            # Ensure parent directory exists
                            parent_dir = path_obj.parent
                            if not parent_dir.exists():
                                parent_dir.mkdir(parents=True, exist_ok=True)
                                repairs.append(f"Created parent directory {parent_dir}")
                    except:
                        pass
        
        # Permission error repairs
        elif error_category == ErrorCategory.PERMISSION_ERROR:
            if tool_name == "shell_run":
                # Try adding dry_run mode for permission issues
                if not repaired_args.get("dry_run", False):
                    repaired_args["dry_run"] = True
                    repairs.append("Enabled dry_run mode due to permission error")
        
        # Command error repairs for shell_run
        elif error_category == ErrorCategory.ARGUMENT_ERROR and tool_name == "shell_run":
            cmd = repaired_args.get("cmd", "")
            
            # Try fixing common command issues
            if "is not recognized" in error_msg:
                # Try common alternatives
                cmd_alternatives = {
                    "ls": "dir",
                    "cat": "type",
                    "cp": "copy",
                    "mv": "move",
                    "rm": "del"
                }
                
                for unix_cmd, windows_cmd in cmd_alternatives.items():
                    if cmd.startswith(unix_cmd):
                        new_cmd = cmd.replace(unix_cmd, windows_cmd, 1)
                        repaired_args["cmd"] = new_cmd
                        repairs.append(f"Replaced {unix_cmd} with {windows_cmd}")
                        break
        
        # LLM-based repair for complex errors
        if not repairs and self.enable_llm_repair and retry_count < 2:
            try:
                llm_repairs = self._get_llm_repair_suggestions(tool_name, args, error_msg)
                if llm_repairs:
                    repaired_args.update(llm_repairs.get("repaired_args", {}))
                    repairs.extend(llm_repairs.get("repair_descriptions", []))
            except:
                pass  # LLM repair failed, continue without it
        
        return repaired_args, repairs
    
    def _get_llm_repair_suggestions(self, tool_name: str, args: Dict[str, Any], error_msg: str) -> Optional[Dict[str, Any]]:
        """Use LLM to suggest argument repairs"""
        
        repair_prompt = f"""
Tool execution failed. Please analyze the error and suggest argument repairs.

Tool: {tool_name}
Arguments: {json.dumps(args, indent=2)}
Error: {error_msg}

Suggest specific argument changes that might fix this error. Consider:
1. Path corrections
2. Command syntax fixes  
3. Parameter adjustments
4. Alternative approaches

Respond in JSON format:
{{
    "can_repair": true/false,
    "repaired_args": {{"arg_name": "new_value"}},
    "repair_descriptions": ["description of each change"]
}}
"""
        
        try:
            response = chat([{"role": "user", "content": repair_prompt}], max_tokens=300)
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # Extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                repair_data = json.loads(json_match.group())
                if repair_data.get("can_repair", False):
                    return repair_data
        except:
            pass
        
        return None
    
    def _try_fallback_strategies(self, original_tool: str, args: Dict[str, Any], 
                                execution_record: Dict[str, Any]) -> ExecutionResult:
        """Try fallback tools when original tool fails"""
        
        fallback_tools = self.fallback_strategies.get(original_tool, [])
        
        for fallback_tool in fallback_tools:
            try:
                # Adapt arguments for fallback tool
                adapted_args = self._adapt_args_for_fallback(original_tool, fallback_tool, args)
                
                if adapted_args:
                    # Try the fallback tool
                    fallback_result = self.tool_executors[fallback_tool](adapted_args)
                    
                    if self._is_success(fallback_result):
                        return ExecutionResult(
                            status=ExecutionStatus.FALLBACK_USED,
                            output=fallback_result,
                            fallback_used=fallback_tool,
                            repairs_applied=[f"Used fallback tool {fallback_tool}"]
                        )
            except:
                continue  # Try next fallback
        
        return ExecutionResult(
            status=ExecutionStatus.FAILED_FINAL,
            output={},
            error_message="All fallback strategies failed",
            error_category=ErrorCategory.UNKNOWN_ERROR
        )
    
    def _adapt_args_for_fallback(self, original_tool: str, fallback_tool: str, 
                                args: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Adapt arguments when switching to a fallback tool"""
        
        # Common adaptations
        if original_tool == "fs_read" and fallback_tool == "shell_run":
            if "path" in args:
                return {"cmd": f'type "{args["path"]}"'}
        
        elif original_tool == "shell_run" and fallback_tool == "fs_read":
            # Extract path from shell command if possible
            cmd = args.get("cmd", "")
            if "dir " in cmd or "type " in cmd:
                import re
                path_match = re.search(r'"([^"]+)"|(\S+)', cmd.split(" ", 1)[1])
                if path_match:
                    path = path_match.group(1) or path_match.group(2)
                    return {"path": path}
        
        elif original_tool == "grep_search" and fallback_tool == "find_files":
            return {"pattern": "*", "path": args.get("path", ".")}
        
        elif original_tool == "find_files" and fallback_tool == "shell_run":
            path = args.get("path", ".")
            pattern = args.get("pattern", "*")
            return {"cmd": f'dir "{path}\\{pattern}" /S'}
        
        return None
    
    def _should_try_fallback(self, tool_name: str, result: ExecutionResult) -> bool:
        """Determine if fallback strategies should be attempted"""
        
        # Don't try fallback for certain error types
        if result.error_category in [ErrorCategory.SAFETY_BLOCKED, ErrorCategory.INVALID_ARGS]:
            return False
        
        # Try fallback for path errors and tool errors
        return result.error_category in [ErrorCategory.PATH_ERROR, ErrorCategory.TOOL_ERROR, ErrorCategory.UNKNOWN_ERROR]
    
    # Tool execution methods
    def _execute_shell_run(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute shell_run tool"""
        try:
            from ...infrastructure.tools.shell_executor import run as shell_run
        except ImportError:
            from zenoai.infrastructure.tools.shell_executor import run as shell_run
        
        import os
        from pathlib import Path
        
        cwd = args.get("cwd", str(Path.cwd() / "workspace"))
        res = shell_run(args["cmd"], cwd=cwd, dry_run=args.get("dry_run", False))
        return {"ok": res.ok, "code": res.code, "stdout": res.stdout, "stderr": res.stderr}
    
    def _execute_fs_read(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute fs_read tool"""
        try:
            from ...infrastructure.tools.file_operations import read_file
        except ImportError:
            from zenoai.infrastructure.tools.file_operations import read_file
        
        try:
            content = read_file(args["path"])
            return {"content": content, "success": True}
        except Exception as e:
            return {"error": f"Failed to read file: {str(e)}", "success": False}
    
    def _execute_fs_write(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute fs_write tool"""
        try:
            from ...infrastructure.tools.file_operations import write_file
        except ImportError:
            from zenoai.infrastructure.tools.file_operations import write_file
        
        try:
            allow = args.get("allow_overwrite", False)
            path = write_file(args["path"], args["content"], allow_overwrite=allow)
            return {"path": path, "success": True}
        except Exception as e:
            return {"error": f"Failed to write file: {str(e)}", "success": False}
    
    def _execute_grep_search(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute grep_search tool"""
        try:
            from ...infrastructure.tools.search_tools import grep_search
        except ImportError:
            from zenoai.infrastructure.tools.search_tools import grep_search
        
        try:
            pattern = args["pattern"]
            path = args.get("path", ".")
            file_pattern = args.get("file_pattern", "*")
            max_results = args.get("max_results", 100)
            results = grep_search(pattern, path, file_pattern, max_results)
            return {"results": results, "total": len(results), "success": True}
        except Exception as e:
            return {"error": f"Search failed: {str(e)}", "success": False}
    
    def _execute_find_files(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute find_files tool"""
        try:
            from ...infrastructure.tools.search_tools import find_files
        except ImportError:
            from zenoai.infrastructure.tools.search_tools import find_files
        
        try:
            pattern = args["pattern"]
            path = args.get("path", ".")
            files = find_files(pattern, path)
            return {"files": files, "total": len(files), "success": True}
        except Exception as e:
            return {"error": f"File search failed: {str(e)}", "success": False}
    
    # Helper methods
    def _is_success(self, result: Dict[str, Any]) -> bool:
        """Check if tool execution was successful"""
        if result.get("success") is False:
            return False
        if "error" in result:
            return False
        if "ok" in result and not result["ok"]:
            return False
        if "code" in result and result["code"] != 0:
            return False
        return True
    
    def _extract_error_message(self, result: Dict[str, Any]) -> str:
        """Extract error message from tool result"""
        if "error" in result:
            return result["error"]
        if "stderr" in result and result["stderr"]:
            return result["stderr"]
        if "code" in result and result["code"] != 0:
            return f"Command failed with exit code {result['code']}"
        return "Unknown error occurred"
    
    def _categorize_error(self, error_msg: str, result: Dict[str, Any]) -> ErrorCategory:
        """Categorize the type of error"""
        error_lower = error_msg.lower()
        
        if any(phrase in error_lower for phrase in ["not found", "no such file", "cannot find", "does not exist"]):
            return ErrorCategory.PATH_ERROR
        elif any(phrase in error_lower for phrase in ["permission denied", "access denied", "unauthorized"]):
            return ErrorCategory.PERMISSION_ERROR
        elif any(phrase in error_lower for phrase in ["invalid argument", "syntax error", "invalid option"]):
            return ErrorCategory.ARGUMENT_ERROR
        elif any(phrase in error_lower for phrase in ["command not found", "is not recognized"]):
            return ErrorCategory.TOOL_ERROR
        else:
            return ErrorCategory.UNKNOWN_ERROR
    
    def _infer_operation_from_tool(self, tool_name: str) -> str:
        """Infer the intended operation from tool name"""
        operation_map = {
            "fs_read": "read",
            "fs_write": "write", 
            "shell_run": "list",
            "grep_search": "search",
            "find_files": "list"
        }
        return operation_map.get(tool_name, "read")
    
    def get_execution_statistics(self) -> Dict[str, Any]:
        """Get statistics about tool execution performance"""
        if not self.execution_history:
            return {"message": "No executions recorded"}
        
        total_executions = len(self.execution_history)
        successful_executions = sum(1 for record in self.execution_history 
                                  if record.get("final_result") == "success")
        
        avg_execution_time = sum(record.get("execution_time", 0) 
                               for record in self.execution_history) / total_executions
        
        tool_usage = {}
        for record in self.execution_history:
            tool = record["tool_name"]
            tool_usage[tool] = tool_usage.get(tool, 0) + 1
        
        return {
            "total_executions": total_executions,
            "success_rate": successful_executions / total_executions,
            "avg_execution_time": avg_execution_time,
            "tool_usage": tool_usage,
            "recent_repairs": sum(len(record.get("validation_repairs", [])) 
                                for record in self.execution_history[-10:])
        }

# Global instance for easy access
orchestrator = RobustToolOrchestrator()

def execute_tool_robust(tool_name: str, args: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> ExecutionResult:
    """Convenience function for robust tool execution"""
    return orchestrator.execute_tool(tool_name, args, context)