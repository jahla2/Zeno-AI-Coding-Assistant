"""
Safety Controls System for ZenoAI

Implements dry-run capabilities, confirmation gates, and safety validation
for potentially destructive operations with user review and approval.
"""

import json
import time
import hashlib
from typing import Dict, Any, List, Optional, Tuple, Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import tempfile
import difflib

class SafetyLevel(Enum):
    SAFE = "safe"
    CAUTION = "caution"
    DANGEROUS = "dangerous"
    BLOCKED = "blocked"

class OperationType(Enum):
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    DELETE = "delete"
    MODIFY = "modify"

@dataclass
class SafetyAnalysis:
    """Analysis of operation safety"""
    operation_type: OperationType
    safety_level: SafetyLevel
    risk_factors: List[str]
    affected_paths: List[str]
    requires_confirmation: bool
    suggested_safeguards: List[str]
    dry_run_possible: bool

@dataclass
class DryRunResult:
    """Result of a dry-run operation"""
    would_succeed: bool
    affected_files: List[str]
    changes_preview: Optional[str]
    warnings: List[str]
    estimated_impact: str

class SafetyController:
    """Controls safety for tool operations with dry-run and confirmation"""
    
    def __init__(self, ui_callback: Optional[Callable] = None):
        self.ui_callback = ui_callback
        self.safety_history: List[Dict[str, Any]] = []
        
        # System-level protected paths
        self.protected_paths = [
            "C:\\Windows",
            "C:\\Program Files",
            "C:\\Program Files (x86)",
            "C:\\System Volume Information",
            "C:\\ProgramData",
            "C:\\Users\\All Users"
        ]
        
        # Dangerous file extensions
        self.dangerous_extensions = [
            ".exe", ".bat", ".cmd", ".ps1", ".vbs", ".scr",
            ".com", ".pif", ".msi", ".dll", ".sys"
        ]
        
        # Sensitive files/patterns
        self.sensitive_patterns = [
            "password", "secret", "key", "token", "credential",
            ".env", "config.json", "settings.ini"
        ]
    
    def analyze_operation_safety(self, tool_name: str, args: Dict[str, Any]) -> SafetyAnalysis:
        """Analyze the safety of a tool operation"""
        
        operation_type = self._determine_operation_type(tool_name, args)
        affected_paths = self._extract_affected_paths(tool_name, args)
        risk_factors = []
        safety_level = SafetyLevel.SAFE
        
        # Analyze risk factors
        
        # Check for protected paths
        for path in affected_paths:
            for protected in self.protected_paths:
                try:
                    Path(path).resolve().relative_to(protected)
                    risk_factors.append(f"Accessing protected system path: {protected}")
                    safety_level = SafetyLevel.BLOCKED
                    break
                except ValueError:
                    pass  # Not under protected path
        
        # Check for dangerous file operations
        if operation_type in [OperationType.WRITE, OperationType.EXECUTE, OperationType.DELETE]:
            for path in affected_paths:
                path_obj = Path(path)
                
                # Check file extension
                if path_obj.suffix.lower() in self.dangerous_extensions:
                    risk_factors.append(f"Operating on executable file: {path_obj.suffix}")
                    if safety_level.value < SafetyLevel.DANGEROUS.value:
                        safety_level = SafetyLevel.DANGEROUS
                
                # Check for sensitive patterns
                path_lower = str(path_obj).lower()
                for pattern in self.sensitive_patterns:
                    if pattern in path_lower:
                        risk_factors.append(f"Operating on potentially sensitive file: {pattern}")
                        if safety_level.value < SafetyLevel.CAUTION.value:
                            safety_level = SafetyLevel.CAUTION
        
        # Check command content for shell operations
        if tool_name == "shell_run":
            cmd = args.get("cmd", "").lower()
            dangerous_commands = [
                "del ", "rmdir", "format", "fdisk", "diskpart",
                "reg delete", "net user", "sc delete", "shutdown"
            ]
            
            for dangerous_cmd in dangerous_commands:
                if dangerous_cmd in cmd:
                    risk_factors.append(f"Dangerous command detected: {dangerous_cmd}")
                    safety_level = SafetyLevel.DANGEROUS
                    break
        
        # Check for bulk operations
        if operation_type in [OperationType.DELETE, OperationType.MODIFY]:
            if any("*" in path for path in affected_paths):
                risk_factors.append("Bulk operation with wildcards detected")
                if safety_level.value < SafetyLevel.CAUTION.value:
                    safety_level = SafetyLevel.CAUTION
        
        # Determine requirements
        requires_confirmation = safety_level in [SafetyLevel.CAUTION, SafetyLevel.DANGEROUS]
        dry_run_possible = tool_name in ["shell_run", "fs_write"] and operation_type != OperationType.READ
        
        # Generate suggested safeguards
        suggested_safeguards = []
        if dry_run_possible:
            suggested_safeguards.append("Run in dry-run mode first")
        if operation_type in [OperationType.WRITE, OperationType.DELETE]:
            suggested_safeguards.append("Create backup before proceeding")
        if len(affected_paths) > 1:
            suggested_safeguards.append("Review all affected files")
        
        return SafetyAnalysis(
            operation_type=operation_type,
            safety_level=safety_level,
            risk_factors=risk_factors,
            affected_paths=affected_paths,
            requires_confirmation=requires_confirmation,
            suggested_safeguards=suggested_safeguards,
            dry_run_possible=dry_run_possible
        )
    
    def perform_dry_run(self, tool_name: str, args: Dict[str, Any]) -> DryRunResult:
        """Perform a dry-run of the operation to preview changes"""
        
        warnings = []
        affected_files = []
        changes_preview = None
        would_succeed = True
        estimated_impact = "Unknown"
        
        try:
            if tool_name == "shell_run":
                dry_run_result = self._dry_run_shell_command(args)
                return dry_run_result
            
            elif tool_name == "fs_write":
                dry_run_result = self._dry_run_file_write(args)
                return dry_run_result
            
            elif tool_name == "fs_read":
                # Reading is safe, just check if file exists
                path = args.get("path", "")
                if Path(path).exists():
                    estimated_impact = f"Will read file: {path}"
                    affected_files = [path]
                else:
                    would_succeed = False
                    warnings.append(f"File does not exist: {path}")
                    estimated_impact = "File read will fail"
            
            else:
                warnings.append(f"Dry-run not implemented for tool: {tool_name}")
                estimated_impact = "Cannot preview this operation"
        
        except Exception as e:
            would_succeed = False
            warnings.append(f"Dry-run failed: {str(e)}")
            estimated_impact = "Operation likely to fail"
        
        return DryRunResult(
            would_succeed=would_succeed,
            affected_files=affected_files,
            changes_preview=changes_preview,
            warnings=warnings,
            estimated_impact=estimated_impact
        )
    
    def _dry_run_shell_command(self, args: Dict[str, Any]) -> DryRunResult:
        """Perform dry-run for shell commands"""
        cmd = args.get("cmd", "")
        cwd = args.get("cwd", ".")
        
        warnings = []
        affected_files = []
        would_succeed = True
        estimated_impact = ""
        
        # Analyze command safely
        cmd_lower = cmd.lower().strip()
        
        if cmd_lower.startswith("dir"):
            # Directory listing
            estimated_impact = "Will list directory contents"
            try:
                target_path = cmd.split(" ", 1)[1].strip('"') if " " in cmd else cwd
                if not Path(target_path).exists():
                    would_succeed = False
                    warnings.append(f"Directory does not exist: {target_path}")
            except:
                pass
        
        elif cmd_lower.startswith("type"):
            # File display
            try:
                file_path = cmd.split(" ", 1)[1].strip('"')
                if Path(file_path).exists():
                    estimated_impact = f"Will display contents of: {file_path}"
                    affected_files = [file_path]
                else:
                    would_succeed = False
                    warnings.append(f"File does not exist: {file_path}")
            except:
                warnings.append("Could not determine target file")
        
        elif any(cmd_lower.startswith(dangerous) for dangerous in ["del ", "rmdir", "format"]):
            # Dangerous operations
            estimated_impact = "DANGEROUS: Will delete files/directories"
            warnings.append("This command will permanently delete data")
            would_succeed = False  # Block dangerous operations in dry-run
        
        elif cmd_lower.startswith("copy") or cmd_lower.startswith("xcopy"):
            # Copy operations
            estimated_impact = "Will copy files"
            try:
                parts = cmd.split()
                if len(parts) >= 3:
                    source = parts[1].strip('"')
                    dest = parts[2].strip('"')
                    if Path(source).exists():
                        affected_files = [source, dest]
                        estimated_impact = f"Will copy {source} to {dest}"
                    else:
                        would_succeed = False
                        warnings.append(f"Source file does not exist: {source}")
            except:
                warnings.append("Could not parse copy command")
        
        else:
            estimated_impact = f"Will execute command: {cmd}"
            warnings.append("Command analysis limited - proceed with caution")
        
        return DryRunResult(
            would_succeed=would_succeed,
            affected_files=affected_files,
            changes_preview=None,
            warnings=warnings,
            estimated_impact=estimated_impact
        )
    
    def _dry_run_file_write(self, args: Dict[str, Any]) -> DryRunResult:
        """Perform dry-run for file write operations"""
        path = args.get("path", "")
        content = args.get("content", "")
        allow_overwrite = args.get("allow_overwrite", False)
        
        warnings = []
        affected_files = [path]
        would_succeed = True
        changes_preview = None
        
        path_obj = Path(path)
        
        try:
            # Check if file exists
            if path_obj.exists():
                if not allow_overwrite:
                    would_succeed = False
                    warnings.append("File exists and overwrite not allowed")
                    estimated_impact = "Write operation will fail"
                else:
                    # Generate diff preview
                    try:
                        existing_content = path_obj.read_text(encoding='utf-8')
                        changes_preview = self._generate_diff_preview(existing_content, content, str(path_obj))
                        estimated_impact = f"Will overwrite existing file: {path}"
                        warnings.append("Existing file will be replaced")
                    except:
                        estimated_impact = f"Will overwrite file: {path} (could not read existing content)"
            else:
                # New file
                estimated_impact = f"Will create new file: {path}"
                
                # Check if parent directory exists
                if not path_obj.parent.exists():
                    warnings.append(f"Parent directory does not exist: {path_obj.parent}")
                    estimated_impact += " (will create parent directories)"
        
        except Exception as e:
            would_succeed = False
            warnings.append(f"Path analysis failed: {str(e)}")
            estimated_impact = "Write operation likely to fail"
        
        return DryRunResult(
            would_succeed=would_succeed,
            affected_files=affected_files,
            changes_preview=changes_preview,
            warnings=warnings,
            estimated_impact=estimated_impact
        )
    
    def _generate_diff_preview(self, old_content: str, new_content: str, filename: str) -> str:
        """Generate a diff preview for file changes"""
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)
        
        diff = difflib.unified_diff(
            old_lines, new_lines,
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
            lineterm=""
        )
        
        diff_text = "".join(diff)
        
        # Limit diff size for display
        if len(diff_text) > 2000:
            lines = diff_text.split('\n')
            truncated = lines[:50] + [f"... (truncated, {len(lines) - 50} more lines)"]
            diff_text = '\n'.join(truncated)
        
        return diff_text
    
    def request_user_confirmation(self, safety_analysis: SafetyAnalysis, 
                                 dry_run_result: Optional[DryRunResult] = None) -> bool:
        """Request user confirmation for potentially dangerous operations"""
        
        if not self.ui_callback:
            # No UI callback, default to safe behavior
            return safety_analysis.safety_level == SafetyLevel.SAFE
        
        # Prepare confirmation message
        message_parts = []
        
        # Safety level warning
        if safety_analysis.safety_level == SafetyLevel.DANGEROUS:
            message_parts.append("⚠️ **DANGEROUS OPERATION DETECTED** ⚠️")
        elif safety_analysis.safety_level == SafetyLevel.CAUTION:
            message_parts.append("⚠️ **CAUTION REQUIRED** ⚠️")
        
        # Operation details
        message_parts.append(f"**Operation:** {safety_analysis.operation_type.value}")
        message_parts.append(f"**Affected paths:** {', '.join(safety_analysis.affected_paths[:3])}")
        if len(safety_analysis.affected_paths) > 3:
            message_parts.append(f"... and {len(safety_analysis.affected_paths) - 3} more")
        
        # Risk factors
        if safety_analysis.risk_factors:
            message_parts.append("**Risk factors:**")
            for risk in safety_analysis.risk_factors:
                message_parts.append(f"• {risk}")
        
        # Dry-run results
        if dry_run_result:
            message_parts.append("**Dry-run preview:**")
            message_parts.append(f"• {dry_run_result.estimated_impact}")
            
            if dry_run_result.warnings:
                message_parts.append("**Warnings:**")
                for warning in dry_run_result.warnings:
                    message_parts.append(f"• {warning}")
            
            if dry_run_result.changes_preview:
                message_parts.append("**Changes preview:**")
                message_parts.append(f"```diff\n{dry_run_result.changes_preview}\n```")
        
        # Suggested safeguards
        if safety_analysis.suggested_safeguards:
            message_parts.append("**Suggested safeguards:**")
            for safeguard in safety_analysis.suggested_safeguards:
                message_parts.append(f"• {safeguard}")
        
        confirmation_message = "\n".join(message_parts)
        confirmation_message += "\n\n**Do you want to proceed? (y/N)**"
        
        # Call UI callback for confirmation
        try:
            response = self.ui_callback("confirmation", confirmation_message)
            return response.lower() in ['y', 'yes', 'true', '1']
        except:
            # If UI callback fails, default to safe behavior
            return False
    
    def create_backup(self, file_path: str) -> Optional[str]:
        """Create a backup of a file before modification"""
        try:
            path_obj = Path(file_path)
            if not path_obj.exists():
                return None
            
            # Create backup with timestamp
            timestamp = int(time.time())
            backup_path = path_obj.with_suffix(f"{path_obj.suffix}.backup.{timestamp}")
            
            # Copy file content
            content = path_obj.read_bytes()
            backup_path.write_bytes(content)
            
            return str(backup_path)
        except Exception as e:
            if self.ui_callback:
                self.ui_callback("warning", f"Failed to create backup: {str(e)}")
            return None
    
    def _determine_operation_type(self, tool_name: str, args: Dict[str, Any]) -> OperationType:
        """Determine the type of operation being performed"""
        if tool_name == "fs_read":
            return OperationType.READ
        elif tool_name == "fs_write":
            return OperationType.WRITE
        elif tool_name == "shell_run":
            cmd = args.get("cmd", "").lower()
            if any(cmd.startswith(delete_cmd) for delete_cmd in ["del ", "rmdir", "rd "]):
                return OperationType.DELETE
            elif any(cmd.startswith(write_cmd) for write_cmd in ["echo ", "copy ", "move ", "xcopy "]):
                return OperationType.WRITE
            elif any(cmd.startswith(exec_cmd) for exec_cmd in ["python ", "node ", ".exe", ".bat"]):
                return OperationType.EXECUTE
            else:
                return OperationType.READ
        elif tool_name in ["grep_search", "find_files"]:
            return OperationType.READ
        else:
            return OperationType.MODIFY
    
    def _extract_affected_paths(self, tool_name: str, args: Dict[str, Any]) -> List[str]:
        """Extract paths that will be affected by the operation"""
        paths = []
        
        if "path" in args:
            paths.append(args["path"])
        
        if tool_name == "shell_run":
            cmd = args.get("cmd", "")
            # Simple extraction of paths from command
            import re
            
            # Look for quoted paths
            quoted_paths = re.findall(r'"([^"]+)"', cmd)
            paths.extend(quoted_paths)
            
            # Look for unquoted paths (basic heuristic)
            words = cmd.split()
            for word in words[1:]:  # Skip command name
                if ('\\' in word or '/' in word) and not word.startswith('-'):
                    paths.append(word)
        
        return list(set(paths))  # Remove duplicates
    
    def log_safety_decision(self, tool_name: str, args: Dict[str, Any], 
                           safety_analysis: SafetyAnalysis, approved: bool):
        """Log safety decisions for audit trail"""
        log_entry = {
            "timestamp": time.time(),
            "tool_name": tool_name,
            "args_hash": hashlib.md5(json.dumps(args, sort_keys=True).encode()).hexdigest(),
            "safety_level": safety_analysis.safety_level.value,
            "risk_factors": safety_analysis.risk_factors,
            "approved": approved,
            "user_confirmed": safety_analysis.requires_confirmation
        }
        
        self.safety_history.append(log_entry)
        
        # Keep only recent history
        if len(self.safety_history) > 1000:
            self.safety_history = self.safety_history[-1000:]
    
    def get_safety_statistics(self) -> Dict[str, Any]:
        """Get safety system statistics"""
        if not self.safety_history:
            return {"message": "No safety decisions recorded"}
        
        total_decisions = len(self.safety_history)
        approved_operations = sum(1 for entry in self.safety_history if entry["approved"])
        dangerous_operations = sum(1 for entry in self.safety_history 
                                 if entry["safety_level"] == "dangerous")
        
        risk_factor_counts = {}
        for entry in self.safety_history:
            for risk in entry["risk_factors"]:
                risk_factor_counts[risk] = risk_factor_counts.get(risk, 0) + 1
        
        return {
            "total_safety_checks": total_decisions,
            "approval_rate": approved_operations / total_decisions if total_decisions > 0 else 0,
            "dangerous_operations_blocked": dangerous_operations,
            "common_risk_factors": dict(sorted(risk_factor_counts.items(), 
                                             key=lambda x: x[1], reverse=True)[:5])
        }

# Global instance for easy access
safety_controller = SafetyController()

def analyze_safety(tool_name: str, args: Dict[str, Any]) -> SafetyAnalysis:
    """Convenience function for safety analysis"""
    return safety_controller.analyze_operation_safety(tool_name, args)

def perform_safe_dry_run(tool_name: str, args: Dict[str, Any]) -> DryRunResult:
    """Convenience function for dry-run operations"""
    return safety_controller.perform_dry_run(tool_name, args)