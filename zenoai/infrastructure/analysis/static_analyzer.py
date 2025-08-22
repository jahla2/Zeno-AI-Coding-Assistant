"""
Static Analysis Module - Language detection, syntax parsing, and dependency analysis
"""

import ast
import re
import json
from pathlib import Path
from typing import Dict, List, Set, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum


class LanguageType(Enum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    CPP = "cpp"
    CSHARP = "csharp"
    GO = "go"
    RUST = "rust"
    UNKNOWN = "unknown"


@dataclass
class SyntaxNode:
    """Represents a node in the syntax tree"""
    type: str
    name: str
    line: int
    column: int
    children: List['SyntaxNode']
    metadata: Dict[str, Any]


@dataclass
class DependencyInfo:
    """Information about a dependency"""
    name: str
    type: str  # 'import', 'require', 'include'
    source: str
    line: int
    is_local: bool
    is_standard_library: bool


@dataclass
class AnalysisResult:
    """Result of static analysis"""
    language: LanguageType
    syntax_tree: Optional[SyntaxNode]
    dependencies: List[DependencyInfo]
    functions: List[Dict[str, Any]]
    classes: List[Dict[str, Any]]
    variables: List[Dict[str, Any]]
    imports: List[Dict[str, Any]]
    exports: List[Dict[str, Any]]
    complexity_metrics: Dict[str, int]
    quality_issues: List[Dict[str, Any]]
    error_info: Optional[Dict[str, Any]]


class StaticAnalyzer:
    """Performs static analysis on source code files"""
    
    LANGUAGE_EXTENSIONS = {
        '.py': LanguageType.PYTHON,
        '.js': LanguageType.JAVASCRIPT,
        '.ts': LanguageType.TYPESCRIPT,
        '.jsx': LanguageType.JAVASCRIPT,
        '.tsx': LanguageType.TYPESCRIPT,
        '.java': LanguageType.JAVA,
        '.cpp': LanguageType.CPP,
        '.cc': LanguageType.CPP,
        '.cxx': LanguageType.CPP,
        '.c': LanguageType.CPP,
        '.h': LanguageType.CPP,
        '.hpp': LanguageType.CPP,
        '.cs': LanguageType.CSHARP,
        '.go': LanguageType.GO,
        '.rs': LanguageType.RUST,
    }
    
    STANDARD_LIBRARIES = {
        LanguageType.PYTHON: {
            'os', 'sys', 'json', 'datetime', 're', 'collections', 'itertools',
            'functools', 'pathlib', 'urllib', 'http', 'socket', 'threading',
            'multiprocessing', 'asyncio', 'logging', 'unittest', 'pytest'
        },
        LanguageType.JAVASCRIPT: {
            'fs', 'path', 'url', 'util', 'events', 'stream', 'buffer',
            'crypto', 'os', 'process', 'child_process', 'cluster', 'http',
            'https', 'net', 'tls', 'dgram', 'dns', 'querystring'
        },
        LanguageType.TYPESCRIPT: {
            'fs', 'path', 'url', 'util', 'events', 'stream', 'buffer',
            'crypto', 'os', 'process', 'child_process', 'cluster', 'http',
            'https', 'net', 'tls', 'dgram', 'dns', 'querystring'
        }
    }
    
    def __init__(self):
        self.analysis_cache: Dict[str, AnalysisResult] = {}
    
    def analyze_file(self, file_path: str, content: Optional[str] = None) -> AnalysisResult:
        """Perform complete static analysis on a file"""
        path = Path(file_path)
        
        # Check cache
        cache_key = f"{file_path}:{path.stat().st_mtime if path.exists() else 0}"
        if cache_key in self.analysis_cache:
            return self.analysis_cache[cache_key]
        
        # Read content if not provided
        if content is None:
            if not path.exists():
                return self._create_error_result("File not found")
            try:
                content = path.read_text(encoding='utf-8', errors='replace')
            except Exception as e:
                return self._create_error_result(f"Failed to read file: {str(e)}")
        
        # Detect language
        language = self.detect_language(file_path, content)
        
        # Perform analysis based on language
        result = self._analyze_by_language(content, language, file_path)
        
        # Cache result
        self.analysis_cache[cache_key] = result
        return result
    
    def detect_language(self, file_path: str, content: str) -> LanguageType:
        """Detect programming language from file extension and content"""
        path = Path(file_path)
        extension = path.suffix.lower()
        
        # Check by extension first
        if extension in self.LANGUAGE_EXTENSIONS:
            return self.LANGUAGE_EXTENSIONS[extension]
        
        # Fallback to content analysis
        return self._detect_by_content(content)
    
    def _detect_by_content(self, content: str) -> LanguageType:
        """Detect language by analyzing content patterns"""
        lines = content.split('\n')[:50]  # Check first 50 lines
        
        indicators = {
            LanguageType.PYTHON: [
                r'^\s*def\s+\w+\s*\(',
                r'^\s*class\s+\w+\s*:',
                r'^\s*import\s+\w+',
                r'^\s*from\s+\w+\s+import',
                r'if\s+__name__\s*==\s*[\'"]__main__[\'"]:'
            ],
            LanguageType.JAVASCRIPT: [
                r'^\s*function\s+\w+\s*\(',
                r'^\s*const\s+\w+\s*=',
                r'^\s*var\s+\w+\s*=',
                r'^\s*let\s+\w+\s*=',
                r'require\s*\(',
                r'module\.exports',
                r'console\.log'
            ],
            LanguageType.TYPESCRIPT: [
                r'^\s*interface\s+\w+',
                r'^\s*type\s+\w+\s*=',
                r':\s*\w+\s*=',
                r'<\w+>',
                r'export\s+interface',
                r'export\s+type'
            ],
            LanguageType.JAVA: [
                r'^\s*public\s+class\s+\w+',
                r'^\s*package\s+[\w\.]+',
                r'^\s*import\s+[\w\.]+',
                r'public\s+static\s+void\s+main',
                r'System\.out\.print'
            ]
        }
        
        scores = {lang: 0 for lang in indicators}
        
        for line in lines:
            for lang, patterns in indicators.items():
                for pattern in patterns:
                    if re.search(pattern, line):
                        scores[lang] += 1
        
        # Return language with highest score
        if max(scores.values()) > 0:
            return max(scores, key=scores.get)
        
        return LanguageType.UNKNOWN
    
    def _analyze_by_language(self, content: str, language: LanguageType, file_path: str) -> AnalysisResult:
        """Perform language-specific analysis"""
        try:
            if language == LanguageType.PYTHON:
                return self._analyze_python(content, file_path)
            elif language in [LanguageType.JAVASCRIPT, LanguageType.TYPESCRIPT]:
                return self._analyze_javascript(content, file_path, language)
            elif language == LanguageType.JAVA:
                return self._analyze_java(content, file_path)
            else:
                return self._analyze_generic(content, file_path, language)
        except Exception as e:
            return self._create_error_result(f"Analysis failed: {str(e)}")
    
    def _analyze_python(self, content: str, file_path: str) -> AnalysisResult:
        """Analyze Python code"""
        try:
            tree = ast.parse(content)
            syntax_tree = self._build_ast_tree(tree)
            
            dependencies = self._extract_python_dependencies(tree)
            functions = self._extract_python_functions(tree)
            classes = self._extract_python_classes(tree)
            variables = self._extract_python_variables(tree)
            imports = self._extract_python_imports(tree)
            exports = self._extract_python_exports(tree)
            
            complexity_metrics = self._calculate_python_complexity(tree)
            quality_issues = self._detect_python_quality_issues(tree, content)
            
            return AnalysisResult(
                language=LanguageType.PYTHON,
                syntax_tree=syntax_tree,
                dependencies=dependencies,
                functions=functions,
                classes=classes,
                variables=variables,
                imports=imports,
                exports=exports,
                complexity_metrics=complexity_metrics,
                quality_issues=quality_issues,
                error_info=None
            )
            
        except SyntaxError as e:
            return AnalysisResult(
                language=LanguageType.PYTHON,
                syntax_tree=None,
                dependencies=[],
                functions=[],
                classes=[],
                variables=[],
                imports=[],
                exports=[],
                complexity_metrics={},
                quality_issues=[],
                error_info={
                    'type': 'SyntaxError',
                    'message': str(e),
                    'line': e.lineno,
                    'column': e.offset
                }
            )
    
    def _analyze_javascript(self, content: str, file_path: str, language: LanguageType) -> AnalysisResult:
        """Analyze JavaScript/TypeScript code using regex patterns"""
        dependencies = self._extract_js_dependencies(content)
        functions = self._extract_js_functions(content)
        classes = self._extract_js_classes(content)
        variables = self._extract_js_variables(content)
        imports = self._extract_js_imports(content)
        exports = self._extract_js_exports(content)
        
        complexity_metrics = self._calculate_js_complexity(content)
        quality_issues = self._detect_js_quality_issues(content)
        
        return AnalysisResult(
            language=language,
            syntax_tree=None,  # Would need a JS parser for full AST
            dependencies=dependencies,
            functions=functions,
            classes=classes,
            variables=variables,
            imports=imports,
            exports=exports,
            complexity_metrics=complexity_metrics,
            quality_issues=quality_issues,
            error_info=None
        )
    
    def _analyze_java(self, content: str, file_path: str) -> AnalysisResult:
        """Analyze Java code using regex patterns"""
        dependencies = self._extract_java_dependencies(content)
        functions = self._extract_java_methods(content)
        classes = self._extract_java_classes(content)
        variables = self._extract_java_fields(content)
        imports = self._extract_java_imports(content)
        exports = []  # Java doesn't have explicit exports like JS
        
        complexity_metrics = self._calculate_java_complexity(content)
        quality_issues = self._detect_java_quality_issues(content)
        
        return AnalysisResult(
            language=LanguageType.JAVA,
            syntax_tree=None,
            dependencies=dependencies,
            functions=functions,
            classes=classes,
            variables=variables,
            imports=imports,
            exports=exports,
            complexity_metrics=complexity_metrics,
            quality_issues=quality_issues,
            error_info=None
        )
    
    def _analyze_generic(self, content: str, file_path: str, language: LanguageType) -> AnalysisResult:
        """Generic analysis for unsupported languages"""
        lines = content.split('\n')
        
        return AnalysisResult(
            language=language,
            syntax_tree=None,
            dependencies=[],
            functions=[],
            classes=[],
            variables=[],
            imports=[],
            exports=[],
            complexity_metrics={
                'lines_of_code': len([l for l in lines if l.strip()]),
                'total_lines': len(lines)
            },
            quality_issues=[],
            error_info=None
        )
    
    def _build_ast_tree(self, node: ast.AST, parent: Optional[SyntaxNode] = None) -> SyntaxNode:
        """Build syntax tree from Python AST"""
        node_type = type(node).__name__
        name = getattr(node, 'name', '') or getattr(node, 'id', '') or str(node_type)
        line = getattr(node, 'lineno', 0)
        column = getattr(node, 'col_offset', 0)
        
        syntax_node = SyntaxNode(
            type=node_type,
            name=name,
            line=line,
            column=column,
            children=[],
            metadata={}
        )
        
        # Add relevant metadata
        if isinstance(node, ast.FunctionDef):
            syntax_node.metadata['args'] = [arg.arg for arg in node.args.args]
            syntax_node.metadata['decorators'] = [ast.dump(d) for d in node.decorator_list]
        elif isinstance(node, ast.ClassDef):
            syntax_node.metadata['bases'] = [ast.dump(base) for base in node.bases]
        
        # Build children
        for child in ast.iter_child_nodes(node):
            child_node = self._build_ast_tree(child, syntax_node)
            syntax_node.children.append(child_node)
        
        return syntax_node
    
    def _extract_python_dependencies(self, tree: ast.AST) -> List[DependencyInfo]:
        """Extract dependency information from Python AST"""
        dependencies = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    dependencies.append(DependencyInfo(
                        name=alias.name,
                        type='import',
                        source=alias.name,
                        line=node.lineno,
                        is_local=alias.name.startswith('.'),
                        is_standard_library=alias.name in self.STANDARD_LIBRARIES.get(LanguageType.PYTHON, set())
                    ))
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                for alias in node.names:
                    dependencies.append(DependencyInfo(
                        name=alias.name,
                        type='from_import',
                        source=module,
                        line=node.lineno,
                        is_local=module.startswith('.'),
                        is_standard_library=module in self.STANDARD_LIBRARIES.get(LanguageType.PYTHON, set())
                    ))
        
        return dependencies
    
    def _extract_python_functions(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract function information from Python AST"""
        functions = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append({
                    'name': node.name,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'args': [arg.arg for arg in node.args.args],
                    'decorators': [ast.dump(d) for d in node.decorator_list],
                    'is_async': isinstance(node, ast.AsyncFunctionDef),
                    'is_method': self._is_method(node),
                    'docstring': ast.get_docstring(node),
                    'complexity': self._calculate_function_complexity(node)
                })
        
        return functions
    
    def _extract_python_classes(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract class information from Python AST"""
        classes = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods = []
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        methods.append({
                            'name': item.name,
                            'line': item.lineno,
                            'is_async': isinstance(item, ast.AsyncFunctionDef),
                            'args': [arg.arg for arg in item.args.args]
                        })
                
                classes.append({
                    'name': node.name,
                    'line': node.lineno,
                    'column': node.col_offset,
                    'bases': [ast.dump(base) for base in node.bases],
                    'decorators': [ast.dump(d) for d in node.decorator_list],
                    'methods': methods,
                    'docstring': ast.get_docstring(node)
                })
        
        return classes
    
    def _extract_python_variables(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract variable information from Python AST"""
        variables = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        variables.append({
                            'name': target.id,
                            'line': node.lineno,
                            'column': node.col_offset,
                            'type': 'assignment',
                            'scope': self._determine_scope(node)
                        })
        
        return variables
    
    def _extract_python_imports(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract import statements from Python AST"""
        imports = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        'type': 'import',
                        'name': alias.name,
                        'alias': alias.asname,
                        'line': node.lineno
                    })
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    imports.append({
                        'type': 'from_import',
                        'module': node.module,
                        'name': alias.name,
                        'alias': alias.asname,
                        'line': node.lineno
                    })
        
        return imports
    
    def _extract_python_exports(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract exported symbols from Python code"""
        exports = []
        
        # Look for __all__ definition
        for node in ast.walk(tree):
            if (isinstance(node, ast.Assign) and 
                len(node.targets) == 1 and 
                isinstance(node.targets[0], ast.Name) and 
                node.targets[0].id == '__all__'):
                
                if isinstance(node.value, ast.List):
                    for item in node.value.elts:
                        if isinstance(item, ast.Str):
                            exports.append({
                                'name': item.s,
                                'type': 'explicit_export',
                                'line': node.lineno
                            })
        
        # If no __all__, consider public functions and classes as exports
        if not exports:
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    if not node.name.startswith('_'):
                        exports.append({
                            'name': node.name,
                            'type': 'implicit_export',
                            'line': node.lineno
                        })
        
        return exports
    
    def _extract_js_dependencies(self, content: str) -> List[DependencyInfo]:
        """Extract dependencies from JavaScript/TypeScript"""
        dependencies = []
        lines = content.split('\n')
        
        import_patterns = [
            r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]',
            r'import\s+[\'"]([^\'"]+)[\'"]',
            r'const\s+.*?\s*=\s*require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
            r'require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)'
        ]
        
        for i, line in enumerate(lines):
            for pattern in import_patterns:
                matches = re.findall(pattern, line)
                for match in matches:
                    dependencies.append(DependencyInfo(
                        name=match,
                        type='import',
                        source=match,
                        line=i + 1,
                        is_local=match.startswith('./') or match.startswith('../'),
                        is_standard_library=match in self.STANDARD_LIBRARIES.get(LanguageType.JAVASCRIPT, set())
                    ))
        
        return dependencies
    
    def _extract_js_functions(self, content: str) -> List[Dict[str, Any]]:
        """Extract functions from JavaScript/TypeScript"""
        functions = []
        lines = content.split('\n')
        
        patterns = [
            r'^\s*function\s+(\w+)\s*\(',
            r'^\s*const\s+(\w+)\s*=\s*\(',
            r'^\s*const\s+(\w+)\s*=\s*\w+\s*=>',
            r'^\s*(\w+)\s*:\s*function',
            r'^\s*async\s+function\s+(\w+)\s*\(',
            r'^\s*(\w+)\s*\([^)]*\)\s*{'
        ]
        
        for i, line in enumerate(lines):
            for pattern in patterns:
                match = re.search(pattern, line)
                if match:
                    functions.append({
                        'name': match.group(1),
                        'line': i + 1,
                        'is_async': 'async' in line,
                        'is_arrow': '=>' in line,
                        'complexity': 1  # Basic complexity
                    })
        
        return functions
    
    def _extract_js_classes(self, content: str) -> List[Dict[str, Any]]:
        """Extract classes from JavaScript/TypeScript"""
        classes = []
        lines = content.split('\n')
        
        class_pattern = r'^\s*(?:export\s+)?class\s+(\w+)'
        
        for i, line in enumerate(lines):
            match = re.search(class_pattern, line)
            if match:
                classes.append({
                    'name': match.group(1),
                    'line': i + 1,
                    'is_exported': 'export' in line
                })
        
        return classes
    
    def _extract_js_variables(self, content: str) -> List[Dict[str, Any]]:
        """Extract variables from JavaScript/TypeScript"""
        variables = []
        lines = content.split('\n')
        
        patterns = [
            r'^\s*(?:const|let|var)\s+(\w+)\s*=',
            r'^\s*(\w+)\s*:\s*\w+'
        ]
        
        for i, line in enumerate(lines):
            for pattern in patterns:
                matches = re.findall(pattern, line)
                for match in matches:
                    variables.append({
                        'name': match,
                        'line': i + 1,
                        'type': 'declaration'
                    })
        
        return variables
    
    def _extract_js_imports(self, content: str) -> List[Dict[str, Any]]:
        """Extract import statements from JavaScript/TypeScript"""
        imports = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            if 'import' in line:
                imports.append({
                    'line': i + 1,
                    'statement': line.strip()
                })
        
        return imports
    
    def _extract_js_exports(self, content: str) -> List[Dict[str, Any]]:
        """Extract exports from JavaScript/TypeScript"""
        exports = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            if 'export' in line:
                exports.append({
                    'line': i + 1,
                    'statement': line.strip()
                })
        
        return exports
    
    def _calculate_python_complexity(self, tree: ast.AST) -> Dict[str, int]:
        """Calculate complexity metrics for Python code"""
        metrics = {
            'cyclomatic_complexity': 1,
            'lines_of_code': 0,
            'function_count': 0,
            'class_count': 0,
            'max_depth': 0
        }
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.While, ast.For, ast.Try, ast.With)):
                metrics['cyclomatic_complexity'] += 1
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                metrics['function_count'] += 1
            elif isinstance(node, ast.ClassDef):
                metrics['class_count'] += 1
        
        return metrics
    
    def _calculate_js_complexity(self, content: str) -> Dict[str, int]:
        """Calculate complexity metrics for JavaScript/TypeScript"""
        lines = content.split('\n')
        
        return {
            'lines_of_code': len([l for l in lines if l.strip()]),
            'total_lines': len(lines),
            'function_count': len(re.findall(r'\bfunction\b', content)),
            'class_count': len(re.findall(r'\bclass\b', content))
        }
    
    def _calculate_java_complexity(self, content: str) -> Dict[str, int]:
        """Calculate complexity metrics for Java code"""
        lines = content.split('\n')
        
        return {
            'lines_of_code': len([l for l in lines if l.strip()]),
            'total_lines': len(lines),
            'method_count': len(re.findall(r'\b(?:public|private|protected).*?\w+\s*\(', content)),
            'class_count': len(re.findall(r'\bclass\s+\w+', content))
        }
    
    def _detect_python_quality_issues(self, tree: ast.AST, content: str) -> List[Dict[str, Any]]:
        """Detect code quality issues in Python code"""
        issues = []
        
        # Check for long functions
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                complexity = self._calculate_function_complexity(node)
                if complexity > 10:
                    issues.append({
                        'type': 'high_complexity',
                        'message': f"Function '{node.name}' has high complexity ({complexity})",
                        'line': node.lineno,
                        'severity': 'warning'
                    })
        
        return issues
    
    def _detect_js_quality_issues(self, content: str) -> List[Dict[str, Any]]:
        """Detect code quality issues in JavaScript/TypeScript"""
        issues = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            if len(line) > 120:
                issues.append({
                    'type': 'long_line',
                    'message': f"Line too long ({len(line)} characters)",
                    'line': i + 1,
                    'severity': 'warning'
                })
        
        return issues
    
    def _detect_java_quality_issues(self, content: str) -> List[Dict[str, Any]]:
        """Detect code quality issues in Java code"""
        issues = []
        
        # Basic checks
        if 'System.out.print' in content:
            issues.append({
                'type': 'debug_statement',
                'message': "Debug print statement found",
                'line': 0,
                'severity': 'info'
            })
        
        return issues
    
    def _calculate_function_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity of a function"""
        complexity = 1
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.Try, ast.With)):
                complexity += 1
        
        return complexity
    
    def _is_method(self, node: ast.FunctionDef) -> bool:
        """Check if function is a method (inside a class)"""
        # This is a simplified check - would need more context analysis
        return len(node.args.args) > 0 and node.args.args[0].arg == 'self'
    
    def _determine_scope(self, node: ast.AST) -> str:
        """Determine the scope of a variable"""
        # Simplified scope determination
        return 'module'  # Would need more sophisticated analysis
    
    def _create_error_result(self, error_message: str) -> AnalysisResult:
        """Create an error result"""
        return AnalysisResult(
            language=LanguageType.UNKNOWN,
            syntax_tree=None,
            dependencies=[],
            functions=[],
            classes=[],
            variables=[],
            imports=[],
            exports=[],
            complexity_metrics={},
            quality_issues=[],
            error_info={'message': error_message}
        )
    
    # Add more extraction methods for Java
    def _extract_java_dependencies(self, content: str) -> List[DependencyInfo]:
        """Extract dependencies from Java code"""
        dependencies = []
        lines = content.split('\n')
        
        import_pattern = r'import\s+([\w\.]+);'
        
        for i, line in enumerate(lines):
            match = re.search(import_pattern, line)
            if match:
                dep_name = match.group(1)
                dependencies.append(DependencyInfo(
                    name=dep_name,
                    type='import',
                    source=dep_name,
                    line=i + 1,
                    is_local=not dep_name.startswith('java.'),
                    is_standard_library=dep_name.startswith('java.')
                ))
        
        return dependencies
    
    def _extract_java_methods(self, content: str) -> List[Dict[str, Any]]:
        """Extract methods from Java code"""
        methods = []
        lines = content.split('\n')
        
        method_pattern = r'^\s*(?:public|private|protected)?\s*(?:static)?\s*\w+\s+(\w+)\s*\('
        
        for i, line in enumerate(lines):
            match = re.search(method_pattern, line)
            if match:
                methods.append({
                    'name': match.group(1),
                    'line': i + 1,
                    'visibility': self._extract_java_visibility(line),
                    'is_static': 'static' in line
                })
        
        return methods
    
    def _extract_java_classes(self, content: str) -> List[Dict[str, Any]]:
        """Extract classes from Java code"""
        classes = []
        lines = content.split('\n')
        
        class_pattern = r'^\s*(?:public|private|protected)?\s*class\s+(\w+)'
        
        for i, line in enumerate(lines):
            match = re.search(class_pattern, line)
            if match:
                classes.append({
                    'name': match.group(1),
                    'line': i + 1,
                    'visibility': self._extract_java_visibility(line)
                })
        
        return classes
    
    def _extract_java_fields(self, content: str) -> List[Dict[str, Any]]:
        """Extract fields from Java code"""
        fields = []
        lines = content.split('\n')
        
        field_pattern = r'^\s*(?:public|private|protected)?\s*(?:static|final)?\s*\w+\s+(\w+)\s*[=;]'
        
        for i, line in enumerate(lines):
            match = re.search(field_pattern, line)
            if match:
                fields.append({
                    'name': match.group(1),
                    'line': i + 1,
                    'visibility': self._extract_java_visibility(line),
                    'is_static': 'static' in line,
                    'is_final': 'final' in line
                })
        
        return fields
    
    def _extract_java_imports(self, content: str) -> List[Dict[str, Any]]:
        """Extract import statements from Java code"""
        imports = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            if line.strip().startswith('import'):
                imports.append({
                    'line': i + 1,
                    'statement': line.strip()
                })
        
        return imports
    
    def _extract_java_visibility(self, line: str) -> str:
        """Extract visibility modifier from Java line"""
        if 'public' in line:
            return 'public'
        elif 'private' in line:
            return 'private'
        elif 'protected' in line:
            return 'protected'
        else:
            return 'package'