"""
Windows Path Resolver for ZenoAI

Handles path resolution, validation, and tool routing for Windows systems.
Automatically detects whether paths are files or directories and routes to appropriate tools.
"""

import os
import pathlib
from typing import Tuple, Optional, Dict, Any, List
from enum import Enum
from dataclasses import dataclass

class PathType(Enum):
    FILE = "file"
    DIRECTORY = "directory" 
    NON_EXISTENT = "non_existent"
    INVALID = "invalid"

class ToolRecommendation(Enum):
    FS_READ = "fs_read"
    SHELL_DIR = "shell_run_dir"
    FS_WRITE = "fs_write"
    FIND_FILES = "find_files"
    GREP_SEARCH = "grep_search"

@dataclass
class PathAnalysis:
    """Analysis result for a given path"""
    original_path: str
    normalized_path: str
    path_type: PathType
    exists: bool
    is_accessible: bool
    recommended_tool: ToolRecommendation
    suggested_args: Dict[str, Any]
    error_message: Optional[str] = None

class WindowsPathResolver:
    """Resolves and analyzes Windows paths for optimal tool usage"""
    
    def __init__(self):
        self.workspace_path = pathlib.Path.cwd() / "workspace"
    
    def analyze_path(self, path_input: str, intended_operation: str = "read") -> PathAnalysis:
        """
        Analyze a path input and recommend the best tool and arguments.
        
        Args:
            path_input: The path string from user input
            intended_operation: What the user wants to do ("read", "write", "list", "search")
        """
        try:
            # Normalize the path
            normalized_path = self._normalize_path(path_input)
            
            # Check if path exists and determine type
            path_obj = pathlib.Path(normalized_path)
            exists = path_obj.exists()
            
            if exists:
                if path_obj.is_file():
                    path_type = PathType.FILE
                elif path_obj.is_dir():
                    path_type = PathType.DIRECTORY
                else:
                    path_type = PathType.INVALID
            else:
                path_type = PathType.NON_EXISTENT
            
            # Check accessibility
            is_accessible = self._check_accessibility(path_obj, intended_operation)
            
            # Recommend tool and generate arguments
            recommendation, args = self._recommend_tool_and_args(
                path_obj, path_type, intended_operation, exists
            )
            
            return PathAnalysis(
                original_path=path_input,
                normalized_path=str(path_obj),
                path_type=path_type,
                exists=exists,
                is_accessible=is_accessible,
                recommended_tool=recommendation,
                suggested_args=args
            )
            
        except Exception as e:
            return PathAnalysis(
                original_path=path_input,
                normalized_path=path_input,
                path_type=PathType.INVALID,
                exists=False,
                is_accessible=False,
                recommended_tool=ToolRecommendation.FS_READ,  # Safe default
                suggested_args={},
                error_message=str(e)
            )
    
    def auto_route_path_operation(self, path_input: str, intended_operation: str = "read") -> Tuple[str, Dict[str, Any]]:
        """
        Automatically route a path operation to the best tool.
        Returns (tool_name, tool_args)
        """
        analysis = self.analyze_path(path_input, intended_operation)
        
        if analysis.error_message:
            # Return safe fallback
            return "fs_read", {"path": analysis.original_path}
        
        # Convert recommendation to actual tool name
        tool_name = self._recommendation_to_tool_name(analysis.recommended_tool)
        
        return tool_name, analysis.suggested_args
    
    def _normalize_path(self, path_input: str) -> str:
        """Normalize path input for Windows"""
        # Remove quotes if present
        path_input = path_input.strip('"\'')
        
        # Handle special cases
        if path_input in [".", "./"]:
            return str(self.workspace_path)
        
        # Convert forward slashes to backslashes on Windows
        if os.name == 'nt':
            path_input = path_input.replace('/', '\\')
        
        # Handle relative paths
        if not os.path.isabs(path_input):
            # If it doesn't start with drive letter, make it relative to workspace
            if not (len(path_input) >= 2 and path_input[1] == ':'):
                path_input = str(self.workspace_path / path_input)
        
        # Resolve and normalize
        try:
            return str(pathlib.Path(path_input).resolve())
        except:
            return path_input
    
    def _check_accessibility(self, path_obj: pathlib.Path, operation: str) -> bool:
        """Check if path is accessible for the intended operation"""
        try:
            if operation == "read":
                if path_obj.exists():
                    if path_obj.is_file():
                        return os.access(path_obj, os.R_OK)
                    elif path_obj.is_dir():
                        return os.access(path_obj, os.R_OK | os.X_OK)
                return False
            elif operation == "write":
                if path_obj.exists():
                    return os.access(path_obj, os.W_OK)
                else:
                    # Check if parent directory is writable
                    parent = path_obj.parent
                    return parent.exists() and os.access(parent, os.W_OK)
            else:
                return True  # For search operations, assume accessible
        except:
            return False
    
    def _recommend_tool_and_args(self, path_obj: pathlib.Path, path_type: PathType, 
                                 operation: str, exists: bool) -> Tuple[ToolRecommendation, Dict[str, Any]]:
        """Recommend the best tool and generate arguments"""
        
        path_str = str(path_obj)
        
        # Handle different scenarios
        if operation == "read":
            if path_type == PathType.FILE and exists:
                return ToolRecommendation.FS_READ, {"path": path_str}
            elif path_type == PathType.DIRECTORY and exists:
                return ToolRecommendation.SHELL_DIR, {"cmd": f'dir "{path_str}"', "cwd": str(path_obj.parent)}
            elif path_type == PathType.NON_EXISTENT:
                # Try to determine if this should be a file or directory operation
                if path_str.endswith(('\\', '/')):
                    return ToolRecommendation.SHELL_DIR, {"cmd": f'dir "{path_str}"'}
                else:
                    return ToolRecommendation.FS_READ, {"path": path_str}
        
        elif operation == "write":
            return ToolRecommendation.FS_WRITE, {"path": path_str, "content": "", "allow_overwrite": False}
        
        elif operation == "list":
            if path_type == PathType.DIRECTORY and exists:
                return ToolRecommendation.SHELL_DIR, {"cmd": f'dir "{path_str}"'}
            else:
                return ToolRecommendation.FIND_FILES, {"path": str(path_obj.parent), "pattern": path_obj.name or "*"}
        
        elif operation == "search":
            if path_type == PathType.DIRECTORY and exists:
                return ToolRecommendation.GREP_SEARCH, {"pattern": ".*", "path": path_str}
            else:
                return ToolRecommendation.GREP_SEARCH, {"pattern": ".*", "path": str(path_obj.parent)}
        
        # Default fallback
        return ToolRecommendation.FS_READ, {"path": path_str}
    
    def _recommendation_to_tool_name(self, recommendation: ToolRecommendation) -> str:
        """Convert recommendation enum to actual tool name"""
        mapping = {
            ToolRecommendation.FS_READ: "fs_read",
            ToolRecommendation.SHELL_DIR: "shell_run",
            ToolRecommendation.FS_WRITE: "fs_write",
            ToolRecommendation.FIND_FILES: "find_files",
            ToolRecommendation.GREP_SEARCH: "grep_search"
        }
        return mapping.get(recommendation, "fs_read")
    
    def suggest_path_corrections(self, path_input: str) -> List[str]:
        """Suggest corrections for invalid or non-existent paths"""
        suggestions = []
        
        try:
            path_obj = pathlib.Path(self._normalize_path(path_input))
            
            if not path_obj.exists():
                # Try parent directory
                parent = path_obj.parent
                if parent.exists():
                    suggestions.append(f"Try parent directory: {parent}")
                
                # Look for similar names in parent directory
                if parent.exists():
                    try:
                        for item in parent.iterdir():
                            if self._is_similar_name(path_obj.name, item.name):
                                suggestions.append(f"Did you mean: {item}")
                    except:
                        pass
                
                # Suggest workspace-relative path
                workspace_relative = self.workspace_path / path_obj.name
                if workspace_relative.exists():
                    suggestions.append(f"Found in workspace: {workspace_relative}")
        
        except:
            pass
        
        return suggestions[:5]  # Limit suggestions
    
    def _is_similar_name(self, name1: str, name2: str) -> bool:
        """Check if two names are similar (basic implementation)"""
        name1, name2 = name1.lower(), name2.lower()
        
        # Exact match
        if name1 == name2:
            return True
        
        # Check if one is contained in the other
        if name1 in name2 or name2 in name1:
            return True
        
        # Check for similar length and partial match
        if abs(len(name1) - len(name2)) <= 2:
            common_chars = set(name1) & set(name2)
            if len(common_chars) >= min(len(name1), len(name2)) * 0.7:
                return True
        
        return False
    
    def get_safe_quoted_path(self, path: str) -> str:
        """Return a safely quoted path for shell commands"""
        normalized = self._normalize_path(path)
        
        # Always quote paths that contain spaces or special characters
        if ' ' in normalized or any(char in normalized for char in ['&', '(', ')', '^', '%']):
            return f'"{normalized}"'
        
        return normalized
    
    def validate_path_for_operation(self, path: str, operation: str) -> Tuple[bool, str]:
        """
        Validate if a path is safe for the intended operation.
        Returns (is_valid, error_message)
        """
        try:
            analysis = self.analyze_path(path, operation)
            
            if analysis.error_message:
                return False, analysis.error_message
            
            if not analysis.is_accessible:
                return False, f"Path is not accessible for {operation} operation"
            
            # Check for potentially dangerous operations
            if operation == "write":
                path_obj = pathlib.Path(analysis.normalized_path)
                
                # Prevent writing to system directories
                system_dirs = ['C:\\Windows', 'C:\\Program Files', 'C:\\Program Files (x86)']
                for sys_dir in system_dirs:
                    try:
                        path_obj.relative_to(sys_dir)
                        return False, f"Cannot write to system directory: {sys_dir}"
                    except ValueError:
                        pass  # Not under system directory, which is good
            
            return True, ""
            
        except Exception as e:
            return False, f"Path validation error: {str(e)}"

# Global instance for easy access
path_resolver = WindowsPathResolver()

def auto_resolve_path_operation(path: str, operation: str = "read") -> Tuple[str, Dict[str, Any]]:
    """
    Convenience function to automatically resolve path operations.
    Returns (tool_name, tool_args)
    """
    return path_resolver.auto_route_path_operation(path, operation)

def safe_quote_path(path: str) -> str:
    """Convenience function to safely quote paths"""
    return path_resolver.get_safe_quoted_path(path)

def validate_path_safety(path: str, operation: str) -> Tuple[bool, str]:
    """Convenience function to validate path safety"""
    return path_resolver.validate_path_for_operation(path, operation)