"""
File Reader Module - Reads file contents with encoding detection and parsing
"""

import os
import chardet
from pathlib import Path
from typing import Optional, Dict, Any, List
import ast
import json
import yaml
import xml.etree.ElementTree as ET


class FileReader:
    """Reads and parses file contents with intelligent encoding detection"""
    
    def __init__(self):
        self.encoding_cache: Dict[str, str] = {}
    
    def read_file(self, file_path: str, encoding: Optional[str] = None) -> Optional[str]:
        """Read file contents with automatic encoding detection"""
        path = Path(file_path)
        
        if not path.exists():
            return None
            
        # Use cached encoding if available
        if encoding is None and str(path) in self.encoding_cache:
            encoding = self.encoding_cache[str(path)]
        
        # Detect encoding if not provided
        if encoding is None:
            encoding = self._detect_encoding(path)
            self.encoding_cache[str(path)] = encoding
        
        try:
            with open(path, 'r', encoding=encoding, errors='replace') as f:
                return f.read()
        except Exception:
            # Fallback to binary read and decode
            try:
                with open(path, 'rb') as f:
                    raw_data = f.read()
                    return raw_data.decode(encoding or 'utf-8', errors='replace')
            except Exception:
                return None
    
    def _detect_encoding(self, file_path: Path) -> str:
        """Detect file encoding using chardet"""
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(10000)  # Read first 10KB for detection
                
            result = chardet.detect(raw_data)
            confidence = result.get('confidence', 0)
            encoding = result.get('encoding', 'utf-8')
            
            # Use utf-8 if confidence is low
            if confidence < 0.7:
                encoding = 'utf-8'
                
            return encoding
        except Exception:
            return 'utf-8'
    
    def read_lines(self, file_path: str, start_line: int = 1, end_line: Optional[int] = None) -> List[str]:
        """Read specific lines from a file"""
        content = self.read_file(file_path)
        if not content:
            return []
            
        lines = content.splitlines()
        
        # Convert to 0-based indexing
        start_idx = max(0, start_line - 1)
        end_idx = len(lines) if end_line is None else min(len(lines), end_line)
        
        return lines[start_idx:end_idx]
    
    def parse_syntax_tree(self, file_path: str, language: str) -> Optional[Dict[str, Any]]:
        """Parse file into syntax tree based on language"""
        content = self.read_file(file_path)
        if not content:
            return None
            
        try:
            if language == 'python':
                return self._parse_python_ast(content)
            elif language in ['javascript', 'typescript']:
                return self._parse_javascript_basic(content)
            elif language == 'json':
                return self._parse_json(content)
            elif language in ['yaml', 'yml']:
                return self._parse_yaml(content)
            elif language == 'xml':
                return self._parse_xml(content)
            else:
                return self._parse_generic(content)
        except Exception:
            return None
    
    def _parse_python_ast(self, content: str) -> Dict[str, Any]:
        """Parse Python code into AST"""
        try:
            tree = ast.parse(content)
            return {
                'type': 'python_ast',
                'imports': self._extract_python_imports(tree),
                'functions': self._extract_python_functions(tree),
                'classes': self._extract_python_classes(tree),
                'variables': self._extract_python_variables(tree),
                'raw_ast': ast.dump(tree)
            }
        except SyntaxError as e:
            return {
                'type': 'python_ast',
                'error': str(e),
                'line': getattr(e, 'lineno', None),
                'column': getattr(e, 'offset', None)
            }
    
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
    
    def _extract_python_functions(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract function definitions from Python AST"""
        functions = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append({
                    'name': node.name,
                    'line': node.lineno,
                    'args': [arg.arg for arg in node.args.args],
                    'decorators': [ast.dump(d) for d in node.decorator_list],
                    'is_async': isinstance(node, ast.AsyncFunctionDef),
                    'docstring': ast.get_docstring(node)
                })
                
        return functions
    
    def _extract_python_classes(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract class definitions from Python AST"""
        classes = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods = []
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        methods.append({
                            'name': item.name,
                            'line': item.lineno,
                            'args': [arg.arg for arg in item.args.args],
                            'is_async': isinstance(item, ast.AsyncFunctionDef)
                        })
                
                classes.append({
                    'name': node.name,
                    'line': node.lineno,
                    'bases': [ast.dump(base) for base in node.bases],
                    'decorators': [ast.dump(d) for d in node.decorator_list],
                    'methods': methods,
                    'docstring': ast.get_docstring(node)
                })
                
        return classes
    
    def _extract_python_variables(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract variable assignments from Python AST"""
        variables = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        variables.append({
                            'name': target.id,
                            'line': node.lineno,
                            'type': 'assignment'
                        })
                        
        return variables
    
    def _parse_javascript_basic(self, content: str) -> Dict[str, Any]:
        """Basic JavaScript parsing using regex patterns"""
        import re
        
        # Extract functions
        function_pattern = r'(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:\([^)]*\)\s*=>|function))'
        functions = []
        for match in re.finditer(function_pattern, content):
            name = match.group(1) or match.group(2)
            if name:
                functions.append({
                    'name': name,
                    'line': content[:match.start()].count('\n') + 1
                })
        
        # Extract classes
        class_pattern = r'class\s+(\w+)'
        classes = []
        for match in re.finditer(class_pattern, content):
            classes.append({
                'name': match.group(1),
                'line': content[:match.start()].count('\n') + 1
            })
        
        # Extract imports
        import_pattern = r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]'
        imports = []
        for match in re.finditer(import_pattern, content):
            imports.append({
                'module': match.group(1),
                'line': content[:match.start()].count('\n') + 1
            })
        
        return {
            'type': 'javascript_basic',
            'functions': functions,
            'classes': classes,
            'imports': imports
        }
    
    def _parse_json(self, content: str) -> Dict[str, Any]:
        """Parse JSON content"""
        try:
            data = json.loads(content)
            return {
                'type': 'json',
                'data': data,
                'keys': list(data.keys()) if isinstance(data, dict) else None
            }
        except json.JSONDecodeError as e:
            return {
                'type': 'json',
                'error': str(e),
                'line': e.lineno,
                'column': e.colno
            }
    
    def _parse_yaml(self, content: str) -> Dict[str, Any]:
        """Parse YAML content"""
        try:
            data = yaml.safe_load(content)
            return {
                'type': 'yaml',
                'data': data,
                'keys': list(data.keys()) if isinstance(data, dict) else None
            }
        except yaml.YAMLError as e:
            return {
                'type': 'yaml',
                'error': str(e)
            }
    
    def _parse_xml(self, content: str) -> Dict[str, Any]:
        """Parse XML content"""
        try:
            root = ET.fromstring(content)
            return {
                'type': 'xml',
                'root_tag': root.tag,
                'attributes': root.attrib,
                'children': [child.tag for child in root]
            }
        except ET.ParseError as e:
            return {
                'type': 'xml',
                'error': str(e)
            }
    
    def _parse_generic(self, content: str) -> Dict[str, Any]:
        """Generic parsing for unknown file types"""
        lines = content.splitlines()
        
        return {
            'type': 'generic',
            'line_count': len(lines),
            'char_count': len(content),
            'encoding': 'detected',
            'preview': lines[:10] if lines else []
        }
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract comprehensive metadata from file"""
        path = Path(file_path)
        
        if not path.exists():
            return {}
        
        stat = path.stat()
        content = self.read_file(file_path)
        
        metadata = {
            'path': str(path),
            'name': path.name,
            'extension': path.suffix,
            'size': stat.st_size,
            'modified': stat.st_mtime,
            'encoding': self.encoding_cache.get(str(path), 'unknown')
        }
        
        if content:
            lines = content.splitlines()
            metadata.update({
                'line_count': len(lines),
                'char_count': len(content),
                'empty_lines': sum(1 for line in lines if not line.strip()),
                'max_line_length': max(len(line) for line in lines) if lines else 0
            })
        
        return metadata
    
    def find_patterns(self, file_path: str, patterns: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """Find regex patterns in file content"""
        import re
        
        content = self.read_file(file_path)
        if not content:
            return {}
        
        results = {}
        
        for pattern in patterns:
            matches = []
            try:
                for match in re.finditer(pattern, content, re.MULTILINE):
                    line_num = content[:match.start()].count('\n') + 1
                    matches.append({
                        'match': match.group(),
                        'line': line_num,
                        'start': match.start(),
                        'end': match.end(),
                        'groups': match.groups()
                    })
                results[pattern] = matches
            except re.error:
                results[pattern] = []
        
        return results