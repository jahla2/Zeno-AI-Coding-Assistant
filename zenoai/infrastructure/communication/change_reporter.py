"""
Change Reporter Module - Reports file changes and modifications with detailed summaries
"""

import os
import difflib
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from enum import Enum
from datetime import datetime


class ChangeType(Enum):
    CREATED = "created"
    MODIFIED = "modified"
    DELETED = "deleted"
    MOVED = "moved"
    RENAMED = "renamed"


@dataclass
class FileChange:
    """Represents a change to a file"""
    file_path: str
    change_type: ChangeType
    lines_added: int
    lines_removed: int
    lines_modified: int
    timestamp: datetime
    before_content: Optional[str]
    after_content: Optional[str]
    diff: Optional[str]
    metadata: Dict[str, Any]


@dataclass
class DependencyChange:
    """Represents a change to project dependencies"""
    name: str
    change_type: str  # 'added', 'removed', 'updated'
    old_version: Optional[str]
    new_version: Optional[str]
    file_path: str


@dataclass
class ChangeReport:
    """Comprehensive change report"""
    id: str
    title: str
    summary: str
    timestamp: datetime
    file_changes: List[FileChange]
    dependency_changes: List[DependencyChange]
    total_lines_added: int
    total_lines_removed: int
    files_created: int
    files_modified: int
    files_deleted: int
    metadata: Dict[str, Any]


