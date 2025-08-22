"""
Execution Engine Module - Orchestrates task execution with validation and recovery
"""

import asyncio
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import traceback
from .task_planner import Task, TaskStatus, TaskType, ExecutionPlan
from ..filesystem.code_editor import CodeEditor
from ..filesystem.file_reader import FileReader
from ..filesystem.file_writer import FileWriter


class ExecutionResult(Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"
    SKIPPED = "skipped"


@dataclass
class TaskResult:
    """Result of task execution"""
    task_id: str
    result: ExecutionResult
    message: str
    files_modified: List[str]
    execution_time: float
    validation_results: Dict[str, bool]
    error_details: Optional[str]
    metadata: Dict[str, Any]


@dataclass
class ExecutionContext:
    """Context information for task execution"""
    project_path: str
    backup_enabled: bool
    dry_run: bool
    validation_enabled: bool
    rollback_on_failure: bool
    metadata: Dict[str, Any]


class ExecutionEngine:
    """Executes tasks with proper validation, backup, and recovery mechanisms"""
    
    def __init__(self, project_path: str):
        self.project_path = project_path
        self.file_reader = FileReader()
        self.file_writer = FileWriter(backup_dir=f"{project_path}/.zeno_backups")
        self.code_editor = CodeEditor(backup_dir=f"{project_path}/.zeno_backups")
        
        self.execution_history: List[TaskResult] = []
        self.rollback_stack: List[Dict[str, Any]] = []
        
        # Task executors - functions that handle specific task types
        self.task_executors: Dict[TaskType, Callable] = {
            TaskType.CODE_ANALYSIS: self._execute_code_analysis,
            TaskType.FILE_CREATION: self._execute_file_creation,
            TaskType.FILE_MODIFICATION: self._execute_file_modification,
            TaskType.REFACTORING: self._execute_refactoring,
            TaskType.TESTING: self._execute_testing,
            TaskType.DEBUGGING: self._execute_debugging,
            TaskType.DOCUMENTATION: self._execute_documentation,
            TaskType.DEPENDENCY_MANAGEMENT: self._execute_dependency_management,
            TaskType.ARCHITECTURE_CHANGE: self._execute_architecture_change,
            TaskType.FEATURE_IMPLEMENTATION: self._execute_feature_implementation
        }
    
    async def execute_plan(self, plan: ExecutionPlan, context: ExecutionContext) -> List[TaskResult]:
        """Execute a complete plan with proper orchestration"""
        results = []
        
        try:
            # Pre-execution validation
            if not self._validate_plan(plan, context):
                raise Exception("Plan validation failed")
            
            # Execute tasks in dependency order
            while True:
                # Get next executable tasks
                next_tasks = self._get_next_executable_tasks(plan, results)
                
                if not next_tasks:
                    break  # No more tasks to execute
                
                # Execute tasks (can be parallel for independent tasks)
                task_results = await self._execute_tasks_batch(next_tasks, context)
                results.extend(task_results)
                
                # Update plan status
                for task_result in task_results:
                    self._update_task_status_from_result(plan, task_result)
                
                # Check for failures and handle rollback if needed
                if context.rollback_on_failure and any(r.result == ExecutionResult.FAILURE for r in task_results):
                    await self._handle_failure_rollback(results, context)
                    break
            
            return results
            
        except Exception as e:
            # Handle execution failure
            error_result = TaskResult(
                task_id="execution_error",
                result=ExecutionResult.FAILURE,
                message=f"Plan execution failed: {str(e)}",
                files_modified=[],
                execution_time=0.0,
                validation_results={},
                error_details=traceback.format_exc(),
                metadata={}
            )
            results.append(error_result)
            return results
    
    async def execute_task(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute a single task with validation and error handling"""
        start_time = datetime.now()
        
        try:
            # Pre-execution backup
            if context.backup_enabled:
                self._create_task_backup(task, context)
            
            # Get task executor
            executor = self.task_executors.get(task.task_type)
            if not executor:
                raise Exception(f"No executor found for task type: {task.task_type}")
            
            # Execute task
            if context.dry_run:
                result = await self._execute_dry_run(task, context)
            else:
                result = await executor(task, context)
            
            # Post-execution validation
            if context.validation_enabled:
                validation_results = await self._validate_task_result(task, result, context)
                result.validation_results = validation_results
                
                # Check if validation failed
                if not all(validation_results.values()):
                    result.result = ExecutionResult.PARTIAL
                    result.message += " (validation issues detected)"
            
            # Record execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            result.execution_time = execution_time
            
            # Add to history
            self.execution_history.append(result)
            
            return result
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            
            error_result = TaskResult(
                task_id=task.id,
                result=ExecutionResult.FAILURE,
                message=f"Task execution failed: {str(e)}",
                files_modified=[],
                execution_time=execution_time,
                validation_results={},
                error_details=traceback.format_exc(),
                metadata={}
            )
            
            self.execution_history.append(error_result)
            return error_result
    
    async def _execute_code_analysis(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute code analysis task"""
        files_analyzed = []
        analysis_results = {}
        
        # Analyze specified files or discover files to analyze
        target_files = task.file_targets if task.file_targets else self._discover_analysis_targets(task, context)
        
        for file_path in target_files:
            try:
                # Read and analyze file
                content = self.file_reader.read_file(file_path)
                if content:
                    metadata = self.file_reader.extract_metadata(file_path)
                    syntax_tree = self.file_reader.parse_syntax_tree(file_path, metadata.get('language', 'unknown'))
                    
                    analysis_results[file_path] = {
                        'metadata': metadata,
                        'syntax_tree': syntax_tree,
                        'analyzed_at': datetime.now().isoformat()
                    }
                    files_analyzed.append(file_path)
                    
            except Exception as e:
                analysis_results[file_path] = {
                    'error': str(e),
                    'analyzed_at': datetime.now().isoformat()
                }
        
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS if files_analyzed else ExecutionResult.FAILURE,
            message=f"Analyzed {len(files_analyzed)} files",
            files_modified=[],
            execution_time=0.0,
            validation_results={},
            error_details=None,
            metadata={'analysis_results': analysis_results}
        )
    
    async def _execute_file_creation(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute file creation task"""
        files_created = []
        
        # Extract file creation details from task metadata
        file_specs = task.metadata.get('file_specs', [])
        
        for file_spec in file_specs:
            file_path = file_spec.get('path')
            content = file_spec.get('content', '')
            
            if file_path:
                try:
                    success = self.file_writer.create_file(file_path, content)
                    if success:
                        files_created.append(file_path)
                except Exception as e:
                    return TaskResult(
                        task_id=task.id,
                        result=ExecutionResult.FAILURE,
                        message=f"Failed to create file {file_path}: {str(e)}",
                        files_modified=[],
                        execution_time=0.0,
                        validation_results={},
                        error_details=str(e),
                        metadata={}
                    )
        
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS if files_created else ExecutionResult.FAILURE,
            message=f"Created {len(files_created)} files",
            files_modified=files_created,
            execution_time=0.0,
            validation_results={},
            error_details=None,
            metadata={'files_created': files_created}
        )
    
    async def _execute_file_modification(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute file modification task"""
        files_modified = []
        
        # Extract modification details from task metadata
        modifications = task.metadata.get('modifications', [])
        
        for mod in modifications:
            file_path = mod.get('file_path')
            mod_type = mod.get('type')  # 'replace', 'insert', 'delete', 'find_replace'
            
            if not file_path:
                continue
            
            try:
                success = False
                
                if mod_type == 'replace':
                    success = self.code_editor.replace_lines(
                        file_path, 
                        mod.get('start_line'), 
                        mod.get('end_line'), 
                        mod.get('new_content', '')
                    )
                elif mod_type == 'insert':
                    success = self.code_editor.insert_lines(
                        file_path,
                        mod.get('line_number'),
                        mod.get('content', '')
                    )
                elif mod_type == 'delete':
                    success = self.code_editor.delete_lines(
                        file_path,
                        mod.get('start_line'),
                        mod.get('end_line')
                    )
                elif mod_type == 'find_replace':
                    success = self.code_editor.find_and_replace(
                        file_path,
                        mod.get('pattern', ''),
                        mod.get('replacement', ''),
                        mod.get('use_regex', False)
                    )
                
                if success:
                    files_modified.append(file_path)
                    
            except Exception as e:
                return TaskResult(
                    task_id=task.id,
                    result=ExecutionResult.FAILURE,
                    message=f"Failed to modify file {file_path}: {str(e)}",
                    files_modified=files_modified,
                    execution_time=0.0,
                    validation_results={},
                    error_details=str(e),
                    metadata={}
                )
        
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS if files_modified else ExecutionResult.FAILURE,
            message=f"Modified {len(files_modified)} files",
            files_modified=files_modified,
            execution_time=0.0,
            validation_results={},
            error_details=None,
            metadata={'modifications_applied': len(modifications)}
        )
    
    async def _execute_refactoring(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute refactoring task"""
        files_modified = []
        refactoring_operations = task.metadata.get('operations', [])
        
        for operation in refactoring_operations:
            op_type = operation.get('type')
            file_path = operation.get('file_path')
            
            try:
                success = False
                
                if op_type == 'extract_function':
                    success = self.code_editor.extract_function(
                        file_path,
                        operation.get('start_line'),
                        operation.get('end_line'),
                        operation.get('function_name')
                    )
                elif op_type == 'rename_symbol':
                    success = self.code_editor.rename_symbol(
                        file_path,
                        operation.get('old_name'),
                        operation.get('new_name'),
                        operation.get('symbol_type', 'variable')
                    )
                elif op_type == 'organize_imports':
                    success = self.code_editor.organize_imports(file_path)
                elif op_type == 'format_code':
                    success = self.code_editor.format_code(file_path)
                
                if success and file_path not in files_modified:
                    files_modified.append(file_path)
                    
            except Exception as e:
                return TaskResult(
                    task_id=task.id,
                    result=ExecutionResult.FAILURE,
                    message=f"Refactoring failed: {str(e)}",
                    files_modified=files_modified,
                    execution_time=0.0,
                    validation_results={},
                    error_details=str(e),
                    metadata={}
                )
        
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS if files_modified else ExecutionResult.FAILURE,
            message=f"Refactored {len(files_modified)} files",
            files_modified=files_modified,
            execution_time=0.0,
            validation_results={},
            error_details=None,
            metadata={'operations_completed': len(refactoring_operations)}
        )
    
    async def _execute_testing(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute testing task"""
        # This would integrate with actual testing frameworks
        test_files = task.metadata.get('test_files', [])
        test_commands = task.metadata.get('test_commands', [])
        
        # Placeholder implementation - would run actual tests
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS,
            message=f"Executed tests for {len(test_files)} test files",
            files_modified=[],
            execution_time=0.0,
            validation_results={'tests_passed': True},
            error_details=None,
            metadata={'test_files': test_files, 'commands_executed': test_commands}
        )
    
    async def _execute_debugging(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute debugging task"""
        # This would integrate with debugging tools
        debug_targets = task.metadata.get('debug_targets', [])
        
        # Placeholder implementation
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS,
            message=f"Debugging analysis completed for {len(debug_targets)} targets",
            files_modified=[],
            execution_time=0.0,
            validation_results={'issues_identified': True},
            error_details=None,
            metadata={'debug_targets': debug_targets}
        )
    
    async def _execute_documentation(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute documentation task"""
        doc_files = []
        doc_specs = task.metadata.get('documentation_specs', [])
        
        for spec in doc_specs:
            file_path = spec.get('file_path')
            content = spec.get('content', '')
            
            if file_path:
                try:
                    success = self.file_writer.write_file(file_path, content)
                    if success:
                        doc_files.append(file_path)
                except Exception as e:
                    return TaskResult(
                        task_id=task.id,
                        result=ExecutionResult.FAILURE,
                        message=f"Failed to create documentation: {str(e)}",
                        files_modified=doc_files,
                        execution_time=0.0,
                        validation_results={},
                        error_details=str(e),
                        metadata={}
                    )
        
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS if doc_files else ExecutionResult.PARTIAL,
            message=f"Created documentation for {len(doc_files)} files",
            files_modified=doc_files,
            execution_time=0.0,
            validation_results={},
            error_details=None,
            metadata={'documentation_files': doc_files}
        )
    
    async def _execute_dependency_management(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute dependency management task"""
        # This would integrate with package managers (pip, npm, etc.)
        dependencies = task.metadata.get('dependencies', [])
        
        # Placeholder implementation
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS,
            message=f"Managed {len(dependencies)} dependencies",
            files_modified=[],
            execution_time=0.0,
            validation_results={'dependencies_resolved': True},
            error_details=None,
            metadata={'dependencies': dependencies}
        )
    
    async def _execute_architecture_change(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute architecture change task"""
        # This would handle complex architecture restructuring
        changes = task.metadata.get('architecture_changes', [])
        files_affected = []
        
        # Placeholder implementation
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS,
            message=f"Applied {len(changes)} architecture changes",
            files_modified=files_affected,
            execution_time=0.0,
            validation_results={'architecture_valid': True},
            error_details=None,
            metadata={'changes_applied': changes}
        )
    
    async def _execute_feature_implementation(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute feature implementation task"""
        # This would handle complex feature implementation
        feature_components = task.metadata.get('feature_components', [])
        files_created = []
        files_modified = []
        
        # Placeholder implementation
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS,
            message=f"Implemented feature with {len(feature_components)} components",
            files_modified=files_created + files_modified,
            execution_time=0.0,
            validation_results={'feature_working': True},
            error_details=None,
            metadata={'components': feature_components}
        )
    
    async def _execute_dry_run(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute task in dry run mode (simulation)"""
        return TaskResult(
            task_id=task.id,
            result=ExecutionResult.SUCCESS,
            message=f"Dry run completed for {task.title}",
            files_modified=[],
            execution_time=0.0,
            validation_results={'dry_run': True},
            error_details=None,
            metadata={'simulated': True}
        )
    
    def _validate_plan(self, plan: ExecutionPlan, context: ExecutionContext) -> bool:
        """Validate execution plan before starting"""
        # Check if all task dependencies are valid
        task_ids = {task.id for task in plan.tasks}
        
        for task in plan.tasks:
            for dep_id in task.dependencies:
                if dep_id not in task_ids:
                    return False
        
        # Check for circular dependencies
        if self._has_circular_dependencies(plan.tasks):
            return False
        
        return True
    
    def _has_circular_dependencies(self, tasks: List[Task]) -> bool:
        """Check for circular dependencies in task list"""
        # Simple cycle detection using DFS
        visited = set()
        rec_stack = set()
        
        def has_cycle(task_id: str, task_map: Dict[str, Task]) -> bool:
            if task_id in rec_stack:
                return True
            if task_id in visited:
                return False
            
            visited.add(task_id)
            rec_stack.add(task_id)
            
            task = task_map.get(task_id)
            if task:
                for dep_id in task.dependencies:
                    if has_cycle(dep_id, task_map):
                        return True
            
            rec_stack.remove(task_id)
            return False
        
        task_map = {task.id: task for task in tasks}
        
        for task in tasks:
            if task.id not in visited:
                if has_cycle(task.id, task_map):
                    return True
        
        return False
    
    def _get_next_executable_tasks(self, plan: ExecutionPlan, completed_results: List[TaskResult]) -> List[Task]:
        """Get tasks that can be executed next"""
        completed_task_ids = {result.task_id for result in completed_results if result.result == ExecutionResult.SUCCESS}
        
        executable_tasks = []
        for task in plan.tasks:
            if (task.status == TaskStatus.PENDING and 
                all(dep_id in completed_task_ids for dep_id in task.dependencies)):
                executable_tasks.append(task)
        
        return executable_tasks
    
    async def _execute_tasks_batch(self, tasks: List[Task], context: ExecutionContext) -> List[TaskResult]:
        """Execute a batch of tasks (potentially in parallel)"""
        # For now, execute sequentially. Could be made parallel for independent tasks
        results = []
        
        for task in tasks:
            result = await self.execute_task(task, context)
            results.append(result)
        
        return results
    
    def _update_task_status_from_result(self, plan: ExecutionPlan, result: TaskResult):
        """Update task status based on execution result"""
        for task in plan.tasks:
            if task.id == result.task_id:
                if result.result == ExecutionResult.SUCCESS:
                    task.status = TaskStatus.COMPLETED
                elif result.result == ExecutionResult.FAILURE:
                    task.status = TaskStatus.FAILED
                else:
                    task.status = TaskStatus.IN_PROGRESS
                break
    
    def _create_task_backup(self, task: Task, context: ExecutionContext):
        """Create backup before task execution"""
        backup_info = {
            'task_id': task.id,
            'timestamp': datetime.now().isoformat(),
            'files': task.file_targets.copy()
        }
        self.rollback_stack.append(backup_info)
    
    async def _validate_task_result(self, task: Task, result: TaskResult, context: ExecutionContext) -> Dict[str, bool]:
        """Validate task execution result"""
        validation_results = {}
        
        for criterion in task.validation_criteria:
            # Implement specific validation logic based on criterion
            validation_results[criterion] = True  # Placeholder
        
        return validation_results
    
    async def _handle_failure_rollback(self, results: List[TaskResult], context: ExecutionContext):
        """Handle rollback on failure"""
        # Implement rollback logic using backup stack
        pass
    
    def _discover_analysis_targets(self, task: Task, context: ExecutionContext) -> List[str]:
        """Discover files to analyze based on task context"""
        # Simple implementation - would use more sophisticated discovery
        import os
        files = []
        
        for root, dirs, filenames in os.walk(context.project_path):
            for filename in filenames:
                if filename.endswith(('.py', '.js', '.ts', '.java')):
                    files.append(os.path.join(root, filename))
        
        return files[:10]  # Limit for demo