"""
Code Editor Module - Precise line operations and smart code generation
"""

import re
import ast
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from .file_reader import FileReader
from .file_writer import FileWriter


class CodeEditor:
    """Handles precise code modifications with context awareness"""
    
    def __init__(self, backup_dir: Optional[str] = None):
        self.file_reader = FileReader()
        self.file_writer = FileWriter(backup_dir)
        self.language_configs = self._load_language_configs()
    
    def _load_language_configs(self) -> Dict[str, Dict[str, Any]]:
        """Load language-specific configuration"""
        return {
            'python': {
                'indent': '    ',
                'comment': '#',
                'import_patterns': [
                    r'^import\s+(.+)$',
                    r'^from\s+(.+)\s+import\s+(.+)$'
                ],
                'function_pattern': r'^(\s*)def\s+(\w+)\s*\(',
                'class_pattern': r'^(\s*)class\s+(\w+)\s*\(?.*\)?:',
                'block_end': ':'
            },
            'javascript': {
                'indent': '  ',
                'comment': '//',
                'import_patterns': [
                    r'^import\s+.*\s+from\s+[\'"](.+)[\'"]',
                    r'^const\s+.*\s+=\s+require\s*\(\s*[\'"](.+)[\'"]\s*\)'
                ],
                'function_pattern': r'^(\s*)(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:function|\([^)]*\)\s*=>))',
                'class_pattern': r'^(\s*)class\s+(\w+)',
                'block_start': '{',
                'block_end': '}'
            },
            'typescript': {
                'indent': '  ',
                'comment': '//',
                'import_patterns': [
                    r'^import\s+.*\s+from\s+[\'"](.+)[\'"]',
                    r'^import\s+[\'"](.+)[\'"]'
                ],
                'function_pattern': r'^(\s*)(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:function|\([^)]*\)\s*=>))',
                'class_pattern': r'^(\s*)(?:export\s+)?class\s+(\w+)',
                'block_start': '{',
                'block_end': '}'
            }
        }
    
    def insert_lines(self, file_path: str, line_number: int, content: str) -> bool:
        """Insert new lines at specific position"""
        lines = content.split('\n') if '\n' in content else [content]
        return self.file_writer.insert_lines(file_path, line_number, lines)
    
    def replace_lines(self, file_path: str, start_line: int, end_line: int, new_content: str) -> bool:
        """Replace specific line range"""
        lines = new_content.split('\n') if '\n' in new_content else [new_content]
        return self.file_writer.replace_lines(file_path, start_line, end_line, lines)
    
    def delete_lines(self, file_path: str, start_line: int, end_line: int) -> bool:
        """Remove specific lines"""
        return self.file_writer.delete_lines(file_path, start_line, end_line)
    
    def find_and_replace(self, file_path: str, pattern: str, replacement: str, use_regex: bool = False) -> bool:
        """Pattern-based replacements"""
        return self.file_writer.find_and_replace(file_path, pattern, replacement, use_regex=use_regex)
    
    def add_import(self, file_path: str, import_statement: str, language: str = None) -> bool:
        """Add import statement to file in appropriate location"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        insert_line = self._find_import_insertion_point(lines, language)
        
        # Check if import already exists
        if self._import_exists(lines, import_statement, language):
            return True
        
        return self.insert_lines(file_path, insert_line, import_statement)
    
    def remove_import(self, file_path: str, import_pattern: str, language: str = None) -> bool:
        """Remove import statement from file"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        lines_to_remove = []
        
        for i, line in enumerate(lines):
            if re.search(import_pattern, line.strip()):
                lines_to_remove.append(i + 1)  # Convert to 1-based indexing
        
        # Remove lines in reverse order to maintain line numbers
        for line_num in reversed(lines_to_remove):
            if not self.delete_lines(file_path, line_num, line_num):
                return False
        
        return True
    
    def add_function(self, file_path: str, function_code: str, location: str = 'end', 
                     target_class: str = None, language: str = None) -> bool:
        """Add function to file at specified location"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        
        if target_class:
            insert_line = self._find_class_insertion_point(lines, target_class, language)
        else:
            if location == 'end':
                insert_line = len(lines) + 1
            elif location == 'after_imports':
                insert_line = self._find_after_imports_point(lines, language)
            else:
                insert_line = 1
        
        # Add proper indentation if inserting into a class
        if target_class:
            config = self.language_configs.get(language, {})
            indent = config.get('indent', '    ')
            function_lines = function_code.split('\n')
            indented_lines = [indent + line if line.strip() else line for line in function_lines]
            function_code = '\n'.join(indented_lines)
        
        return self.insert_lines(file_path, insert_line, '\n' + function_code + '\n')
    
    def modify_function(self, file_path: str, function_name: str, new_code: str, 
                        language: str = None) -> bool:
        """Modify existing function in file"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        start_line, end_line = self._find_function_bounds(lines, function_name, language)
        
        if start_line == -1:
            return False
        
        return self.replace_lines(file_path, start_line, end_line, new_code)
    
    def add_class(self, file_path: str, class_code: str, location: str = 'end', 
                  language: str = None) -> bool:
        """Add class to file"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        
        if location == 'end':
            insert_line = len(lines) + 1
        elif location == 'after_imports':
            insert_line = self._find_after_imports_point(lines, language)
        else:
            insert_line = 1
        
        return self.insert_lines(file_path, insert_line, '\n' + class_code + '\n')
    
    def add_method_to_class(self, file_path: str, class_name: str, method_code: str, 
                            language: str = None) -> bool:
        """Add method to existing class"""
        return self.add_function(file_path, method_code, target_class=class_name, language=language)
    
    def extract_function(self, file_path: str, start_line: int, end_line: int, 
                         function_name: str, language: str = None) -> bool:
        """Extract code block into a new function"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        
        # Extract the code block
        extracted_lines = lines[start_line-1:end_line]
        extracted_code = '\n'.join(extracted_lines)
        
        # Create function wrapper
        config = self.language_configs.get(language, {})
        indent = config.get('indent', '    ')
        
        if language == 'python':
            function_def = f"def {function_name}():\n{indent}" + f"\n{indent}".join(extracted_lines)
            call_statement = f"{function_name}()"
        elif language in ['javascript', 'typescript']:
            function_def = f"function {function_name}() {{\n{indent}" + f"\n{indent}".join(extracted_lines) + "\n}"
            call_statement = f"{function_name}();"
        else:
            return False
        
        # Replace extracted code with function call
        if not self.replace_lines(file_path, start_line, end_line, call_statement):
            return False
        
        # Add function definition
        return self.add_function(file_path, function_def, location='after_imports', language=language)
    
    def rename_symbol(self, file_path: str, old_name: str, new_name: str, 
                      symbol_type: str = 'variable', language: str = None) -> bool:
        """Rename variable, function, or class throughout file"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        # Create regex pattern based on symbol type and language
        if symbol_type == 'function':
            if language == 'python':
                patterns = [
                    rf'\bdef\s+{re.escape(old_name)}\s*\(',
                    rf'\b{re.escape(old_name)}\s*\('
                ]
            else:
                patterns = [
                    rf'\bfunction\s+{re.escape(old_name)}\s*\(',
                    rf'\b{re.escape(old_name)}\s*\('
                ]
        elif symbol_type == 'class':
            patterns = [rf'\bclass\s+{re.escape(old_name)}\b', rf'\b{re.escape(old_name)}\s*\(']
        else:  # variable
            patterns = [rf'\b{re.escape(old_name)}\b']
        
        # Apply replacements
        for pattern in patterns:
            replacement = pattern.replace(re.escape(old_name), new_name)
            if not self.find_and_replace(file_path, pattern, replacement, use_regex=True):
                return False
        
        return True
    
    def organize_imports(self, file_path: str, language: str = None) -> bool:
        """Organize and sort import statements"""
        if not language:
            language = self._detect_language(file_path)
        
        if language not in ['python', 'javascript', 'typescript']:
            return True  # Skip for unsupported languages
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        import_lines, other_lines, import_end = self._extract_imports(lines, language)
        
        if not import_lines:
            return True  # No imports to organize
        
        # Sort imports
        sorted_imports = self._sort_imports(import_lines, language)
        
        # Reconstruct file
        new_lines = other_lines[:import_end] + sorted_imports + other_lines[import_end:]
        new_content = '\n'.join(new_lines)
        
        return self.file_writer.write_file(file_path, new_content)
    
    def format_code(self, file_path: str, language: str = None) -> bool:
        """Apply basic code formatting"""
        if not language:
            language = self._detect_language(file_path)
        
        content = self.file_reader.read_file(file_path)
        if not content:
            return False
        
        lines = content.splitlines()
        formatted_lines = []
        
        config = self.language_configs.get(language, {})
        indent = config.get('indent', '    ')
        
        current_indent = 0
        
        for line in lines:
            stripped = line.strip()
            
            if not stripped:
                formatted_lines.append('')
                continue
            
            # Adjust indentation based on language rules
            if language == 'python':
                if stripped.endswith(':'):
                    formatted_lines.append(indent * current_indent + stripped)
                    current_indent += 1
                elif stripped in ['else:', 'elif', 'except:', 'finally:']:
                    current_indent = max(0, current_indent - 1)
                    formatted_lines.append(indent * current_indent + stripped)
                    current_indent += 1
                elif re.match(r'^(return|break|continue|pass|raise)', stripped):
                    formatted_lines.append(indent * current_indent + stripped)
                else:
                    # Check for dedent
                    if current_indent > 0 and not line.startswith(' '):
                        current_indent = 0
                    formatted_lines.append(indent * current_indent + stripped)
            else:
                # Basic indentation for other languages
                if '{' in stripped:
                    formatted_lines.append(indent * current_indent + stripped)
                    current_indent += stripped.count('{')
                elif '}' in stripped:
                    current_indent -= stripped.count('}')
                    current_indent = max(0, current_indent)
                    formatted_lines.append(indent * current_indent + stripped)
                else:
                    formatted_lines.append(indent * current_indent + stripped)
        
        return self.file_writer.write_file(file_path, '\n'.join(formatted_lines))
    
    def _detect_language(self, file_path: str) -> str:
        """Detect language from file extension"""
        path = Path(file_path)
        extension = path.suffix.lower()
        
        language_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.jsx': 'javascript',
            '.tsx': 'typescript'
        }
        
        return language_map.get(extension, 'unknown')
    
    def _find_import_insertion_point(self, lines: List[str], language: str) -> int:
        """Find appropriate line to insert import statement"""
        if language == 'python':
            # Insert after docstring and before first non-import statement
            in_docstring = False
            import_end = 0
            
            for i, line in enumerate(lines):
                stripped = line.strip()
                
                # Handle docstrings
                if stripped.startswith('"""') or stripped.startswith("'''"):
                    if not in_docstring:
                        in_docstring = True
                    elif stripped.endswith('"""') or stripped.endswith("'''"):
                        in_docstring = False
                        import_end = i + 1
                    continue
                
                if in_docstring:
                    continue
                
                # Skip comments and empty lines
                if not stripped or stripped.startswith('#'):
                    import_end = i + 1
                    continue
                
                # Check for import statements
                if stripped.startswith('import ') or stripped.startswith('from '):
                    import_end = i + 1
                    continue
                
                # First non-import statement found
                break
            
            return import_end + 1
        
        else:  # JavaScript/TypeScript
            import_end = 0
            
            for i, line in enumerate(lines):
                stripped = line.strip()
                
                if not stripped or stripped.startswith('//') or stripped.startswith('/*'):
                    import_end = i + 1
                    continue
                
                if (stripped.startswith('import ') or 
                    stripped.startswith('const ') and 'require(' in stripped):
                    import_end = i + 1
                    continue
                
                break
            
            return import_end + 1
    
    def _import_exists(self, lines: List[str], import_statement: str, language: str) -> bool:
        """Check if import statement already exists"""
        import_stmt = import_statement.strip()
        
        for line in lines:
            if line.strip() == import_stmt:
                return True
        
        return False
    
    def _find_class_insertion_point(self, lines: List[str], class_name: str, language: str) -> int:
        """Find insertion point within a class"""
        config = self.language_configs.get(language, {})
        class_pattern = config.get('class_pattern', '')
        
        if not class_pattern:
            return -1
        
        in_class = False
        class_indent = 0
        
        for i, line in enumerate(lines):
            if re.match(class_pattern, line):
                match = re.match(class_pattern, line)
                if match and class_name in match.groups():
                    in_class = True
                    class_indent = len(match.group(1)) if match.groups() else 0
                    continue
            
            if in_class:
                # Find end of class or appropriate insertion point
                line_indent = len(line) - len(line.lstrip())
                
                if line.strip() and line_indent <= class_indent:
                    # End of class reached
                    return i
                
                # Look for end of last method
                if re.match(config.get('function_pattern', ''), line):
                    continue
        
        return len(lines) + 1
    
    def _find_after_imports_point(self, lines: List[str], language: str) -> int:
        """Find line after all imports"""
        return self._find_import_insertion_point(lines, language)
    
    def _find_function_bounds(self, lines: List[str], function_name: str, language: str) -> Tuple[int, int]:
        """Find start and end lines of a function"""
        config = self.language_configs.get(language, {})
        function_pattern = config.get('function_pattern', '')
        
        if not function_pattern:
            return -1, -1
        
        start_line = -1
        function_indent = 0
        
        for i, line in enumerate(lines):
            match = re.match(function_pattern, line)
            if match and function_name in match.groups():
                start_line = i + 1  # Convert to 1-based indexing
                function_indent = len(match.group(1)) if match.groups() else 0
                break
        
        if start_line == -1:
            return -1, -1
        
        # Find end of function
        for i in range(start_line, len(lines)):
            line = lines[i]
            
            if not line.strip():
                continue
            
            line_indent = len(line) - len(line.lstrip())
            
            if line_indent <= function_indent and line.strip():
                return start_line, i
        
        return start_line, len(lines)
    
    def _extract_imports(self, lines: List[str], language: str) -> Tuple[List[str], List[str], int]:
        """Extract import statements from lines"""
        import_lines = []
        other_lines = []
        import_end = 0
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            if language == 'python':
                if stripped.startswith('import ') or stripped.startswith('from '):
                    import_lines.append(line)
                    import_end = i
                else:
                    other_lines.append(line)
            else:  # JavaScript/TypeScript
                if (stripped.startswith('import ') or 
                    (stripped.startswith('const ') and 'require(' in stripped)):
                    import_lines.append(line)
                    import_end = i
                else:
                    other_lines.append(line)
        
        return import_lines, other_lines, import_end
    
    def _sort_imports(self, import_lines: List[str], language: str) -> List[str]:
        """Sort import statements"""
        if language == 'python':
            # Separate standard library, third-party, and local imports
            stdlib_imports = []
            third_party_imports = []
            local_imports = []
            
            for line in import_lines:
                stripped = line.strip()
                if stripped.startswith('from .') or stripped.startswith('import .'):
                    local_imports.append(line)
                elif any(stdlib in stripped for stdlib in ['os', 'sys', 'json', 'datetime', 're']):
                    stdlib_imports.append(line)
                else:
                    third_party_imports.append(line)
            
            # Sort each group
            stdlib_imports.sort()
            third_party_imports.sort()
            local_imports.sort()
            
            # Combine with empty lines between groups
            result = []
            if stdlib_imports:
                result.extend(stdlib_imports)
                result.append('')
            if third_party_imports:
                result.extend(third_party_imports)
                result.append('')
            if local_imports:
                result.extend(local_imports)
                result.append('')
            
            return result[:-1] if result and result[-1] == '' else result
        
        else:  # JavaScript/TypeScript
            return sorted(import_lines)