class ChangeReporter:
    """Reports and tracks file changes with detailed analysis"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.change_history: List[ChangeReport] = []
        self.file_snapshots: Dict[str, str] = {}  # file_path -> content_hash
        self.report_counter = 0
    
    def start_change_tracking(self, title: str = "Change Session") -> str:
        """Start tracking changes for a new session"""
        self.report_counter += 1
        report_id = f"change_report_{self.report_counter}"
        
        # Take snapshot of current state
        self._take_project_snapshot()
        
        return report_id
    
    def generate_change_report(self, report_id: str, title: str,
                              files_modified: List[str],
                              task_results: List[Any] = None) -> ChangeReport:
        """Generate comprehensive change report"""
        
        # Analyze file changes
        file_changes = self._analyze_file_changes(files_modified)
        
        # Analyze dependency changes
        dependency_changes = self._analyze_dependency_changes()
        
        # Calculate statistics
        total_lines_added = sum(fc.lines_added for fc in file_changes)
        total_lines_removed = sum(fc.lines_removed for fc in file_changes)
        files_created = len([fc for fc in file_changes if fc.change_type == ChangeType.CREATED])
        files_modified = len([fc for fc in file_changes if fc.change_type == ChangeType.MODIFIED])
        files_deleted = len([fc for fc in file_changes if fc.change_type == ChangeType.DELETED])
        
        # Generate summary
        summary = self._generate_change_summary(file_changes, dependency_changes)
        
        report = ChangeReport(
            id=report_id,
            title=title,
            summary=summary,
            timestamp=datetime.now(),
            file_changes=file_changes,
            dependency_changes=dependency_changes,
            total_lines_added=total_lines_added,
            total_lines_removed=total_lines_removed,
            files_created=files_created,
            files_modified=files_modified,
            files_deleted=files_deleted,
            metadata={
                'project_path': str(self.project_path),
                'task_results': task_results or []
            }
        )
        
        self.change_history.append(report)
        return report
    
    def format_change_report(self, report: ChangeReport, format_type: str = "detailed") -> str:
        """Format change report for display"""
        
        if format_type == "summary":
            return self._format_summary_report(report)
        elif format_type == "detailed":
            return self._format_detailed_report(report)
        elif format_type == "diff":
            return self._format_diff_report(report)
        else:
            return self._format_summary_report(report)
    
    def _analyze_file_changes(self, files_modified: List[str]) -> List[FileChange]:
        """Analyze changes in specified files"""
        file_changes = []
        
        for file_path in files_modified:
            change = self._analyze_single_file_change(file_path)
            if change:
                file_changes.append(change)
        
        return file_changes
    
    def _analyze_single_file_change(self, file_path: str) -> Optional[FileChange]:
        """Analyze changes in a single file"""
        full_path = Path(file_path)
        
        # Get before and after content
        before_content = self.file_snapshots.get(file_path, "")
        after_content = ""
        
        if full_path.exists():
            try:
                with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
                    after_content = f.read()
            except Exception:
                after_content = ""
        
        # Determine change type
        change_type = self._determine_change_type(before_content, after_content, full_path.exists())
        
        if change_type is None:
            return None  # No change detected
        
        # Calculate line changes
        lines_added, lines_removed, lines_modified = self._calculate_line_changes(before_content, after_content)
        
        # Generate diff
        diff = self._generate_diff(before_content, after_content, file_path)
        
        return FileChange(
            file_path=file_path,
            change_type=change_type,
            lines_added=lines_added,
            lines_removed=lines_removed,
            lines_modified=lines_modified,
            timestamp=datetime.now(),
            before_content=before_content if len(before_content) < 10000 else None,  # Limit content size
            after_content=after_content if len(after_content) < 10000 else None,
            diff=diff,
            metadata={
                'file_size_before': len(before_content),
                'file_size_after': len(after_content),
                'file_extension': full_path.suffix
            }
        )
    
    def _determine_change_type(self, before_content: str, after_content: str, file_exists: bool) -> Optional[ChangeType]:
        """Determine the type of change that occurred"""
        if not before_content and after_content:
            return ChangeType.CREATED
        elif before_content and not after_content:
            return ChangeType.DELETED
        elif before_content != after_content and file_exists:
            return ChangeType.MODIFIED
        else:
            return None  # No change
    
    def _calculate_line_changes(self, before_content: str, after_content: str) -> tuple:
        """Calculate lines added, removed, and modified"""
        before_lines = before_content.splitlines() if before_content else []
        after_lines = after_content.splitlines() if after_content else []
        
        # Use difflib to calculate changes
        differ = difflib.unified_diff(before_lines, after_lines, lineterm='')
        diff_lines = list(differ)
        
        lines_added = len([line for line in diff_lines if line.startswith('+')])
        lines_removed = len([line for line in diff_lines if line.startswith('-')])
        
        # Modified lines are approximated as the minimum of added/removed
        lines_modified = min(lines_added, lines_removed)
        lines_added = max(0, lines_added - lines_modified)
        lines_removed = max(0, lines_removed - lines_modified)
        
        return lines_added, lines_removed, lines_modified
    
    def _generate_diff(self, before_content: str, after_content: str, file_path: str) -> str:
        """Generate unified diff between before and after content"""
        before_lines = before_content.splitlines(keepends=True) if before_content else []
        after_lines = after_content.splitlines(keepends=True) if after_content else []
        
        diff = difflib.unified_diff(
            before_lines,
            after_lines,
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm=''
        )
        
        return ''.join(diff)
    
    def _analyze_dependency_changes(self) -> List[DependencyChange]:
        """Analyze changes in project dependencies"""
        dependency_changes = []
        
        # Analyze package.json changes
        package_json_path = self.project_path / "package.json"
        if package_json_path.exists():
            dependency_changes.extend(self._analyze_package_json_changes(package_json_path))
        
        # Analyze requirements.txt changes
        requirements_path = self.project_path / "requirements.txt"
        if requirements_path.exists():
            dependency_changes.extend(self._analyze_requirements_changes(requirements_path))
        
        # Analyze pyproject.toml changes
        pyproject_path = self.project_path / "pyproject.toml"
        if pyproject_path.exists():
            dependency_changes.extend(self._analyze_pyproject_changes(pyproject_path))
        
        return dependency_changes
    
    def _analyze_package_json_changes(self, file_path: Path) -> List[DependencyChange]:
        """Analyze package.json dependency changes"""
        import json
        
        changes = []
        
        try:
            # Get current content
            with open(file_path, 'r') as f:
                current_data = json.load(f)
            
            # Get previous content from snapshot
            previous_content = self.file_snapshots.get(str(file_path), "{}")
            previous_data = json.loads(previous_content) if previous_content else {}
            
            # Compare dependencies
            current_deps = current_data.get('dependencies', {})
            previous_deps = previous_data.get('dependencies', {})
            
            changes.extend(self._compare_dependencies(current_deps, previous_deps, str(file_path)))
            
            # Compare devDependencies
            current_dev_deps = current_data.get('devDependencies', {})
            previous_dev_deps = previous_data.get('devDependencies', {})
            
            changes.extend(self._compare_dependencies(current_dev_deps, previous_dev_deps, str(file_path)))
            
        except Exception:
            pass
        
        return changes
    
    def _analyze_requirements_changes(self, file_path: Path) -> List[DependencyChange]:
        """Analyze requirements.txt dependency changes"""
        changes = []
        
        try:
            # Get current content
            with open(file_path, 'r') as f:
                current_lines = f.readlines()
            
            # Get previous content from snapshot
            previous_content = self.file_snapshots.get(str(file_path), "")
            previous_lines = previous_content.splitlines() if previous_content else []
            
            # Parse dependencies
            current_deps = self._parse_requirements(current_lines)
            previous_deps = self._parse_requirements(previous_lines)
            
            changes.extend(self._compare_dependencies(current_deps, previous_deps, str(file_path)))
            
        except Exception:
            pass
        
        return changes
    
    def _analyze_pyproject_changes(self, file_path: Path) -> List[DependencyChange]:
        """Analyze pyproject.toml dependency changes"""
        import toml
        
        changes = []
        
        try:
            # Get current content
            with open(file_path, 'r') as f:
                current_data = toml.load(f)
            
            # Get previous content from snapshot
            previous_content = self.file_snapshots.get(str(file_path), "")
            previous_data = toml.loads(previous_content) if previous_content else {}
            
            # Compare dependencies
            current_deps = current_data.get('tool', {}).get('poetry', {}).get('dependencies', {})
            previous_deps = previous_data.get('tool', {}).get('poetry', {}).get('dependencies', {})
            
            changes.extend(self._compare_dependencies(current_deps, previous_deps, str(file_path)))
            
        except Exception:
            pass
        
        return changes
    
    def _compare_dependencies(self, current_deps: Dict[str, str], 
                            previous_deps: Dict[str, str], file_path: str) -> List[DependencyChange]:
        """Compare two sets of dependencies"""
        changes = []
        
        # Find added dependencies
        for name, version in current_deps.items():
            if name not in previous_deps:
                changes.append(DependencyChange(
                    name=name,
                    change_type='added',
                    old_version=None,
                    new_version=version,
                    file_path=file_path
                ))
        
        # Find removed dependencies
        for name, version in previous_deps.items():
            if name not in current_deps:
                changes.append(DependencyChange(
                    name=name,
                    change_type='removed',
                    old_version=version,
                    new_version=None,
                    file_path=file_path
                ))
        
        # Find updated dependencies
        for name, current_version in current_deps.items():
            if name in previous_deps and previous_deps[name] != current_version:
                changes.append(DependencyChange(
                    name=name,
                    change_type='updated',
                    old_version=previous_deps[name],
                    new_version=current_version,
                    file_path=file_path
                ))
        
        return changes
    
    def _parse_requirements(self, lines: List[str]) -> Dict[str, str]:
        """Parse requirements.txt format"""
        deps = {}
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#'):
                # Simple parsing - could be more sophisticated
                if '==' in line:
                    name, version = line.split('==', 1)
                    deps[name.strip()] = version.strip()
                elif '>=' in line:
                    name, version = line.split('>=', 1)
                    deps[name.strip()] = f">={version.strip()}"
                else:
                    deps[line] = "latest"
        
        return deps
    
    def _generate_change_summary(self, file_changes: List[FileChange], 
                                dependency_changes: List[DependencyChange]) -> str:
        """Generate a human-readable summary of changes"""
        summary_parts = []
        
        # File changes summary
        if file_changes:
            files_by_type = {}
            for change in file_changes:
                if change.change_type not in files_by_type:
                    files_by_type[change.change_type] = []
                files_by_type[change.change_type].append(change)
            
            for change_type, changes in files_by_type.items():
                count = len(changes)
                type_name = change_type.value
                if count == 1:
                    summary_parts.append(f"{count} file {type_name}")
                else:
                    summary_parts.append(f"{count} files {type_name}")
        
        # Dependency changes summary
        if dependency_changes:
            dep_by_type = {}
            for change in dependency_changes:
                if change.change_type not in dep_by_type:
                    dep_by_type[change.change_type] = []
                dep_by_type[change.change_type].append(change)
            
            for change_type, changes in dep_by_type.items():
                count = len(changes)
                if count == 1:
                    summary_parts.append(f"{count} dependency {change_type}")
                else:
                    summary_parts.append(f"{count} dependencies {change_type}")
        
        if not summary_parts:
            return "No changes detected"
        
        return ", ".join(summary_parts).capitalize()
    
    def _format_summary_report(self, report: ChangeReport) -> str:
        """Format a summary change report"""
        lines = []
        lines.append(f"Changes Summary: {report.title}")
        lines.append(f"Timestamp: {report.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Summary: {report.summary}")
        lines.append("")
        
        if report.file_changes:
            lines.append("Files Modified:")
            for change in report.file_changes:
                status_icon = self._get_change_icon(change.change_type)
                lines.append(f"  {status_icon} {change.file_path}")
                if change.lines_added or change.lines_removed:
                    lines.append(f"    (+{change.lines_added} -{change.lines_removed} lines)")
        
        if report.dependency_changes:
            lines.append("")
            lines.append("Dependencies Changed:")
            for change in report.dependency_changes:
                if change.change_type == 'added':
                    lines.append(f"  + {change.name}: {change.new_version}")
                elif change.change_type == 'removed':
                    lines.append(f"  - {change.name}: {change.old_version}")
                elif change.change_type == 'updated':
                    lines.append(f"  ~ {change.name}: {change.old_version} → {change.new_version}")
        
        return "\n".join(lines)
    
    def _format_detailed_report(self, report: ChangeReport) -> str:
        """Format a detailed change report"""
        lines = []
        lines.append("=" * 60)
        lines.append(f"CHANGE REPORT: {report.title}")
        lines.append("=" * 60)
        lines.append(f"Generated: {report.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Summary: {report.summary}")
        lines.append("")
        lines.append("Statistics:")
        lines.append(f"  • Files created: {report.files_created}")
        lines.append(f"  • Files modified: {report.files_modified}")
        lines.append(f"  • Files deleted: {report.files_deleted}")
        lines.append(f"  • Total lines added: {report.total_lines_added}")
        lines.append(f"  • Total lines removed: {report.total_lines_removed}")
        lines.append("")
        
        if report.file_changes:
            lines.append("File Changes:")
            lines.append("-" * 40)
            for change in report.file_changes:
                lines.append(f"File: {change.file_path}")
                lines.append(f"  Change Type: {change.change_type.value}")
                lines.append(f"  Lines Added: {change.lines_added}")
                lines.append(f"  Lines Removed: {change.lines_removed}")
                lines.append(f"  Lines Modified: {change.lines_modified}")
                if change.metadata.get('file_extension'):
                    lines.append(f"  File Type: {change.metadata['file_extension']}")
                lines.append("")
        
        if report.dependency_changes:
            lines.append("Dependency Changes:")
            lines.append("-" * 40)
            for change in report.dependency_changes:
                lines.append(f"Dependency: {change.name}")
                lines.append(f"  Change Type: {change.change_type}")
                if change.old_version:
                    lines.append(f"  Old Version: {change.old_version}")
                if change.new_version:
                    lines.append(f"  New Version: {change.new_version}")
                lines.append(f"  File: {change.file_path}")
                lines.append("")
        
        return "\n".join(lines)
    
    def _format_diff_report(self, report: ChangeReport) -> str:
        """Format change report with diffs"""
        lines = []
        lines.append(f"Diff Report: {report.title}")
        lines.append("=" * 60)
        
        for change in report.file_changes:
            if change.diff and change.change_type == ChangeType.MODIFIED:
                lines.append(f"\nDiff for {change.file_path}:")
                lines.append("-" * 40)
                lines.append(change.diff)
        
        return "\n".join(lines)
    
    def _get_change_icon(self, change_type: ChangeType) -> str:
        """Get icon for change type"""
        icons = {
            ChangeType.CREATED: "✓",
            ChangeType.MODIFIED: "~",
            ChangeType.DELETED: "✗",
            ChangeType.MOVED: "→",
            ChangeType.RENAMED: "↻"
        }
        return icons.get(change_type, "•")
    
    def _take_project_snapshot(self):
        """Take snapshot of current project state"""
        # This would normally scan all project files
        # For now, just clear the snapshot to start fresh tracking
        self.file_snapshots.clear()
    
    def export_change_report(self, report: ChangeReport, file_path: str, format_type: str = "json"):
        """Export change report to file"""
        import json
        
        if format_type == "json":
            data = {
                'id': report.id,
                'title': report.title,
                'summary': report.summary,
                'timestamp': report.timestamp.isoformat(),
                'statistics': {
                    'total_lines_added': report.total_lines_added,
                    'total_lines_removed': report.total_lines_removed,
                    'files_created': report.files_created,
                    'files_modified': report.files_modified,
                    'files_deleted': report.files_deleted
                },
                'file_changes': [
                    {
                        'file_path': fc.file_path,
                        'change_type': fc.change_type.value,
                        'lines_added': fc.lines_added,
                        'lines_removed': fc.lines_removed,
                        'lines_modified': fc.lines_modified,
                        'timestamp': fc.timestamp.isoformat(),
                        'metadata': fc.metadata
                    }
                    for fc in report.file_changes
                ],
                'dependency_changes': [
                    {
                        'name': dc.name,
                        'change_type': dc.change_type,
                        'old_version': dc.old_version,
                        'new_version': dc.new_version,
                        'file_path': dc.file_path
                    }
                    for dc in report.dependency_changes
                ]
            }
            
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
        else:
            # Export as formatted text
            formatted_report = self.format_change_report(report, format_type)
            with open(file_path, 'w') as f:
                f.write(formatted_report)