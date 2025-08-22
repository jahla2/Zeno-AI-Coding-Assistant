"""
File Writer Module - Handles atomic file updates and backup creation
"""

import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional, List
from datetime import datetime
import hashlib


class FileWriter:
    """Handles file writing operations with backup and atomic updates"""
    
    def __init__(self, backup_dir: Optional[str] = None):
        self.backup_dir = Path(backup_dir) if backup_dir else None
        if self.backup_dir:
            self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def write_file(self, file_path: str, content: str, encoding: str = 'utf-8', 
                   create_backup: bool = True) -> bool:
        """Write content to file with atomic operation and optional backup"""
        path = Path(file_path)
        
        # Create backup if file exists and backup is requested
        if create_backup and path.exists():
            if not self._create_backup(path):
                return False
        
        # Create parent directories if they don't exist
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write to temporary file first, then move (atomic operation)
        try:
            with tempfile.NamedTemporaryFile(
                mode='w', 
                encoding=encoding, 
                dir=path.parent, 
                delete=False,
                suffix='.tmp'
            ) as temp_file:
                temp_file.write(content)
                temp_path = temp_file.name
            
            # Atomic move
            shutil.move(temp_path, path)
            return True
            
        except Exception as e:
            # Clean up temp file if it exists
            temp_path_obj = Path(temp_path) if 'temp_path' in locals() else None
            if temp_path_obj and temp_path_obj.exists():
                temp_path_obj.unlink()
            return False
    
    def _create_backup(self, file_path: Path) -> bool:
        """Create a backup of the existing file"""
        try:
            if not self.backup_dir:
                # Create backup in same directory with timestamp
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_path = file_path.with_suffix(f'.{timestamp}{file_path.suffix}.bak')
            else:
                # Create backup in specified backup directory
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}.bak"
                backup_path = self.backup_dir / backup_name
            
            shutil.copy2(file_path, backup_path)
            return True
            
        except Exception:
            return False
    
    def append_to_file(self, file_path: str, content: str, encoding: str = 'utf-8') -> bool:
        """Append content to file"""
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'a', encoding=encoding) as f:
                f.write(content)
            return True
            
        except Exception:
            return False
    
    def insert_lines(self, file_path: str, line_number: int, lines: List[str], 
                     encoding: str = 'utf-8', create_backup: bool = True) -> bool:
        """Insert lines at specific position in file"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                return False
            
            # Read existing content
            with open(path, 'r', encoding=encoding) as f:
                existing_lines = f.readlines()
            
            # Insert new lines
            insert_pos = max(0, min(line_number - 1, len(existing_lines)))
            new_lines = [line if line.endswith('\n') else line + '\n' for line in lines]
            
            updated_lines = (
                existing_lines[:insert_pos] + 
                new_lines + 
                existing_lines[insert_pos:]
            )
            
            # Write updated content
            return self.write_file(file_path, ''.join(updated_lines), encoding, create_backup)
            
        except Exception:
            return False
    
    def replace_lines(self, file_path: str, start_line: int, end_line: int, 
                      new_lines: List[str], encoding: str = 'utf-8', 
                      create_backup: bool = True) -> bool:
        """Replace specific line range with new content"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                return False
            
            # Read existing content
            with open(path, 'r', encoding=encoding) as f:
                existing_lines = f.readlines()
            
            # Validate line numbers
            start_idx = max(0, start_line - 1)
            end_idx = min(len(existing_lines), end_line)
            
            if start_idx > end_idx:
                return False
            
            # Replace lines
            new_lines_formatted = [line if line.endswith('\n') else line + '\n' for line in new_lines]
            
            updated_lines = (
                existing_lines[:start_idx] + 
                new_lines_formatted + 
                existing_lines[end_idx:]
            )
            
            # Write updated content
            return self.write_file(file_path, ''.join(updated_lines), encoding, create_backup)
            
        except Exception:
            return False
    
    def delete_lines(self, file_path: str, start_line: int, end_line: int, 
                     encoding: str = 'utf-8', create_backup: bool = True) -> bool:
        """Delete specific line range from file"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                return False
            
            # Read existing content
            with open(path, 'r', encoding=encoding) as f:
                existing_lines = f.readlines()
            
            # Validate line numbers
            start_idx = max(0, start_line - 1)
            end_idx = min(len(existing_lines), end_line)
            
            if start_idx >= len(existing_lines):
                return True  # Nothing to delete
            
            # Delete lines
            updated_lines = existing_lines[:start_idx] + existing_lines[end_idx:]
            
            # Write updated content
            return self.write_file(file_path, ''.join(updated_lines), encoding, create_backup)
            
        except Exception:
            return False
    
    def find_and_replace(self, file_path: str, pattern: str, replacement: str, 
                         encoding: str = 'utf-8', use_regex: bool = False, 
                         create_backup: bool = True) -> bool:
        """Find and replace text in file"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                return False
            
            # Read existing content
            with open(path, 'r', encoding=encoding) as f:
                content = f.read()
            
            # Perform replacement
            if use_regex:
                import re
                updated_content = re.sub(pattern, replacement, content)
            else:
                updated_content = content.replace(pattern, replacement)
            
            # Write updated content if changed
            if updated_content != content:
                return self.write_file(file_path, updated_content, encoding, create_backup)
            
            return True
            
        except Exception:
            return False
    
    def create_file(self, file_path: str, content: str = '', encoding: str = 'utf-8') -> bool:
        """Create a new file with optional initial content"""
        path = Path(file_path)
        
        if path.exists():
            return False  # Don't overwrite existing files
        
        return self.write_file(file_path, content, encoding, create_backup=False)
    
    def delete_file(self, file_path: str, create_backup: bool = True) -> bool:
        """Delete a file with optional backup"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                return True  # Already deleted
            
            if create_backup:
                if not self._create_backup(path):
                    return False
            
            path.unlink()
            return True
            
        except Exception:
            return False
    
    def move_file(self, source_path: str, dest_path: str, create_backup: bool = True) -> bool:
        """Move/rename a file with optional backup"""
        try:
            source = Path(source_path)
            dest = Path(dest_path)
            
            if not source.exists():
                return False
            
            if dest.exists() and create_backup:
                if not self._create_backup(dest):
                    return False
            
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(source, dest)
            return True
            
        except Exception:
            return False
    
    def copy_file(self, source_path: str, dest_path: str, create_backup: bool = True) -> bool:
        """Copy a file with optional backup of destination"""
        try:
            source = Path(source_path)
            dest = Path(dest_path)
            
            if not source.exists():
                return False
            
            if dest.exists() and create_backup:
                if not self._create_backup(dest):
                    return False
            
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
            return True
            
        except Exception:
            return False
    
    def get_file_hash(self, file_path: str) -> Optional[str]:
        """Get SHA256 hash of file content"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                return None
            
            hasher = hashlib.sha256()
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    hasher.update(chunk)
            
            return hasher.hexdigest()
            
        except Exception:
            return None
    
    def verify_file_integrity(self, file_path: str, expected_hash: str) -> bool:
        """Verify file integrity using hash"""
        actual_hash = self.get_file_hash(file_path)
        return actual_hash == expected_hash if actual_hash else False
    
    def list_backups(self, file_path: str) -> List[str]:
        """List available backups for a file"""
        path = Path(file_path)
        backups = []
        
        if self.backup_dir:
            # Look for backups in backup directory
            pattern = f"{path.stem}_*{path.suffix}.bak"
            backups.extend(str(p) for p in self.backup_dir.glob(pattern))
        
        # Look for backups in same directory
        pattern = f"{path.stem}.*.bak"
        backups.extend(str(p) for p in path.parent.glob(pattern))
        
        return sorted(backups, reverse=True)  # Most recent first
    
    def restore_backup(self, backup_path: str, target_path: str) -> bool:
        """Restore a file from backup"""
        try:
            backup = Path(backup_path)
            target = Path(target_path)
            
            if not backup.exists():
                return False
            
            # Create backup of current file before restoring
            if target.exists():
                self._create_backup(target)
            
            shutil.copy2(backup, target)
            return True
            
        except Exception:
            return False