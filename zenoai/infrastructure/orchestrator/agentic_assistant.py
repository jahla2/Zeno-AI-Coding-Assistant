"""
Agentic Coding Assistant - Main orchestrator implementing the complete workflow
"""

import asyncio
from typing import Dict, List, Optional, Any, Callable
from pathlib import Path
from datetime import datetime

# File System Components
from ..filesystem.file_discovery import FileDiscovery
from ..filesystem.file_reader import FileReader
from ..filesystem.file_writer import FileWriter
from ..filesystem.code_editor import CodeEditor

# Analysis Components
from ..analysis.static_analyzer import StaticAnalyzer, AnalysisResult
from ..analysis.context_analyzer import ContextAnalyzer, ContextAnalysisResult

# Planning Components
from ..planning.task_planner import TaskPlanner, ExecutionPlan, Task, TaskStatus
from ..planning.execution_engine import ExecutionEngine, ExecutionContext, TaskResult

# Communication Components
from ..communication.status_reporter import StatusReporter, StatusLevel
from ..communication.change_reporter import ChangeReporter, ChangeReport

# Decision Components
from ..decision.decision_engine import DecisionEngine, DecisionContext, DecisionType, ConfidenceLevel


class AgenticCodingAssistant:
    """
    Main orchestrator that coordinates all components to provide intelligent coding assistance
    following the complete agentic workflow described in the specification.
    """
    
    def __init__(self, project_path: str, config: Optional[Dict[str, Any]] = None):
        self.project_path = Path(project_path)
        self.config = config or {}
        
        # Initialize core components
        self._init_filesystem_components()
        self._init_analysis_components()
        self._init_planning_components()
        self._init_communication_components()
        self._init_decision_components()
        
        # State management
        self.current_session_id: Optional[str] = None
        self.active_plan: Optional[ExecutionPlan] = None
        self.project_analysis: Optional[Dict[str, AnalysisResult]] = None
        self.context_analysis: Optional[ContextAnalysisResult] = None
        
        # Event callbacks
        self.status_callbacks: List[Callable] = []
        
    def _init_filesystem_components(self):
        """Initialize file system interface components"""
        self.file_discovery = FileDiscovery(str(self.project_path))
        self.file_reader = FileReader()
        self.file_writer = FileWriter(backup_dir=str(self.project_path / ".zeno_backups"))
        self.code_editor = CodeEditor(backup_dir=str(self.project_path / ".zeno_backups"))
    
    def _init_analysis_components(self):
        """Initialize code analysis pipeline components"""
        self.static_analyzer = StaticAnalyzer()
        self.context_analyzer = ContextAnalyzer()
    
    def _init_planning_components(self):
        """Initialize task planning and execution components"""
        self.task_planner = TaskPlanner()
        self.execution_engine = ExecutionEngine(str(self.project_path))
    
    def _init_communication_components(self):
        """Initialize communication protocol components"""
        self.status_reporter = StatusReporter()
        self.change_reporter = ChangeReporter(str(self.project_path))
        
        # Subscribe to status updates
        self.status_reporter.subscribe(self._handle_status_update)
    
    def _init_decision_components(self):
        """Initialize intelligent decision making components"""
        self.decision_engine = DecisionEngine()
    
    def _handle_status_update(self, status_update):
        """Handle status updates from the system"""
        # Forward to registered callbacks
        for callback in self.status_callbacks:
            try:
                callback(status_update)
            except Exception:
                pass  # Don't let callback errors break the system
    
    def subscribe_to_status(self, callback: Callable):
        """Subscribe to status updates"""
        self.status_callbacks.append(callback)
    
    async def process_request(self, user_request: str, 
                            options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Main entry point - processes a user request through the complete agentic workflow.
        
        Implements the workflow described in the specification:
        1. File System Interface & Analysis
        2. Task Planning & Decomposition  
        3. Intelligent Decision Making
        4. Code Modification & Execution
        5. Validation & Reporting
        """
        
        options = options or {}
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.current_session_id = session_id
        
        try:
            # Phase 1: Project Discovery and Analysis
            self.status_reporter.report_analysis_phase(
                "Project Discovery", 
                "Scanning project structure and analyzing codebase"
            )
            
            await self._phase_1_discovery_and_analysis()
            
            # Phase 2: Contextual Understanding
            self.status_reporter.report_analysis_phase(
                "Contextual Analysis",
                "Understanding code intent, architecture patterns, and frameworks"
            )
            
            await self._phase_2_contextual_understanding()
            
            # Phase 3: Task Planning and Decomposition
            self.status_reporter.report_planning_phase(
                "Task Decomposition",
                f"Breaking down request: {user_request}"
            )
            
            execution_plan = await self._phase_3_task_planning(user_request)
            
            # Phase 4: Intelligent Decision Making
            self.status_reporter.report_planning_phase(
                "Decision Making",
                "Applying intelligent decision making and best practices"
            )
            
            await self._phase_4_intelligent_decision_making(execution_plan)
            
            # Phase 5: Execution with Monitoring
            self.status_reporter.start_plan_execution(execution_plan)
            
            change_tracking_id = self.change_reporter.start_change_tracking(
                f"Request: {user_request}"
            )
            
            execution_results = await self._phase_5_execution_with_monitoring(
                execution_plan, options
            )
            
            # Phase 6: Validation and Reporting
            await self._phase_6_validation_and_reporting(
                execution_plan, execution_results, change_tracking_id, user_request
            )
            
            return {
                'session_id': session_id,
                'success': True,
                'execution_plan': execution_plan.__dict__,
                'results': [r.__dict__ for r in execution_results],
                'message': 'Request completed successfully'
            }
            
        except Exception as e:
            self.status_reporter.report_error(f"Request processing failed: {str(e)}")
            return {
                'session_id': session_id,
                'success': False,
                'error': str(e),
                'message': 'Request processing failed'
            }
    
    async def _phase_1_discovery_and_analysis(self):
        """Phase 1: File System Interface - Discovery and Static Analysis"""
        
        # Discover project structure
        self.status_reporter.report_status(
            StatusLevel.INFO, 
            "→ Scanning project directory structure"
        )
        
        discovered_files = self.file_discovery.scan_project()
        
        self.status_reporter.report_status(
            StatusLevel.INFO,
            f"→ Discovered {len(discovered_files)} files across project"
        )
        
        # Perform static analysis on key files
        important_files = self.file_discovery.get_important_files()
        analysis_targets = []
        
        # Add important files
        for category, files in important_files.items():
            analysis_targets.extend(files[:5])  # Limit to avoid overwhelming analysis
        
        # Add a sample of other files
        other_files = [f for f in discovered_files.keys() if f not in analysis_targets]
        analysis_targets.extend(other_files[:10])
        
        self.project_analysis = {}
        
        for file_path in analysis_targets:
            self.status_reporter.report_status(
                StatusLevel.DEBUG,
                f"→ Analyzing {file_path}"
            )
            
            analysis_result = self.static_analyzer.analyze_file(file_path)
            self.project_analysis[file_path] = analysis_result
        
        self.status_reporter.report_status(
            StatusLevel.SUCCESS,
            f"✓ Static analysis completed for {len(self.project_analysis)} files"
        )
    
    async def _phase_2_contextual_understanding(self):
        """Phase 2: Contextual Understanding - Intent, Architecture, Frameworks"""
        
        if not self.project_analysis:
            raise Exception("Static analysis must be completed before contextual analysis")
        
        self.status_reporter.report_status(
            StatusLevel.INFO,
            "→ Analyzing code intent and architecture patterns"
        )
        
        self.context_analysis = self.context_analyzer.analyze_project(
            str(self.project_path), 
            self.project_analysis
        )
        
        # Report findings
        intent = self.context_analysis.intent
        architecture = self.context_analysis.architecture
        frameworks = self.context_analysis.frameworks
        
        self.status_reporter.report_status(
            StatusLevel.INFO,
            f"→ Identified primary purpose: {intent.primary_purpose}"
        )
        
        self.status_reporter.report_status(
            StatusLevel.INFO,
            f"→ Detected architecture pattern: {architecture.primary_pattern.value}"
        )
        
        if frameworks.frameworks:
            framework_names = [f.value for f in frameworks.frameworks]
            self.status_reporter.report_status(
                StatusLevel.INFO,
                f"→ Found frameworks: {', '.join(framework_names)}"
            )
        
        test_coverage = self.context_analysis.test_coverage
        self.status_reporter.report_status(
            StatusLevel.INFO,
            f"→ Test coverage estimate: {test_coverage.coverage_estimate:.1%}"
        )
    
    async def _phase_3_task_planning(self, user_request: str) -> ExecutionPlan:
        """Phase 3: Task Planning and Decomposition"""
        
        self.status_reporter.report_status(
            StatusLevel.INFO,
            "→ Decomposing request into actionable tasks"
        )
        
        execution_plan = self.task_planner.create_plan(
            user_request, 
            self.context_analysis, 
            self.project_analysis
        )
        
        self.active_plan = execution_plan
        
        self.status_reporter.report_status(
            StatusLevel.SUCCESS,
            f"✓ Created execution plan with {len(execution_plan.tasks)} tasks"
        )
        
        # Report task breakdown
        for i, task in enumerate(execution_plan.tasks, 1):
            self.status_reporter.report_status(
                StatusLevel.DEBUG,
                f"  {i}. {task.title} ({task.task_type.value}, {task.estimated_effort}min)"
            )
        
        return execution_plan
    
    async def _phase_4_intelligent_decision_making(self, execution_plan: ExecutionPlan):
        """Phase 4: Intelligent Decision Making and Best Practices"""
        
        if not self.context_analysis:
            return
        
        # Create decision context
        decision_context = self._create_decision_context()
        
        # Make decisions for complex tasks
        for task in execution_plan.tasks:
            if task.estimated_effort > 20:  # For complex tasks
                self.status_reporter.report_status(
                    StatusLevel.INFO,
                    f"→ Analyzing best approach for: {task.title}"
                )
                
                # Get implementation suggestion
                decision = self.decision_engine.suggest_implementation_approach(
                    task.description, decision_context
                )
                
                # Update task with decision insights
                task.metadata['decision'] = decision.__dict__
                task.metadata['recommended_approach'] = decision.title
                task.implementation_steps = decision.implementation_steps
                
                if decision.confidence.value >= 3:  # High confidence
                    self.status_reporter.report_status(
                        StatusLevel.SUCCESS,
                        f"✓ Recommended approach: {decision.title}"
                    )
                else:
                    self.status_reporter.report_status(
                        StatusLevel.WARNING,
                        f"⚠ Tentative approach: {decision.title} (low confidence)"
                    )
    
    async def _phase_5_execution_with_monitoring(self, execution_plan: ExecutionPlan,
                                               options: Dict[str, Any]) -> List[TaskResult]:
        """Phase 5: Code Modification and Execution with Real-time Monitoring"""
        
        # Create execution context
        execution_context = ExecutionContext(
            project_path=str(self.project_path),
            backup_enabled=options.get('backup_enabled', True),
            dry_run=options.get('dry_run', False),
            validation_enabled=options.get('validation_enabled', True),
            rollback_on_failure=options.get('rollback_on_failure', True),
            metadata={'session_id': self.current_session_id}
        )
        
        # Execute plan with monitoring
        execution_results = await self.execution_engine.execute_plan(
            execution_plan, execution_context
        )
        
        return execution_results
    
    async def _phase_6_validation_and_reporting(self, execution_plan: ExecutionPlan,
                                              execution_results: List[TaskResult],
                                              change_tracking_id: str,
                                              user_request: str):
        """Phase 6: Validation and Comprehensive Reporting"""
        
        # Generate change report
        modified_files = []
        for result in execution_results:
            modified_files.extend(result.files_modified)
        
        change_report = self.change_reporter.generate_change_report(
            change_tracking_id,
            f"Request: {user_request}",
            modified_files,
            execution_results
        )
        
        # Validate results
        self._validate_execution_results(execution_results, change_report)
        
        # Complete plan execution reporting
        self.status_reporter.complete_plan_execution(execution_plan, execution_results)
        
        # Generate and display change summary
        change_summary = self.change_reporter.format_change_report(
            change_report, format_type="summary"
        )
        
        self.status_reporter.report_status(
            StatusLevel.INFO,
            f"Changes Summary:\n{change_summary}"
        )
    
    def _validate_execution_results(self, execution_results: List[TaskResult],
                                  change_report: ChangeReport):
        """Validate execution results"""
        
        successful_tasks = len([r for r in execution_results if r.result.value == "success"])
        total_tasks = len(execution_results)
        
        self.status_reporter.report_validation_phase(
            f"Task Completion ({successful_tasks}/{total_tasks})",
            successful_tasks == total_tasks,
            f"Success rate: {successful_tasks/total_tasks:.1%}"
        )
        
        # Validate file changes
        if change_report.files_modified > 0:
            self.status_reporter.report_validation_phase(
                "File Modifications",
                True,
                f"{change_report.files_modified} files modified successfully"
            )
        
        # Validate no syntax errors (simplified check)
        syntax_errors = 0
        for result in execution_results:
            if result.error_details and 'syntax' in result.error_details.lower():
                syntax_errors += 1
        
        self.status_reporter.report_validation_phase(
            "Syntax Validation",
            syntax_errors == 0,
            f"{syntax_errors} syntax errors detected" if syntax_errors > 0 else "No syntax errors"
        )
    
    def _create_decision_context(self) -> DecisionContext:
        """Create decision context from current analysis"""
        if not self.context_analysis:
            # Create minimal context
            return DecisionContext(
                language=LanguageType.UNKNOWN,
                frameworks=[],
                architecture=ArchitecturePattern.UNKNOWN,
                project_size='medium',
                team_size='solo',
                performance_requirements='medium',
                maintainability_requirements='medium',
                existing_patterns=[],
                constraints=[],
                preferences={}
            )
        
        # Determine project size based on analysis
        total_files = len(self.project_analysis) if self.project_analysis else 0
        if total_files < 10:
            project_size = 'small'
        elif total_files < 50:
            project_size = 'medium'
        else:
            project_size = 'large'
        
        # Get primary language
        languages = set()
        if self.project_analysis:
            for analysis in self.project_analysis.values():
                if analysis.language != LanguageType.UNKNOWN:
                    languages.add(analysis.language)
        
        primary_language = next(iter(languages)) if languages else LanguageType.UNKNOWN
        
        return DecisionContext(
            language=primary_language,
            frameworks=self.context_analysis.frameworks.frameworks,
            architecture=self.context_analysis.architecture.primary_pattern,
            project_size=project_size,
            team_size='solo',  # Could be configurable
            performance_requirements='medium',  # Could be derived from analysis
            maintainability_requirements='high',  # Default to high for code quality
            existing_patterns=self.context_analysis.frameworks.patterns,
            constraints=[],
            preferences=self.config.get('preferences', {})
        )
    
    # Public API methods for specific operations
    
    async def analyze_codebase(self) -> Dict[str, Any]:
        """Analyze the entire codebase and return comprehensive insights"""
        await self._phase_1_discovery_and_analysis()
        await self._phase_2_contextual_understanding()
        
        return {
            'project_analysis': {path: result.__dict__ for path, result in self.project_analysis.items()},
            'context_analysis': self.context_analysis.__dict__ if self.context_analysis else None,
            'insights': self._generate_codebase_insights()
        }
    
    async def suggest_improvements(self) -> List[Dict[str, Any]]:
        """Suggest improvements for the codebase"""
        if not self.context_analysis:
            await self.analyze_codebase()
        
        suggestions = []
        
        # Test coverage improvements
        test_coverage = self.context_analysis.test_coverage
        if test_coverage.coverage_estimate < 0.7:
            suggestions.append({
                'type': 'testing',
                'priority': 'high',
                'title': 'Improve Test Coverage',
                'description': f"Current coverage is {test_coverage.coverage_estimate:.1%}. Add tests for {len(test_coverage.untested_functions)} untested functions.",
                'estimated_effort': len(test_coverage.untested_functions) * 5
            })
        
        # Code quality improvements
        for smell in self.context_analysis.code_smell_patterns:
            suggestions.append({
                'type': 'refactoring',
                'priority': smell.get('severity', 'medium'),
                'title': f"Fix {smell['type'].replace('_', ' ').title()}",
                'description': smell['message'],
                'file': smell['file'],
                'line': smell['line']
            })
        
        return suggestions
    
    def _generate_codebase_insights(self) -> List[str]:
        """Generate high-level insights about the codebase"""
        insights = []
        
        if self.context_analysis:
            intent = self.context_analysis.intent
            insights.append(f"This appears to be a {intent.primary_purpose} with {intent.complexity_level} complexity")
            
            architecture = self.context_analysis.architecture
            insights.append(f"Uses {architecture.primary_pattern.value} architecture pattern")
            
            if self.context_analysis.frameworks.frameworks:
                framework_names = [f.value for f in self.context_analysis.frameworks.frameworks]
                insights.append(f"Built with: {', '.join(framework_names)}")
            
            test_coverage = self.context_analysis.test_coverage
            if test_coverage.coverage_estimate < 0.5:
                insights.append("⚠ Low test coverage - consider adding more tests")
            elif test_coverage.coverage_estimate > 0.8:
                insights.append("✓ Good test coverage")
            
            if len(self.context_analysis.code_smell_patterns) > 5:
                insights.append("⚠ Multiple code quality issues detected")
            elif len(self.context_analysis.code_smell_patterns) == 0:
                insights.append("✓ No obvious code quality issues found")
        
        return insights
    
    def get_session_status(self) -> Dict[str, Any]:
        """Get current session status"""
        return {
            'session_id': self.current_session_id,
            'active_plan': self.active_plan.__dict__ if self.active_plan else None,
            'analysis_completed': self.project_analysis is not None,
            'context_analyzed': self.context_analysis is not None,
            'execution_active': self.status_reporter.is_execution_active()
        }