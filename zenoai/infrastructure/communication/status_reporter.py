"""
Status Reporter Module - Provides real-time status updates during task execution
"""

import time
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
from ..planning.task_planner import Task, TaskStatus, ExecutionPlan
from ..planning.execution_engine import TaskResult, ExecutionResult


class StatusLevel(Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


@dataclass
class StatusUpdate:
    """Represents a status update message"""
    level: StatusLevel
    message: str
    timestamp: datetime
    task_id: Optional[str]
    plan_id: Optional[str]
    progress_percentage: Optional[float]
    metadata: Dict[str, Any]


class StatusReporter:
    """Handles real-time status reporting and progress tracking"""
    
    def __init__(self):
        self.status_history: List[StatusUpdate] = []
        self.subscribers: List[Callable[[StatusUpdate], None]] = []
        self.current_plan: Optional[ExecutionPlan] = None
        self.plan_progress: Dict[str, Dict[str, Any]] = {}
        
    def subscribe(self, callback: Callable[[StatusUpdate], None]):
        """Subscribe to status updates"""
        self.subscribers.append(callback)
    
    def unsubscribe(self, callback: Callable[[StatusUpdate], None]):
        """Unsubscribe from status updates"""
        if callback in self.subscribers:
            self.subscribers.remove(callback)
    
    def report_status(self, level: StatusLevel, message: str, 
                     task_id: Optional[str] = None, plan_id: Optional[str] = None,
                     progress_percentage: Optional[float] = None,
                     metadata: Dict[str, Any] = None) -> StatusUpdate:
        """Report a status update"""
        update = StatusUpdate(
            level=level,
            message=message,
            timestamp=datetime.now(),
            task_id=task_id,
            plan_id=plan_id,
            progress_percentage=progress_percentage,
            metadata=metadata or {}
        )
        
        # Add to history
        self.status_history.append(update)
        
        # Notify subscribers
        for subscriber in self.subscribers:
            try:
                subscriber(update)
            except Exception:
                pass  # Don't let subscriber errors break reporting
        
        return update
    
    def start_plan_execution(self, plan: ExecutionPlan):
        """Report start of plan execution"""
        self.current_plan = plan
        self.plan_progress[plan.id] = {
            'started_at': datetime.now(),
            'total_tasks': len(plan.tasks),
            'completed_tasks': 0,
            'failed_tasks': 0,
            'current_phase': 'initialization'
        }
        
        self.report_status(
            StatusLevel.INFO,
            f"[PLANNING] Starting execution plan: {plan.title}",
            plan_id=plan.id,
            progress_percentage=0.0,
            metadata={
                'total_tasks': len(plan.tasks),
                'estimated_effort': plan.total_estimated_effort
            }
        )
        
        # Report task breakdown
        for i, task in enumerate(plan.tasks, 1):
            self.report_status(
                StatusLevel.DEBUG,
                f"  {i}. {task.title}",
                task_id=task.id,
                plan_id=plan.id,
                metadata={'task_type': task.task_type.value, 'priority': task.priority.value}
            )
    
    def start_task_execution(self, task: Task):
        """Report start of task execution"""
        # Update plan progress
        if self.current_plan and task.id in [t.id for t in self.current_plan.tasks]:
            progress = self.plan_progress.get(self.current_plan.id, {})
            progress['current_phase'] = f"executing_{task.task_type.value}"
        
        self.report_status(
            StatusLevel.INFO,
            f"[IMPLEMENTING] {task.title}",
            task_id=task.id,
            plan_id=self.current_plan.id if self.current_plan else None,
            metadata={
                'task_type': task.task_type.value,
                'estimated_effort': task.estimated_effort,
                'dependencies': task.dependencies
            }
        )
    
    def report_task_progress(self, task: Task, progress_message: str, 
                           progress_percentage: Optional[float] = None):
        """Report progress within a task"""
        self.report_status(
            StatusLevel.INFO,
            f"→ {progress_message}",
            task_id=task.id,
            plan_id=self.current_plan.id if self.current_plan else None,
            progress_percentage=progress_percentage,
            metadata={'progress_type': 'task_progress'}
        )
    
    def complete_task_execution(self, task: Task, result: TaskResult):
        """Report completion of task execution"""
        # Update plan progress
        if self.current_plan and self.current_plan.id in self.plan_progress:
            progress = self.plan_progress[self.current_plan.id]
            
            if result.result == ExecutionResult.SUCCESS:
                progress['completed_tasks'] += 1
                level = StatusLevel.SUCCESS
                status_icon = "✓"
            elif result.result == ExecutionResult.FAILURE:
                progress['failed_tasks'] += 1
                level = StatusLevel.ERROR
                status_icon = "✗"
            else:
                level = StatusLevel.WARNING
                status_icon = "⚠"
            
            # Calculate overall progress
            total_tasks = progress['total_tasks']
            completed_tasks = progress['completed_tasks']
            overall_progress = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
            
            self.report_status(
                level,
                f"{status_icon} {task.title} - {result.message}",
                task_id=task.id,
                plan_id=self.current_plan.id,
                progress_percentage=overall_progress,
                metadata={
                    'execution_time': result.execution_time,
                    'files_modified': result.files_modified,
                    'validation_results': result.validation_results
                }
            )
    
    def complete_plan_execution(self, plan: ExecutionPlan, results: List[TaskResult]):
        """Report completion of plan execution"""
        if plan.id in self.plan_progress:
            progress = self.plan_progress[plan.id]
            progress['completed_at'] = datetime.now()
            progress['final_phase'] = 'completed'
        
        # Calculate summary statistics
        successful_tasks = len([r for r in results if r.result == ExecutionResult.SUCCESS])
        failed_tasks = len([r for r in results if r.result == ExecutionResult.FAILURE])
        total_time = sum(r.execution_time for r in results)
        
        if failed_tasks == 0:
            level = StatusLevel.SUCCESS
            message = f"[COMPLETE] {plan.title} completed successfully!"
        elif successful_tasks > 0:
            level = StatusLevel.WARNING
            message = f"[COMPLETE] {plan.title} completed with {failed_tasks} failures"
        else:
            level = StatusLevel.ERROR
            message = f"[COMPLETE] {plan.title} failed"
        
        self.report_status(
            level,
            message,
            plan_id=plan.id,
            progress_percentage=100.0,
            metadata={
                'successful_tasks': successful_tasks,
                'failed_tasks': failed_tasks,
                'total_execution_time': total_time,
                'files_modified': list(set(f for r in results for f in r.files_modified))
            }
        )
        
        # Report summary
        self.report_execution_summary(plan, results)
    
    def report_execution_summary(self, plan: ExecutionPlan, results: List[TaskResult]):
        """Report detailed execution summary"""
        summary_lines = []
        summary_lines.append("")
        summary_lines.append("Summary:")
        
        # Task completion breakdown
        successful_tasks = [r for r in results if r.result == ExecutionResult.SUCCESS]
        failed_tasks = [r for r in results if r.result == ExecutionResult.FAILURE]
        
        summary_lines.append(f"- Tasks completed successfully: {len(successful_tasks)}")
        summary_lines.append(f"- Tasks failed: {len(failed_tasks)}")
        
        # Files modified
        all_modified_files = set()
        for result in results:
            all_modified_files.update(result.files_modified)
        
        if all_modified_files:
            summary_lines.append(f"- Files modified: {len(all_modified_files)}")
            for file_path in sorted(all_modified_files):
                summary_lines.append(f"  • {file_path}")
        
        # Execution time
        total_time = sum(r.execution_time for r in results)
        summary_lines.append(f"- Total execution time: {total_time:.2f} seconds")
        
        summary_message = "\n".join(summary_lines)
        
        self.report_status(
            StatusLevel.INFO,
            summary_message,
            plan_id=plan.id,
            metadata={'summary': True, 'results': [r.__dict__ for r in results]}
        )
    
    def report_analysis_phase(self, phase_name: str, details: str):
        """Report analysis phase progress"""
        self.report_status(
            StatusLevel.INFO,
            f"[ANALYZING] {phase_name}",
            metadata={'phase': 'analysis', 'details': details}
        )
    
    def report_planning_phase(self, step: str, details: str):
        """Report planning phase progress"""
        self.report_status(
            StatusLevel.INFO,
            f"[PLANNING] {step}",
            metadata={'phase': 'planning', 'details': details}
        )
    
    def report_validation_phase(self, validation_type: str, result: bool, details: str = ""):
        """Report validation phase progress"""
        level = StatusLevel.SUCCESS if result else StatusLevel.WARNING
        status_icon = "✓" if result else "⚠"
        
        self.report_status(
            level,
            f"[TESTING] {status_icon} {validation_type}",
            metadata={'phase': 'validation', 'result': result, 'details': details}
        )
    
    def report_error(self, error_message: str, task_id: Optional[str] = None, 
                    exception: Optional[Exception] = None):
        """Report error occurrence"""
        metadata = {'error': True}
        if exception:
            metadata['exception_type'] = type(exception).__name__
            metadata['exception_message'] = str(exception)
        
        self.report_status(
            StatusLevel.ERROR,
            f"Error: {error_message}",
            task_id=task_id,
            plan_id=self.current_plan.id if self.current_plan else None,
            metadata=metadata
        )
    
    def report_warning(self, warning_message: str, task_id: Optional[str] = None):
        """Report warning"""
        self.report_status(
            StatusLevel.WARNING,
            f"Warning: {warning_message}",
            task_id=task_id,
            plan_id=self.current_plan.id if self.current_plan else None,
            metadata={'warning': True}
        )
    
    def report_debug(self, debug_message: str, task_id: Optional[str] = None,
                    debug_data: Any = None):
        """Report debug information"""
        metadata = {'debug': True}
        if debug_data:
            metadata['debug_data'] = debug_data
        
        self.report_status(
            StatusLevel.DEBUG,
            debug_message,
            task_id=task_id,
            plan_id=self.current_plan.id if self.current_plan else None,
            metadata=metadata
        )
    
    def get_plan_progress(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """Get current progress for a plan"""
        return self.plan_progress.get(plan_id)
    
    def get_status_history(self, 
                          level_filter: Optional[StatusLevel] = None,
                          task_id_filter: Optional[str] = None,
                          plan_id_filter: Optional[str] = None,
                          limit: Optional[int] = None) -> List[StatusUpdate]:
        """Get filtered status history"""
        filtered_history = self.status_history
        
        if level_filter:
            filtered_history = [s for s in filtered_history if s.level == level_filter]
        
        if task_id_filter:
            filtered_history = [s for s in filtered_history if s.task_id == task_id_filter]
        
        if plan_id_filter:
            filtered_history = [s for s in filtered_history if s.plan_id == plan_id_filter]
        
        if limit:
            filtered_history = filtered_history[-limit:]
        
        return filtered_history
    
    def clear_history(self):
        """Clear status history"""
        self.status_history.clear()
        self.plan_progress.clear()
    
    def export_status_log(self, file_path: str, format_type: str = "json"):
        """Export status history to file"""
        import json
        
        if format_type == "json":
            data = {
                'status_history': [
                    {
                        'level': s.level.value,
                        'message': s.message,
                        'timestamp': s.timestamp.isoformat(),
                        'task_id': s.task_id,
                        'plan_id': s.plan_id,
                        'progress_percentage': s.progress_percentage,
                        'metadata': s.metadata
                    }
                    for s in self.status_history
                ],
                'plan_progress': self.plan_progress
            }
            
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
        
        elif format_type == "text":
            with open(file_path, 'w') as f:
                for status in self.status_history:
                    f.write(f"[{status.timestamp}] {status.level.value.upper()}: {status.message}\n")
    
    def get_current_status(self) -> Optional[StatusUpdate]:
        """Get the most recent status update"""
        return self.status_history[-1] if self.status_history else None
    
    def is_execution_active(self) -> bool:
        """Check if there's an active execution"""
        return self.current_plan is not None and any(
            progress.get('final_phase') != 'completed' 
            for progress in self.plan_progress.values()
        )