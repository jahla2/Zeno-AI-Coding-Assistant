import os
import re
from pathlib import Path
from typing import List, Dict, Any

def grep_search(pattern: str, path: str = ".", file_pattern: str = "*", max_results: int = 100) -> List[Dict[str, Any]]:
    """Search for patterns in files using grep-like functionality"""
    results = []
    search_path = Path(path).resolve()
    
    try:
        # Use glob to find matching files
        if file_pattern == "*":
            files = search_path.rglob("*")
        else:
            files = search_path.rglob(file_pattern)
        
        compiled_pattern = re.compile(pattern, re.IGNORECASE)
        
        for file_path in files:
            if file_path.is_file() and file_path.suffix in {'.py', '.js', '.ts', '.tsx', '.jsx', '.md', '.txt', '.json', '.yaml', '.yml', '.toml', '.cfg', '.ini'}:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        for line_num, line in enumerate(f, 1):
                            if compiled_pattern.search(line):
                                results.append({
                                    "file": str(file_path.relative_to(search_path)),
                                    "line": line_num,
                                    "content": line.strip(),
                                    "match": pattern
                                })
                                if len(results) >= max_results:
                                    return results
                except (UnicodeDecodeError, PermissionError):
                    continue
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]
    
    return results

def find_files(pattern: str, path: str = ".") -> List[str]:
    """Find files matching a glob pattern"""
    search_path = Path(path).resolve()
    try:
        files = list(search_path.rglob(pattern))
        return [str(f.relative_to(search_path)) for f in files if f.is_file()]
    except Exception as e:
        return [f"Error: {str(e)}"]