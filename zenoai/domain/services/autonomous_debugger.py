"""
Autonomous Code Debugger for ZenoAI

Provides intelligent code analysis, error detection, and automatic fixing
capabilities that work autonomously without requiring user prompts.
"""

import ast
import re
import json
import time
import traceback
from typing import Dict, Any, List, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

# Simplified imports to avoid circular dependencies
import os
import sys
from pathlib import Path

# Add parent directories to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir.parent.parent))

try:
    from infrastructure.llm.client import chat
    from domain.services.agent_service import orchestrator, ExecutionResult, ExecutionStatus
except ImportError:
    # Fallback - we'll work without these dependencies for basic analysis
    orchestrator = None
    ExecutionResult = None
    ExecutionStatus = None
    chat = None

class IssueType(Enum):
    SYNTAX_ERROR = "syntax_error"
    IMPORT_ERROR = "import_error"
    TYPE_ERROR = "type_error"
    LOGIC_ERROR = "logic_error"
    PERFORMANCE_ISSUE = "performance_issue"
    SECURITY_VULNERABILITY = "security_vulnerability"
    CODE_SMELL = "code_smell"
    MISSING_DOCSTRING = "missing_docstring"
    UNUSED_VARIABLE = "unused_variable"
    DEAD_CODE = "dead_code"

