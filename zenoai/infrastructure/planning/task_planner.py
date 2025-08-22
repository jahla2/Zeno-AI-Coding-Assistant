"""
Task Planner Module - Decomposes user requests into actionable subtasks
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
from ..analysis.static_analyzer import AnalysisResult
from ..analysis.context_analyzer import ContextAnalysisResult


class TaskType(Enum):
    CODE_ANALYSIS = "code_analysis"
    FILE_CREATION = "file_creation"
    FILE_MODIFICATION = "file_modification"
    REFACTORING = "refactoring"
    TESTING = "testing"
    DEBUGGING = "debugging"
    DOCUMENTATION = "documentation"
    DEPENDENCY_MANAGEMENT = "dependency_management"
    ARCHITECTURE_CHANGE = "architecture_change"
    FEATURE_IMPLEMENTATION = "feature_implementation"


class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    """Represents a single task in the execution plan"""
    id: str
    title: str
    description: str
    task_type: TaskType
    priority: Priority
    status: TaskStatus
    dependencies: List[str]
    estimated_effort: int  # in minutes
    file_targets: List[str]
    validation_criteria: List[str]
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


@dataclass
class ExecutionPlan:
    """Represents a complete execution plan for a user request"""
    id: str
    title: str
    description: str
    tasks: List[Task]
    total_estimated_effort: int
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]


class TaskPlanner:
    """Plans and decomposes user requests into executable tasks"""
    
    REQUEST_PATTERNS = {
        'add_feature': {
            'patterns': [
                r'add\s+(?:a\s+)?(.+?)\s+(?:feature|functionality)',
                r'implement\s+(.+)',
                r'create\s+(?:a\s+)?(.+?)\s+(?:feature|system|component)',
                r'build\s+(?:a\s+)?(.+)'
            ],
            'task_types': [TaskType.CODE_ANALYSIS, TaskType.FEATURE_IMPLEMENTATION, TaskType.TESTING]
        },
        'fix_bug': {
            'patterns': [
                r'fix\s+(?:the\s+)?(.+?)\s+(?:bug|issue|error)',
                r'debug\s+(.+)',
                r'resolve\s+(.+?)\s+(?:issue|problem)',
                r'correct\s+(.+)'
            ],
            'task_types': [TaskType.CODE_ANALYSIS, TaskType.DEBUGGING, TaskType.FILE_MODIFICATION, TaskType.TESTING]
        },
        'refactor': {
            'patterns': [
                r'refactor\s+(.+)',
                r'improve\s+(.+?)\s+(?:code|structure)',
                r'optimize\s+(.+)',
                r'clean\s+up\s+(.+)'
            ],
            'task_types': [TaskType.CODE_ANALYSIS, TaskType.REFACTORING, TaskType.TESTING]
        },
        'add_tests': {
            'patterns': [
                r'add\s+tests?\s+(?:for\s+)?(.+)',
                r'test\s+(.+)',
                r'write\s+tests?\s+(?:for\s+)?(.+)',
                r'create\s+test\s+(?:cases?\s+)?(?:for\s+)?(.+)'
            ],
            'task_types': [TaskType.CODE_ANALYSIS, TaskType.TESTING]
        },
        'add_documentation': {
            'patterns': [
                r'document\s+(.+)',
                r'add\s+documentation\s+(?:for\s+)?(.+)',
                r'write\s+docs?\s+(?:for\s+)?(.+)',
                r'create\s+documentation\s+(?:for\s+)?(.+)'
            ],
            'task_types': [TaskType.CODE_ANALYSIS, TaskType.DOCUMENTATION]
        },
        'update_dependencies': {
            'patterns': [
                r'update\s+(?:the\s+)?dependencies',
                r'upgrade\s+(.+?)\s+(?:package|dependency|library)',
                r'install\s+(.+?)\s+(?:package|dependency|library)',
                r'add\s+(.+?)\s+(?:package|dependency|library)'
            ],
            'task_types': [TaskType.DEPENDENCY_MANAGEMENT, TaskType.TESTING]
        },
        'architecture_change': {
            'patterns': [
                r'restructure\s+(.+)',
                r'reorganize\s+(.+)',
                r'change\s+(?:the\s+)?architecture\s+(?:of\s+)?(.+)',
                r'migrate\s+(?:to\s+)?(.+)'
            ],
            'task_types': [TaskType.CODE_ANALYSIS, TaskType.ARCHITECTURE_CHANGE, TaskType.TESTING]
        }
    }
    
    def __init__(self):
        self.plans: Dict[str, ExecutionPlan] = {}
        self.task_counter = 0
        self.plan_counter = 0
    
    def create_plan(self, user_request: str, context: Optional[ContextAnalysisResult] = None,
                   static_analysis: Optional[Dict[str, AnalysisResult]] = None) -> ExecutionPlan:
        """Create an execution plan from a user request"""
        self.plan_counter += 1
        plan_id = f"plan_{self.plan_counter}"
        
        # Parse the user request
        request_type, target_entity = self._parse_request(user_request)
        
        # Generate tasks based on request type
        tasks = self._generate_tasks(request_type, target_entity, user_request, context, static_analysis)
        
        # Calculate total effort
        total_effort = sum(task.estimated_effort for task in tasks)
        
        # Create execution plan
        plan = ExecutionPlan(
            id=plan_id,
            title=self._generate_plan_title(request_type, target_entity),
            description=user_request,
            tasks=tasks,
            total_estimated_effort=total_effort,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            metadata={
                'request_type': request_type,
                'target_entity': target_entity,
                'context_available': context is not None,
                'static_analysis_available': static_analysis is not None
            }
        )
        
        self.plans[plan_id] = plan
        return plan
    
    def _parse_request(self, user_request: str) -> Tuple[str, str]:
        """Parse user request to determine type and target entity"""
        request_lower = user_request.lower()
        
        for request_type, config in self.REQUEST_PATTERNS.items():
            for pattern in config['patterns']:
                match = re.search(pattern, request_lower)
                if match:
                    target_entity = match.group(1) if match.groups() else ""
                    return request_type, target_entity.strip()
        
        # Default case
        return 'general', user_request
    
    def _generate_tasks(self, request_type: str, target_entity: str, user_request: str,
                       context: Optional[ContextAnalysisResult], 
                       static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks based on request type and context"""
        
        if request_type == 'add_feature':
            return self._generate_feature_tasks(target_entity, user_request, context, static_analysis)
        elif request_type == 'fix_bug':
            return self._generate_bug_fix_tasks(target_entity, user_request, context, static_analysis)
        elif request_type == 'refactor':
            return self._generate_refactor_tasks(target_entity, user_request, context, static_analysis)
        elif request_type == 'add_tests':
            return self._generate_test_tasks(target_entity, user_request, context, static_analysis)
        elif request_type == 'add_documentation':
            return self._generate_documentation_tasks(target_entity, user_request, context, static_analysis)
        elif request_type == 'update_dependencies':
            return self._generate_dependency_tasks(target_entity, user_request, context, static_analysis)
        elif request_type == 'architecture_change':
            return self._generate_architecture_tasks(target_entity, user_request, context, static_analysis)
        else:
            return self._generate_general_tasks(user_request, context, static_analysis)
    
    def _generate_feature_tasks(self, feature_name: str, user_request: str,
                               context: Optional[ContextAnalysisResult],
                               static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for feature implementation"""
        tasks = []
        
        # Task 1: Analyze existing codebase
        tasks.append(self._create_task(
            title=f"Analyze codebase for {feature_name} integration",
            description=f"Analyze the existing codebase to understand where and how to implement {feature_name}",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.HIGH,
            estimated_effort=15,
            validation_criteria=[
                "Identify integration points",
                "Understand existing patterns",
                "Map dependencies"
            ]
        ))
        
        # Task 2: Design feature architecture
        tasks.append(self._create_task(
            title=f"Design {feature_name} architecture",
            description=f"Design the architecture and components needed for {feature_name}",
            task_type=TaskType.ARCHITECTURE_CHANGE,
            priority=Priority.HIGH,
            estimated_effort=20,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "Define component interfaces",
                "Plan data flow",
                "Consider scalability"
            ]
        ))
        
        # Task 3: Implement core functionality
        tasks.append(self._create_task(
            title=f"Implement {feature_name} core functionality",
            description=f"Implement the main components and logic for {feature_name}",
            task_type=TaskType.FEATURE_IMPLEMENTATION,
            priority=Priority.HIGH,
            estimated_effort=45,
            dependencies=[tasks[1].id],
            validation_criteria=[
                "Core functionality works",
                "Follows existing patterns",
                "Handles edge cases"
            ]
        ))
        
        # Task 4: Add integration points
        tasks.append(self._create_task(
            title=f"Integrate {feature_name} with existing system",
            description=f"Connect {feature_name} with the existing codebase",
            task_type=TaskType.FILE_MODIFICATION,
            priority=Priority.MEDIUM,
            estimated_effort=25,
            dependencies=[tasks[2].id],
            validation_criteria=[
                "Integration points work",
                "No breaking changes",
                "Maintains backward compatibility"
            ]
        ))
        
        # Task 5: Add tests
        tasks.append(self._create_task(
            title=f"Add tests for {feature_name}",
            description=f"Create comprehensive tests for {feature_name}",
            task_type=TaskType.TESTING,
            priority=Priority.HIGH,
            estimated_effort=30,
            dependencies=[tasks[3].id],
            validation_criteria=[
                "Unit tests pass",
                "Integration tests pass",
                "Edge cases covered"
            ]
        ))
        
        # Task 6: Update documentation
        tasks.append(self._create_task(
            title=f"Document {feature_name}",
            description=f"Add documentation for {feature_name}",
            task_type=TaskType.DOCUMENTATION,
            priority=Priority.MEDIUM,
            estimated_effort=15,
            dependencies=[tasks[4].id],
            validation_criteria=[
                "API documented",
                "Usage examples provided",
                "README updated"
            ]
        ))
        
        return tasks
    
    def _generate_bug_fix_tasks(self, bug_description: str, user_request: str,
                               context: Optional[ContextAnalysisResult],
                               static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for bug fixing"""
        tasks = []
        
        # Task 1: Analyze and reproduce bug
        tasks.append(self._create_task(
            title=f"Analyze and reproduce {bug_description} bug",
            description=f"Understand the bug, reproduce it, and identify root cause",
            task_type=TaskType.DEBUGGING,
            priority=Priority.CRITICAL,
            estimated_effort=20,
            validation_criteria=[
                "Bug reproduced",
                "Root cause identified",
                "Impact assessed"
            ]
        ))
        
        # Task 2: Design fix strategy
        tasks.append(self._create_task(
            title=f"Design fix strategy for {bug_description}",
            description="Plan the approach to fix the bug without breaking existing functionality",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.HIGH,
            estimated_effort=10,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "Fix strategy defined",
                "Risk assessment done",
                "Testing plan created"
            ]
        ))
        
        # Task 3: Implement fix
        tasks.append(self._create_task(
            title=f"Implement fix for {bug_description}",
            description="Apply the fix to resolve the bug",
            task_type=TaskType.FILE_MODIFICATION,
            priority=Priority.CRITICAL,
            estimated_effort=25,
            dependencies=[tasks[1].id],
            validation_criteria=[
                "Bug fixed",
                "No new bugs introduced",
                "Code quality maintained"
            ]
        ))
        
        # Task 4: Add regression tests
        tasks.append(self._create_task(
            title=f"Add regression tests for {bug_description}",
            description="Create tests to prevent the bug from reoccurring",
            task_type=TaskType.TESTING,
            priority=Priority.HIGH,
            estimated_effort=15,
            dependencies=[tasks[2].id],
            validation_criteria=[
                "Regression tests pass",
                "Bug scenario covered",
                "All existing tests pass"
            ]
        ))
        
        return tasks
    
    def _generate_refactor_tasks(self, target: str, user_request: str,
                                context: Optional[ContextAnalysisResult],
                                static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for refactoring"""
        tasks = []
        
        # Task 1: Analyze current code
        tasks.append(self._create_task(
            title=f"Analyze {target} for refactoring opportunities",
            description=f"Analyze the current state of {target} and identify improvement areas",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.MEDIUM,
            estimated_effort=15,
            validation_criteria=[
                "Code smells identified",
                "Improvement opportunities found",
                "Refactoring scope defined"
            ]
        ))
        
        # Task 2: Plan refactoring approach
        tasks.append(self._create_task(
            title=f"Plan {target} refactoring approach",
            description="Design the refactoring strategy to improve code quality",
            task_type=TaskType.ARCHITECTURE_CHANGE,
            priority=Priority.MEDIUM,
            estimated_effort=10,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "Refactoring plan created",
                "Risk mitigation planned",
                "Testing strategy defined"
            ]
        ))
        
        # Task 3: Execute refactoring
        tasks.append(self._create_task(
            title=f"Execute {target} refactoring",
            description="Apply the planned refactoring changes",
            task_type=TaskType.REFACTORING,
            priority=Priority.MEDIUM,
            estimated_effort=35,
            dependencies=[tasks[1].id],
            validation_criteria=[
                "Code quality improved",
                "Functionality preserved",
                "Performance maintained"
            ]
        ))
        
        # Task 4: Validate refactoring
        tasks.append(self._create_task(
            title=f"Validate {target} refactoring",
            description="Ensure refactoring didn't break functionality",
            task_type=TaskType.TESTING,
            priority=Priority.HIGH,
            estimated_effort=20,
            dependencies=[tasks[2].id],
            validation_criteria=[
                "All tests pass",
                "No regression introduced",
                "Performance benchmarks met"
            ]
        ))
        
        return tasks
    
    def _generate_test_tasks(self, target: str, user_request: str,
                            context: Optional[ContextAnalysisResult],
                            static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for adding tests"""
        tasks = []
        
        # Task 1: Analyze test coverage
        tasks.append(self._create_task(
            title=f"Analyze test coverage for {target}",
            description=f"Analyze existing test coverage and identify gaps for {target}",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.MEDIUM,
            estimated_effort=10,
            validation_criteria=[
                "Current coverage assessed",
                "Testing gaps identified",
                "Test strategy planned"
            ]
        ))
        
        # Task 2: Create unit tests
        tasks.append(self._create_task(
            title=f"Create unit tests for {target}",
            description=f"Implement comprehensive unit tests for {target}",
            task_type=TaskType.TESTING,
            priority=Priority.HIGH,
            estimated_effort=25,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "Unit tests created",
                "Edge cases covered",
                "Tests pass"
            ]
        ))
        
        # Task 3: Create integration tests
        tasks.append(self._create_task(
            title=f"Create integration tests for {target}",
            description=f"Implement integration tests for {target}",
            task_type=TaskType.TESTING,
            priority=Priority.MEDIUM,
            estimated_effort=20,
            dependencies=[tasks[1].id],
            validation_criteria=[
                "Integration tests created",
                "System interactions tested",
                "Tests pass"
            ]
        ))
        
        return tasks
    
    def _generate_documentation_tasks(self, target: str, user_request: str,
                                     context: Optional[ContextAnalysisResult],
                                     static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for adding documentation"""
        tasks = []
        
        # Task 1: Analyze documentation needs
        tasks.append(self._create_task(
            title=f"Analyze documentation needs for {target}",
            description=f"Assess current documentation and identify what needs to be documented for {target}",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.LOW,
            estimated_effort=10,
            validation_criteria=[
                "Documentation gaps identified",
                "Target audience defined",
                "Documentation plan created"
            ]
        ))
        
        # Task 2: Create API documentation
        tasks.append(self._create_task(
            title=f"Create API documentation for {target}",
            description=f"Document the API and interfaces for {target}",
            task_type=TaskType.DOCUMENTATION,
            priority=Priority.MEDIUM,
            estimated_effort=20,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "API documented",
                "Parameters explained",
                "Examples provided"
            ]
        ))
        
        # Task 3: Create usage documentation
        tasks.append(self._create_task(
            title=f"Create usage documentation for {target}",
            description=f"Document how to use {target}",
            task_type=TaskType.DOCUMENTATION,
            priority=Priority.MEDIUM,
            estimated_effort=15,
            dependencies=[tasks[1].id],
            validation_criteria=[
                "Usage examples provided",
                "Common scenarios covered",
                "Troubleshooting guide included"
            ]
        ))
        
        return tasks
    
    def _generate_dependency_tasks(self, dependency: str, user_request: str,
                                  context: Optional[ContextAnalysisResult],
                                  static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for dependency management"""
        tasks = []
        
        # Task 1: Analyze dependency impact
        tasks.append(self._create_task(
            title=f"Analyze impact of {dependency} dependency change",
            description=f"Assess the impact of updating/adding {dependency}",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.HIGH,
            estimated_effort=15,
            validation_criteria=[
                "Compatibility checked",
                "Breaking changes identified",
                "Impact assessment done"
            ]
        ))
        
        # Task 2: Update dependency
        tasks.append(self._create_task(
            title=f"Update {dependency} dependency",
            description=f"Update or add the {dependency} dependency",
            task_type=TaskType.DEPENDENCY_MANAGEMENT,
            priority=Priority.MEDIUM,
            estimated_effort=10,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "Dependency updated",
                "Configuration updated",
                "No conflicts detected"
            ]
        ))
        
        # Task 3: Test compatibility
        tasks.append(self._create_task(
            title=f"Test {dependency} compatibility",
            description="Ensure the dependency change doesn't break existing functionality",
            task_type=TaskType.TESTING,
            priority=Priority.HIGH,
            estimated_effort=20,
            dependencies=[tasks[1].id],
            validation_criteria=[
                "All tests pass",
                "No breaking changes",
                "Performance maintained"
            ]
        ))
        
        return tasks
    
    def _generate_architecture_tasks(self, target: str, user_request: str,
                                    context: Optional[ContextAnalysisResult],
                                    static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for architecture changes"""
        tasks = []
        
        # Task 1: Analyze current architecture
        tasks.append(self._create_task(
            title=f"Analyze current architecture for {target}",
            description=f"Understand the current architecture and plan changes for {target}",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.HIGH,
            estimated_effort=25,
            validation_criteria=[
                "Current architecture mapped",
                "Change requirements understood",
                "Migration plan created"
            ]
        ))
        
        # Task 2: Design new architecture
        tasks.append(self._create_task(
            title=f"Design new architecture for {target}",
            description=f"Design the new architecture structure for {target}",
            task_type=TaskType.ARCHITECTURE_CHANGE,
            priority=Priority.HIGH,
            estimated_effort=30,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "New architecture designed",
                "Migration strategy defined",
                "Risk mitigation planned"
            ]
        ))
        
        # Task 3: Implement architecture changes
        tasks.append(self._create_task(
            title=f"Implement architecture changes for {target}",
            description="Execute the planned architecture changes",
            task_type=TaskType.ARCHITECTURE_CHANGE,
            priority=Priority.HIGH,
            estimated_effort=60,
            dependencies=[tasks[1].id],
            validation_criteria=[
                "Architecture changes implemented",
                "Code migrated successfully",
                "Functionality preserved"
            ]
        ))
        
        # Task 4: Validate architecture changes
        tasks.append(self._create_task(
            title=f"Validate architecture changes for {target}",
            description="Ensure architecture changes work correctly",
            task_type=TaskType.TESTING,
            priority=Priority.CRITICAL,
            estimated_effort=30,
            dependencies=[tasks[2].id],
            validation_criteria=[
                "All tests pass",
                "Performance requirements met",
                "No regressions introduced"
            ]
        ))
        
        return tasks
    
    def _generate_general_tasks(self, user_request: str,
                               context: Optional[ContextAnalysisResult],
                               static_analysis: Optional[Dict[str, AnalysisResult]]) -> List[Task]:
        """Generate tasks for general requests"""
        tasks = []
        
        # Task 1: Analyze request
        tasks.append(self._create_task(
            title="Analyze user request",
            description=f"Understand and analyze the request: {user_request}",
            task_type=TaskType.CODE_ANALYSIS,
            priority=Priority.MEDIUM,
            estimated_effort=10,
            validation_criteria=[
                "Request understood",
                "Scope defined",
                "Approach planned"
            ]
        ))
        
        # Task 2: Execute request
        tasks.append(self._create_task(
            title="Execute user request",
            description=f"Execute the requested action: {user_request}",
            task_type=TaskType.FILE_MODIFICATION,
            priority=Priority.MEDIUM,
            estimated_effort=20,
            dependencies=[tasks[0].id],
            validation_criteria=[
                "Request completed",
                "Quality maintained",
                "No side effects"
            ]
        ))
        
        return tasks
    
    def _create_task(self, title: str, description: str, task_type: TaskType,
                    priority: Priority, estimated_effort: int,
                    dependencies: List[str] = None, file_targets: List[str] = None,
                    validation_criteria: List[str] = None,
                    metadata: Dict[str, Any] = None) -> Task:
        """Create a new task with generated ID"""
        self.task_counter += 1
        task_id = f"task_{self.task_counter}"
        
        return Task(
            id=task_id,
            title=title,
            description=description,
            task_type=task_type,
            priority=priority,
            status=TaskStatus.PENDING,
            dependencies=dependencies or [],
            estimated_effort=estimated_effort,
            file_targets=file_targets or [],
            validation_criteria=validation_criteria or [],
            metadata=metadata or {},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    def _generate_plan_title(self, request_type: str, target_entity: str) -> str:
        """Generate a descriptive title for the execution plan"""
        title_templates = {
            'add_feature': f"Implement {target_entity} Feature",
            'fix_bug': f"Fix {target_entity} Bug",
            'refactor': f"Refactor {target_entity}",
            'add_tests': f"Add Tests for {target_entity}",
            'add_documentation': f"Document {target_entity}",
            'update_dependencies': f"Update {target_entity} Dependencies",
            'architecture_change': f"Restructure {target_entity}",
            'general': f"Execute Request: {target_entity}"
        }
        
        return title_templates.get(request_type, f"Execute: {target_entity}")
    
    def update_task_status(self, plan_id: str, task_id: str, status: TaskStatus) -> bool:
        """Update the status of a specific task"""
        if plan_id not in self.plans:
            return False
        
        plan = self.plans[plan_id]
        for task in plan.tasks:
            if task.id == task_id:
                task.status = status
                task.updated_at = datetime.now()
                plan.updated_at = datetime.now()
                return True
        
        return False
    
    def get_next_tasks(self, plan_id: str) -> List[Task]:
        """Get the next tasks that can be executed (dependencies met)"""
        if plan_id not in self.plans:
            return []
        
        plan = self.plans[plan_id]
        next_tasks = []
        
        # Get completed task IDs
        completed_task_ids = {task.id for task in plan.tasks if task.status == TaskStatus.COMPLETED}
        
        for task in plan.tasks:
            if task.status == TaskStatus.PENDING:
                # Check if all dependencies are completed
                if all(dep_id in completed_task_ids for dep_id in task.dependencies):
                    next_tasks.append(task)
        
        # Sort by priority
        next_tasks.sort(key=lambda t: t.priority.value, reverse=True)
        return next_tasks
    
    def get_plan_progress(self, plan_id: str) -> Dict[str, Any]:
        """Get progress information for a plan"""
        if plan_id not in self.plans:
            return {}
        
        plan = self.plans[plan_id]
        total_tasks = len(plan.tasks)
        completed_tasks = len([t for t in plan.tasks if t.status == TaskStatus.COMPLETED])
        in_progress_tasks = len([t for t in plan.tasks if t.status == TaskStatus.IN_PROGRESS])
        failed_tasks = len([t for t in plan.tasks if t.status == TaskStatus.FAILED])
        
        return {
            'plan_id': plan_id,
            'title': plan.title,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'in_progress_tasks': in_progress_tasks,
            'failed_tasks': failed_tasks,
            'progress_percentage': (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
            'estimated_time_remaining': sum(
                t.estimated_effort for t in plan.tasks 
                if t.status in [TaskStatus.PENDING, TaskStatus.IN_PROGRESS]
            )
        }