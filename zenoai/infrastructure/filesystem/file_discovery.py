"""
File Discovery Module - Scans project structure and builds dependency graphs
"""

import os
import json
import ast
from pathlib import Path
from typing import Dict, List, Set, Optional, Tuple
from dataclasses import dataclass
import re


@dataclass
class FileInfo:
    """Information about a discovered file"""
    path: Path
    language: str
    size: int
    imports: List[str]
    exports: List[str]
    functions: List[str]
    classes: List[str]
    is_test: bool
    is_config: bool


class FileDiscovery:
    """Discovers and analyzes project file structure"""
    
    LANGUAGE_EXTENSIONS = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.jsx': 'react',
        '.tsx': 'react-typescript',
        '.java': 'java',
        '.cpp': 'cpp',
        '.c': 'c',
        '.cs': 'csharp',
        '.go': 'go',
        '.rs': 'rust',
        '.php': 'php',
        '.rb': 'ruby',
        '.swift': 'swift',
        '.kt': 'kotlin',
        '.scala': 'scala',
        '.r': 'r',
        '.sql': 'sql',
        '.html': 'html',
        '.css': 'css',
        '.scss': 'scss',
        '.less': 'less',
        '.vue': 'vue',
        '.svelte': 'svelte',
        '.md': 'markdown',
        '.json': 'json',
        '.yaml': 'yaml',
        '.yml': 'yaml',
        '.xml': 'xml',
        '.toml': 'toml',
        '.ini': 'ini',
        '.cfg': 'config'
    }
    
    CONFIG_PATTERNS = {
        'package.json', 'requirements.txt', 'Cargo.toml', 'pom.xml',
        'build.gradle', 'CMakeLists.txt', 'Makefile', 'dockerfile',
        'docker-compose.yml', '.env', '.gitignore', '.gitattributes',
        'tsconfig.json', 'webpack.config.js', 'babel.config.js',
        'jest.config.js', 'pytest.ini', 'setup.py', 'pyproject.toml'
    }
    
    TEST_PATTERNS = {
        r'.*test.*\.py$', r'.*_test\.py$', r'test_.*\.py$',
        r'.*\.test\.js$', r'.*\.test\.ts$', r'.*\.spec\.js$',
        r'.*\.spec\.ts$', r'__tests__/.*', r'tests?/.*'
    }
    
    IGNORE_PATTERNS = {
        '.git', '__pycache__', 'node_modules', '.pytest_cache',
        'dist', 'build', '.vscode', '.idea', '*.pyc', '*.pyo',
        '*.egg-info', '.coverage', 'coverage', '.nyc_output',
        'target', 'bin', 'obj', '.gradle', '.mvn'
    }
    
    def __init__(self, root_path: str):
        self.root_path = Path(root_path)
        self.files: Dict[str, FileInfo] = {}
        self.dependency_graph: Dict[str, Set[str]] = {}
        
    def scan_project(self) -> Dict[str, FileInfo]:
        """Scan the entire project and build file information"""
        self.files.clear()
        self.dependency_graph.clear()
        
        for file_path in self._walk_directory(self.root_path):
            if self._should_ignore(file_path):
                continue
                
            file_info = self._analyze_file(file_path)
            if file_info:
                self.files[str(file_path)] = file_info
                
        self._build_dependency_graph()
        return self.files
    
    def _walk_directory(self, path: Path) -> List[Path]:
        """Recursively walk directory structure"""
        files = []
        try:
            for item in path.iterdir():
                if item.is_file():
                    files.append(item)
                elif item.is_dir() and not self._should_ignore_dir(item):
                    files.extend(self._walk_directory(item))
        except PermissionError:
            pass
        return files
    
    def _should_ignore(self, file_path: Path) -> bool:
        """Check if file should be ignored"""
        name = file_path.name.lower()
        return any(pattern in str(file_path).lower() for pattern in self.IGNORE_PATTERNS)
    
    def _should_ignore_dir(self, dir_path: Path) -> bool:
        """Check if directory should be ignored"""
        name = dir_path.name.lower()
        return name in self.IGNORE_PATTERNS
    
    def _analyze_file(self, file_path: Path) -> Optional[FileInfo]:
        """Analyze a single file and extract metadata"""
        try:
            suffix = file_path.suffix.lower()
            language = self.LANGUAGE_EXTENSIONS.get(suffix, 'unknown')
            
            if language == 'unknown':
                return None
                
            size = file_path.stat().st_size
            is_test = self._is_test_file(file_path)
            is_config = self._is_config_file(file_path)
            
            imports, exports, functions, classes = self._extract_code_elements(file_path, language)
            
            return FileInfo(
                path=file_path,
                language=language,
                size=size,
                imports=imports,
                exports=exports,
                functions=functions,
                classes=classes,
                is_test=is_test,
                is_config=is_config
            )
        except Exception:
            return None
    
    def _is_test_file(self, file_path: Path) -> bool:
        """Check if file is a test file"""
        path_str = str(file_path).lower()
        return any(re.match(pattern, path_str) for pattern in self.TEST_PATTERNS)
    
    def _is_config_file(self, file_path: Path) -> bool:
        """Check if file is a configuration file"""
        name = file_path.name.lower()
        return name in self.CONFIG_PATTERNS
    
    def _extract_code_elements(self, file_path: Path, language: str) -> Tuple[List[str], List[str], List[str], List[str]]:
        """Extract imports, exports, functions, and classes from code file"""
        imports, exports, functions, classes = [], [], [], []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
            if language == 'python':
                imports, exports, functions, classes = self._parse_python(content)
            elif language in ['javascript', 'typescript', 'react', 'react-typescript']:
                imports, exports, functions, classes = self._parse_javascript(content)
            elif language == 'json' and file_path.name == 'package.json':
                imports, exports = self._parse_package_json(content)
                
        except Exception:
            pass
            
        return imports, exports, functions, classes
    
    def _parse_python(self, content: str) -> Tuple[List[str], List[str], List[str], List[str]]:
        """Parse Python file for code elements"""
        imports, exports, functions, classes = [], [], [], []
        
        try:
            tree = ast.parse(content)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)
                elif isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                    if not node.name.startswith('_'):
                        exports.append(node.name)
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                    if not node.name.startswith('_'):
                        exports.append(node.name)
                        
        except SyntaxError:
            pass
            
        return imports, exports, functions, classes
    
    def _parse_javascript(self, content: str) -> Tuple[List[str], List[str], List[str], List[str]]:
        """Parse JavaScript/TypeScript file for code elements"""
        imports, exports, functions, classes = [], [], [], []
        
        # Simple regex-based parsing for JS/TS
        import_patterns = [
            r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]',
            r'import\s+[\'"]([^\'"]+)[\'"]',
            r'const\s+.*?\s*=\s*require\([\'"]([^\'"]+)[\'"]\)'
        ]
        
        export_patterns = [
            r'export\s+(?:default\s+)?(?:function|class|const|let|var)\s+(\w+)',
            r'export\s+{\s*([^}]+)\s*}',
            r'module\.exports\s*=\s*(\w+)'
        ]
        
        function_patterns = [
            r'function\s+(\w+)',
            r'const\s+(\w+)\s*=\s*(?:\([^)]*\)\s*=>|\w+\s*=>)',
            r'(\w+)\s*:\s*function',
            r'(\w+)\s*\([^)]*\)\s*{'
        ]
        
        class_patterns = [
            r'class\s+(\w+)',
            r'function\s+(\w+)\s*\([^)]*\)\s*{[^}]*this\.'
        ]
        
        for pattern in import_patterns:
            imports.extend(re.findall(pattern, content))
            
        for pattern in export_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                if isinstance(match, str):
                    exports.extend([m.strip() for m in match.split(',')])
                    
        for pattern in function_patterns:
            functions.extend(re.findall(pattern, content))
            
        for pattern in class_patterns:
            classes.extend(re.findall(pattern, content))
            
        return imports, exports, functions, classes
    
    def _parse_package_json(self, content: str) -> Tuple[List[str], List[str]]:
        """Parse package.json for dependencies"""
        imports, exports = [], []
        
        try:
            data = json.loads(content)
            dependencies = data.get('dependencies', {})
            dev_dependencies = data.get('devDependencies', {})
            
            imports.extend(dependencies.keys())
            imports.extend(dev_dependencies.keys())
            
            if 'main' in data:
                exports.append(data['main'])
                
        except json.JSONDecodeError:
            pass
            
        return imports, exports
    
    def _build_dependency_graph(self):
        """Build dependency relationships between files"""
        for file_path, file_info in self.files.items():
            self.dependency_graph[file_path] = set()
            
            for import_name in file_info.imports:
                # Find files that might provide this import
                for other_path, other_info in self.files.items():
                    if other_path != file_path:
                        if import_name in other_info.exports or \
                           any(import_name in export for export in other_info.exports):
                            self.dependency_graph[file_path].add(other_path)
    
    def get_important_files(self) -> Dict[str, List[str]]:
        """Identify important files in the project"""
        important = {
            'entry_points': [],
            'config_files': [],
            'test_files': [],
            'main_modules': []
        }
        
        for file_path, file_info in self.files.items():
            if file_info.is_config:
                important['config_files'].append(file_path)
            elif file_info.is_test:
                important['test_files'].append(file_path)
            elif 'main' in file_info.path.name.lower():
                important['entry_points'].append(file_path)
            elif len(file_info.exports) > 5:  # Files with many exports
                important['main_modules'].append(file_path)
                
        return important
    
    def get_dependency_tree(self, file_path: str) -> Dict:
        """Get dependency tree for a specific file"""
        if file_path not in self.dependency_graph:
            return {}
            
        tree = {
            'file': file_path,
            'dependencies': []
        }
        
        for dep_path in self.dependency_graph[file_path]:
            tree['dependencies'].append(self.get_dependency_tree(dep_path))
            
        return tree