class IssueSeverity(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

@dataclass
class CodeIssue:
    """Represents a detected code issue"""
    issue_type: IssueType
    severity: IssueSeverity
    message: str
    file_path: str
    line_number: int
    column: Optional[int] = None
    suggested_fix: Optional[str] = None
    confidence: float = 0.0
    context: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.context is None:
            self.context = {}

@dataclass
class AnalysisResult:
    """Result of autonomous code analysis"""
    file_path: str
    issues: List[CodeIssue]
    execution_time: float
    lines_analyzed: int
    auto_fixes_applied: int = 0
    
class AutonomousCodeDebugger:
    """Intelligent code debugger that works autonomously"""
    
    def __init__(self, enable_auto_fix: bool = True, enable_llm_analysis: bool = True):
        self.enable_auto_fix = enable_auto_fix
        self.enable_llm_analysis = enable_llm_analysis
        self.analysis_history: List[AnalysisResult] = []
        
        # Pattern matchers for common issues
        self.error_patterns = {
            IssueType.IMPORT_ERROR: [
                r"ModuleNotFoundError: No module named '([^']+)'",
                r"ImportError: cannot import name '([^']+)'",
                r"from\s+([^\s]+)\s+import\s+([^\s,]+)"
            ],
            IssueType.SYNTAX_ERROR: [
                r"SyntaxError: (.+)",
                r"IndentationError: (.+)",
                r"TabError: (.+)"
            ],
            IssueType.UNUSED_VARIABLE: [
                r"^(\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*.*$"
            ],
            IssueType.SECURITY_VULNERABILITY: [
                r"eval\s*\(",
                r"exec\s*\(",
                r"os\.system\s*\(",
                r"subprocess\.call\s*\([^)]*shell\s*=\s*True"
            ]
        }
        
        # Auto-fix patterns
        self.auto_fixes = {
            "missing_import": {
                "json": "import json",
                "os": "import os",
                "sys": "import sys",
                "re": "import re",
                "time": "import time",
                "pathlib": "from pathlib import Path",
                "typing": "from typing import Dict, Any, List, Optional"
            },
            "common_typos": {
                "lenght": "length",
                "widht": "width",
                "heigth": "height",
                "recieve": "receive",
                "seperate": "separate"
            }
        }
    
    def analyze_file_autonomous(self, file_path: str) -> AnalysisResult:
        """Autonomously analyze a Python file for issues"""
        start_time = time.time()
        
        try:
            # Read file content directly if orchestrator not available
            if orchestrator and ExecutionStatus:
                read_result = orchestrator.execute_tool("fs_read", {"path": file_path})
                
                if read_result.status != ExecutionStatus.SUCCESS:
                    return AnalysisResult(
                        file_path=file_path,
                        issues=[CodeIssue(
                            issue_type=IssueType.SYNTAX_ERROR,
                            severity=IssueSeverity.HIGH,
                            message=f"Could not read file: {read_result.error_message}",
                            file_path=file_path,
                            line_number=1
                        )],
                        execution_time=time.time() - start_time,
                        lines_analyzed=0
                    )
                
                content = read_result.output.get("content", "")
            else:
                # Direct file reading fallback
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            lines = content.split('\n')
            issues = []
            
            # 1. Static analysis using AST
            ast_issues = self._analyze_with_ast(content, file_path)
            issues.extend(ast_issues)
            
            # 2. Pattern-based analysis
            pattern_issues = self._analyze_with_patterns(content, file_path)
            issues.extend(pattern_issues)
            
            # 3. Code quality analysis
            quality_issues = self._analyze_code_quality(content, file_path)
            issues.extend(quality_issues)
            
            # 4. LLM-based deep analysis (if enabled)
            if self.enable_llm_analysis and content.strip():
                llm_issues = self._analyze_with_llm(content, file_path)
                issues.extend(llm_issues)
            
            # 5. Apply automatic fixes if enabled
            auto_fixes_count = 0
            if self.enable_auto_fix and issues:
                auto_fixes_count = self._apply_automatic_fixes(file_path, content, issues)
            
            execution_time = time.time() - start_time
            result = AnalysisResult(
                file_path=file_path,
                issues=issues,
                execution_time=execution_time,
                lines_analyzed=len(lines),
                auto_fixes_applied=auto_fixes_count
            )
            
            self.analysis_history.append(result)
            return result
            
        except Exception as e:
            return AnalysisResult(
                file_path=file_path,
                issues=[CodeIssue(
                    issue_type=IssueType.SYNTAX_ERROR,
                    severity=IssueSeverity.CRITICAL,
                    message=f"Analysis failed: {str(e)}",
                    file_path=file_path,
                    line_number=1
                )],
                execution_time=time.time() - start_time,
                lines_analyzed=0
            )
    
    def _analyze_with_ast(self, content: str, file_path: str) -> List[CodeIssue]:
        """Analyze code using Python AST parser"""
        issues = []
        
        try:
            tree = ast.parse(content)
            
            # Collect all names for unused variable detection
            assigned_names = set()
            used_names = set()
            
            for node in ast.walk(tree):
                # Check for unused variables
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            assigned_names.add(target.id)
                
                elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    used_names.add(node.id)
                
                # Check for potential security issues
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        if node.func.id in ['eval', 'exec']:
                            issues.append(CodeIssue(
                                issue_type=IssueType.SECURITY_VULNERABILITY,
                                severity=IssueSeverity.HIGH,
                                message=f"Dangerous use of {node.func.id}()",
                                file_path=file_path,
                                line_number=node.lineno,
                                column=node.col_offset,
                                suggested_fix="Consider safer alternatives"
                            ))
                
                # Check for missing docstrings
                elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    if not ast.get_docstring(node):
                        issues.append(CodeIssue(
                            issue_type=IssueType.MISSING_DOCSTRING,
                            severity=IssueSeverity.LOW,
                            message=f"{type(node).__name__} '{node.name}' missing docstring",
                            file_path=file_path,
                            line_number=node.lineno,
                            suggested_fix=f'Add docstring: """Description of {node.name}"""'
                        ))
            
            # Find unused variables
            unused_vars = assigned_names - used_names
            for var in unused_vars:
                if not var.startswith('_'):  # Ignore private variables
                    issues.append(CodeIssue(
                        issue_type=IssueType.UNUSED_VARIABLE,
                        severity=IssueSeverity.MEDIUM,
                        message=f"Variable '{var}' assigned but never used",
                        file_path=file_path,
                        line_number=1,  # Would need more complex tracking for exact line
                        suggested_fix=f"Remove unused variable '{var}' or prefix with '_'"
                    ))
                        
        except SyntaxError as e:
            issues.append(CodeIssue(
                issue_type=IssueType.SYNTAX_ERROR,
                severity=IssueSeverity.CRITICAL,
                message=f"Syntax error: {e.msg}",
                file_path=file_path,
                line_number=e.lineno or 1,
                column=e.offset,
                suggested_fix="Fix syntax error"
            ))
        
        return issues
    
    def _analyze_with_patterns(self, content: str, file_path: str) -> List[CodeIssue]:
        """Analyze code using regex patterns"""
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # Check for import errors
            if re.match(r'^\s*from\s+\S+\s+import\s+', line) or re.match(r'^\s*import\s+', line):
                # Extract module name
                module_match = re.search(r'import\s+([a-zA-Z_][a-zA-Z0-9_.]*)', line)
                if module_match:
                    module = module_match.group(1).split('.')[0]
                    # Check if it's a standard library or common third-party module
                    if module not in ['os', 'sys', 're', 'json', 'time', 'pathlib', 'typing']:
                        issues.append(CodeIssue(
                            issue_type=IssueType.IMPORT_ERROR,
                            severity=IssueSeverity.MEDIUM,
                            message=f"Potentially missing module: {module}",
                            file_path=file_path,
                            line_number=line_num,
                            suggested_fix=f"Ensure {module} is installed: pip install {module}"
                        ))
            
            # Check for performance issues
            if 'for' in line and 'in range(len(' in line:
                issues.append(CodeIssue(
                    issue_type=IssueType.PERFORMANCE_ISSUE,
                    severity=IssueSeverity.LOW,
                    message="Inefficient loop pattern detected",
                    file_path=file_path,
                    line_number=line_num,
                    suggested_fix="Use enumerate() or iterate directly over the collection"
                ))
            
            # Check for code smells
            if line.strip().endswith('pass') and len(line.strip()) == 4:
                issues.append(CodeIssue(
                    issue_type=IssueType.CODE_SMELL,
                    severity=IssueSeverity.LOW,
                    message="Empty pass statement",
                    file_path=file_path,
                    line_number=line_num,
                    suggested_fix="Implement the function body or add a TODO comment"
                ))
        
        return issues
    
    def _analyze_code_quality(self, content: str, file_path: str) -> List[CodeIssue]:
        """Analyze code quality metrics"""
        issues = []
        lines = content.split('\n')
        
        # Check line length
        for line_num, line in enumerate(lines, 1):
            if len(line) > 100:  # PEP 8 recommends 79, but 100 is more practical
                issues.append(CodeIssue(
                    issue_type=IssueType.CODE_SMELL,
                    severity=IssueSeverity.LOW,
                    message=f"Line too long ({len(line)} characters)",
                    file_path=file_path,
                    line_number=line_num,
                    suggested_fix="Split long line into multiple lines"
                ))
        
        # Check for complex functions (simple heuristic: too many lines)
        function_starts = []
        current_function = None
        indent_level = 0
        
        for line_num, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith('def '):
                if current_function:
                    length = line_num - current_function['start']
                    if length > 50:  # Function longer than 50 lines
                        issues.append(CodeIssue(
                            issue_type=IssueType.CODE_SMELL,
                            severity=IssueSeverity.MEDIUM,
                            message=f"Function '{current_function['name']}' is too long ({length} lines)",
                            file_path=file_path,
                            line_number=current_function['start'],
                            suggested_fix="Consider breaking into smaller functions"
                        ))
                
                func_name = stripped.split('(')[0].replace('def ', '')
                current_function = {'name': func_name, 'start': line_num}
        
        return issues
    
    def _analyze_with_llm(self, content: str, file_path: str) -> List[CodeIssue]:
        """Use LLM for deep code analysis"""
        try:
            analysis_prompt = f"""
Analyze this Python code for potential issues, bugs, and improvements:

File: {file_path}
Code:
```python
{content[:2000]}  # Limit content for token efficiency
```

Identify:
1. Logic errors or potential bugs
2. Performance optimizations
3. Security vulnerabilities  
4. Code maintainability issues
5. Best practice violations

Return analysis in JSON format:
{{
    "issues": [
        {{
            "type": "logic_error|performance_issue|security_vulnerability|code_smell",
            "severity": "critical|high|medium|low", 
            "message": "description",
            "line": number,
            "fix": "suggested fix"
        }}
    ]
}}
"""
            
            response = chat([{"role": "user", "content": analysis_prompt}], max_tokens=800)
            content_response = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # Extract JSON
            json_match = re.search(r'\{.*\}', content_response, re.DOTALL)
            if json_match:
                analysis_data = json.loads(json_match.group())
                issues = []
                
                for issue_data in analysis_data.get("issues", []):
                    issue_type_map = {
                        "logic_error": IssueType.LOGIC_ERROR,
                        "performance_issue": IssueType.PERFORMANCE_ISSUE,
                        "security_vulnerability": IssueType.SECURITY_VULNERABILITY,
                        "code_smell": IssueType.CODE_SMELL
                    }
                    
                    severity_map = {
                        "critical": IssueSeverity.CRITICAL,
                        "high": IssueSeverity.HIGH,
                        "medium": IssueSeverity.MEDIUM,
                        "low": IssueSeverity.LOW
                    }
                    
                    issues.append(CodeIssue(
                        issue_type=issue_type_map.get(issue_data.get("type"), IssueType.CODE_SMELL),
                        severity=severity_map.get(issue_data.get("severity"), IssueSeverity.MEDIUM),
                        message=issue_data.get("message", "Unknown issue"),
                        file_path=file_path,
                        line_number=issue_data.get("line", 1),
                        suggested_fix=issue_data.get("fix"),
                        confidence=0.8  # LLM analysis has high confidence
                    ))
                
                return issues
                
        except Exception as e:
            # LLM analysis failed, return empty list
            pass
        
        return []
    
    def _apply_automatic_fixes(self, file_path: str, content: str, issues: List[CodeIssue]) -> int:
        """Apply automatic fixes for detected issues"""
        fixes_applied = 0
        modified_content = content
        
        # Sort issues by line number (descending) to avoid line number shifting
        issues_sorted = sorted([i for i in issues if i.suggested_fix], 
                             key=lambda x: x.line_number, reverse=True)
        
        for issue in issues_sorted:
            if issue.issue_type == IssueType.IMPORT_ERROR and issue.confidence > 0.7:
                # Try to add missing import
                lines = modified_content.split('\n')
                
                # Extract module name from the error message
                module_match = re.search(r"module: (\w+)", issue.message)
                if module_match:
                    module = module_match.group(1)
                    if module in self.auto_fixes["missing_import"]:
                        import_line = self.auto_fixes["missing_import"][module]
                        
                        # Add import at the beginning (after existing imports)
                        insert_line = 0
                        for i, line in enumerate(lines):
                            if line.strip().startswith(('import ', 'from ')):
                                insert_line = i + 1
                        
                        lines.insert(insert_line, import_line)
                        modified_content = '\n'.join(lines)
                        fixes_applied += 1
            
            elif issue.issue_type == IssueType.CODE_SMELL and "pass statement" in issue.message:
                # Replace empty pass with TODO comment
                lines = modified_content.split('\n')
                if issue.line_number <= len(lines):
                    line = lines[issue.line_number - 1]
                    if line.strip() == 'pass':
                        indentation = len(line) - len(line.lstrip())
                        lines[issue.line_number - 1] = ' ' * indentation + '# TODO: Implement this function'
                        modified_content = '\n'.join(lines)
                        fixes_applied += 1
        
        # Write back the modified content if any fixes were applied
        if fixes_applied > 0:
            if orchestrator and ExecutionStatus:
                write_result = orchestrator.execute_tool("fs_write", {
                    "path": file_path,
                    "content": modified_content,
                    "allow_overwrite": True
                })
                
                if write_result.status != ExecutionStatus.SUCCESS:
                    fixes_applied = 0  # Reset if write failed
            else:
                # Direct file writing fallback
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(modified_content)
                except Exception:
                    fixes_applied = 0  # Reset if write failed
        
        return fixes_applied
    
    def analyze_project_autonomous(self, project_path: str = ".") -> Dict[str, AnalysisResult]:
        """Autonomously analyze an entire project"""
        
        # Find all Python files
        if orchestrator and ExecutionStatus:
            find_result = orchestrator.execute_tool("find_files", {
                "pattern": "*.py",
                "path": project_path
            })
            
            if find_result.status != ExecutionStatus.SUCCESS:
                return {}
            
            files = find_result.output.get("files", [])
        else:
            # Direct file finding fallback
            files = []
            project_dir = Path(project_path)
            for py_file in project_dir.rglob("*.py"):
                files.append(str(py_file))
        
        results = {}
        
        for file_path in files:
            # Skip __pycache__ and .pyc files
            if "__pycache__" not in file_path and not file_path.endswith(".pyc"):
                result = self.analyze_file_autonomous(file_path)
                results[file_path] = result
        
        return results
    
    def get_summary_report(self) -> Dict[str, Any]:
        """Generate a summary report of all analyses"""
        if not self.analysis_history:
            return {"message": "No analyses performed yet"}
        
        total_files = len(self.analysis_history)
        total_issues = sum(len(result.issues) for result in self.analysis_history)
        total_fixes = sum(result.auto_fixes_applied for result in self.analysis_history)
        
        issue_types = {}
        severity_counts = {}
        
        for result in self.analysis_history:
            for issue in result.issues:
                issue_types[issue.issue_type.value] = issue_types.get(issue.issue_type.value, 0) + 1
                severity_counts[issue.severity.value] = severity_counts.get(issue.severity.value, 0) + 1
        
        return {
            "files_analyzed": total_files,
            "total_issues_found": total_issues,
            "auto_fixes_applied": total_fixes,
            "issue_breakdown": issue_types,
            "severity_breakdown": severity_counts,
            "avg_issues_per_file": total_issues / total_files if total_files > 0 else 0,
            "most_common_issue": max(issue_types.items(), key=lambda x: x[1])[0] if issue_types else None
        }

# Global instance
autonomous_debugger = AutonomousCodeDebugger()

def analyze_and_fix_code(file_path: str) -> AnalysisResult:
    """Convenience function for autonomous code analysis and fixing"""
    return autonomous_debugger.analyze_file_autonomous(file_path)

def analyze_project() -> Dict[str, AnalysisResult]:
    """Convenience function for project-wide analysis"""
    return autonomous_debugger.analyze_project_autonomous()