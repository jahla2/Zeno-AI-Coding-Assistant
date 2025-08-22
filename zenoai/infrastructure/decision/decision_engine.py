"""
Decision Engine Module - Intelligent decision making with context switching and best practices
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import re
from ..analysis.static_analyzer import AnalysisResult, LanguageType
from ..analysis.context_analyzer import ContextAnalysisResult, FrameworkType, ArchitecturePattern


class DecisionType(Enum):
    ARCHITECTURE_CHOICE = "architecture_choice"
    FRAMEWORK_SELECTION = "framework_selection"
    PATTERN_APPLICATION = "pattern_application"
    REFACTORING_STRATEGY = "refactoring_strategy"
    TESTING_APPROACH = "testing_approach"
    IMPLEMENTATION_METHOD = "implementation_method"
    OPTIMIZATION_STRATEGY = "optimization_strategy"


class ConfidenceLevel(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    VERY_HIGH = 4


@dataclass
class Decision:
    """Represents an intelligent decision made by the system"""
    id: str
    decision_type: DecisionType
    title: str
    description: str
    rationale: str
    confidence: ConfidenceLevel
    alternatives: List[str]
    context_factors: List[str]
    implementation_steps: List[str]
    validation_criteria: List[str]
    metadata: Dict[str, Any]


@dataclass
class DecisionContext:
    """Context information for decision making"""
    language: LanguageType
    frameworks: List[FrameworkType]
    architecture: ArchitecturePattern
    project_size: str  # 'small', 'medium', 'large'
    team_size: str     # 'solo', 'small', 'large'
    performance_requirements: str  # 'low', 'medium', 'high'
    maintainability_requirements: str  # 'low', 'medium', 'high'
    existing_patterns: List[str]
    constraints: List[str]
    preferences: Dict[str, Any]


class DecisionEngine:
    """Makes intelligent decisions based on context, best practices, and patterns"""
    
    def __init__(self):
        self.decision_rules = self._load_decision_rules()
        self.pattern_library = self._load_pattern_library()
        self.best_practices = self._load_best_practices()
        self.decision_history: List[Decision] = []
        self.decision_counter = 0
    
    def make_decision(self, decision_type: DecisionType, context: DecisionContext,
                     specific_requirements: Optional[Dict[str, Any]] = None) -> Decision:
        """Make an intelligent decision based on context and requirements"""
        
        self.decision_counter += 1
        decision_id = f"decision_{self.decision_counter}"
        
        # Get decision rules for this type
        rules = self.decision_rules.get(decision_type, [])
        
        # Evaluate each rule against context
        rule_scores = []
        for rule in rules:
            score = self._evaluate_rule(rule, context, specific_requirements or {})
            rule_scores.append((rule, score))
        
        # Sort by score and select best option
        rule_scores.sort(key=lambda x: x[1], reverse=True)
        best_rule, best_score = rule_scores[0] if rule_scores else (None, 0)
        
        if best_rule is None:
            return self._create_default_decision(decision_id, decision_type, context)
        
        # Create decision based on best rule
        decision = self._create_decision_from_rule(
            decision_id, decision_type, best_rule, best_score, context, specific_requirements
        )
        
        # Add alternatives from other high-scoring rules
        alternatives = []
        for rule, score in rule_scores[1:4]:  # Top 3 alternatives
            if score > 0.5 * best_score:  # Only include good alternatives
                alternatives.append(rule.get('title', 'Alternative approach'))
        decision.alternatives = alternatives
        
        self.decision_history.append(decision)
        return decision
    
    def suggest_implementation_approach(self, task_description: str, 
                                      context: DecisionContext) -> Decision:
        """Suggest the best implementation approach for a task"""
        
        # Analyze task description for keywords and patterns
        task_keywords = self._extract_task_keywords(task_description)
        task_complexity = self._assess_task_complexity(task_description, context)
        
        requirements = {
            'task_keywords': task_keywords,
            'complexity': task_complexity,
            'description': task_description
        }
        
        return self.make_decision(DecisionType.IMPLEMENTATION_METHOD, context, requirements)
    
    def suggest_refactoring_strategy(self, analysis_result: AnalysisResult,
                                   context: DecisionContext) -> Decision:
        """Suggest refactoring strategy based on code analysis"""
        
        # Analyze code quality issues
        quality_issues = analysis_result.quality_issues
        complexity_metrics = analysis_result.complexity_metrics
        
        requirements = {
            'quality_issues': quality_issues,
            'complexity_metrics': complexity_metrics,
            'function_count': len(analysis_result.functions),
            'class_count': len(analysis_result.classes)
        }
        
        return self.make_decision(DecisionType.REFACTORING_STRATEGY, context, requirements)
    
    def suggest_testing_approach(self, context: DecisionContext,
                               test_coverage_info: Optional[Dict[str, Any]] = None) -> Decision:
        """Suggest testing approach based on project context"""
        
        requirements = {
            'current_coverage': test_coverage_info.get('coverage_estimate', 0) if test_coverage_info else 0,
            'untested_functions': len(test_coverage_info.get('untested_functions', [])) if test_coverage_info else 0,
            'existing_test_files': len(test_coverage_info.get('test_files', [])) if test_coverage_info else 0
        }
        
        return self.make_decision(DecisionType.TESTING_APPROACH, context, requirements)
    
    def suggest_architecture_pattern(self, context: DecisionContext,
                                   project_requirements: Dict[str, Any]) -> Decision:
        """Suggest architecture pattern for a project"""
        
        requirements = {
            'scalability_needs': project_requirements.get('scalability', 'medium'),
            'complexity': project_requirements.get('complexity', 'medium'),
            'team_experience': project_requirements.get('team_experience', 'medium'),
            'maintenance_priority': project_requirements.get('maintenance_priority', 'medium')
        }
        
        return self.make_decision(DecisionType.ARCHITECTURE_CHOICE, context, requirements)
    
    def suggest_optimization_strategy(self, performance_data: Dict[str, Any],
                                    context: DecisionContext) -> Decision:
        """Suggest optimization strategy based on performance data"""
        
        requirements = {
            'bottlenecks': performance_data.get('bottlenecks', []),
            'memory_usage': performance_data.get('memory_usage', 'unknown'),
            'cpu_usage': performance_data.get('cpu_usage', 'unknown'),
            'response_time': performance_data.get('response_time', 'unknown')
        }
        
        return self.make_decision(DecisionType.OPTIMIZATION_STRATEGY, context, requirements)
    
    def _load_decision_rules(self) -> Dict[DecisionType, List[Dict[str, Any]]]:
        """Load decision rules for different decision types"""
        return {
            DecisionType.IMPLEMENTATION_METHOD: [
                {
                    'title': 'Test-Driven Development (TDD)',
                    'conditions': {
                        'complexity': ['medium', 'high'],
                        'maintainability_requirements': ['high'],
                        'task_keywords': ['function', 'class', 'algorithm']
                    },
                    'score_weight': 0.9,
                    'description': 'Implement using Test-Driven Development approach',
                    'rationale': 'TDD ensures high code quality and maintainability for complex functionality',
                    'steps': [
                        'Write failing tests first',
                        'Implement minimal code to pass tests',
                        'Refactor while keeping tests green',
                        'Add comprehensive test coverage'
                    ]
                },
                {
                    'title': 'Incremental Implementation',
                    'conditions': {
                        'complexity': ['high'],
                        'project_size': ['medium', 'large']
                    },
                    'score_weight': 0.8,
                    'description': 'Break down into smaller, manageable increments',
                    'rationale': 'Reduces risk and allows for early feedback on complex features',
                    'steps': [
                        'Break feature into smaller components',
                        'Implement core functionality first',
                        'Add features incrementally',
                        'Test each increment thoroughly'
                    ]
                },
                {
                    'title': 'Prototype-First Approach',
                    'conditions': {
                        'task_keywords': ['new', 'experimental', 'research'],
                        'complexity': ['high']
                    },
                    'score_weight': 0.7,
                    'description': 'Create prototype to explore solutions',
                    'rationale': 'Reduces uncertainty for experimental or research-heavy tasks',
                    'steps': [
                        'Create quick prototype',
                        'Validate approach with stakeholders',
                        'Refine based on feedback',
                        'Implement production version'
                    ]
                }
            ],
            
            DecisionType.REFACTORING_STRATEGY: [
                {
                    'title': 'Extract Method Refactoring',
                    'conditions': {
                        'quality_issues': ['high_complexity', 'long_function'],
                        'function_count': lambda x: x > 10
                    },
                    'score_weight': 0.9,
                    'description': 'Extract complex code into smaller methods',
                    'rationale': 'Improves readability and reduces complexity',
                    'steps': [
                        'Identify complex code blocks',
                        'Extract into well-named methods',
                        'Ensure single responsibility',
                        'Update tests accordingly'
                    ]
                },
                {
                    'title': 'Class Decomposition',
                    'conditions': {
                        'quality_issues': ['god_class'],
                        'class_count': lambda x: x > 0
                    },
                    'score_weight': 0.85,
                    'description': 'Break down large classes into smaller ones',
                    'rationale': 'Improves maintainability and follows single responsibility principle',
                    'steps': [
                        'Identify class responsibilities',
                        'Extract related methods into new classes',
                        'Establish clear interfaces',
                        'Update dependencies'
                    ]
                },
                {
                    'title': 'Code Organization',
                    'conditions': {
                        'quality_issues': ['duplicate_code'],
                        'complexity_metrics': lambda x: x.get('lines_of_code', 0) > 1000
                    },
                    'score_weight': 0.7,
                    'description': 'Reorganize code structure and eliminate duplication',
                    'rationale': 'Reduces maintenance burden and improves code reuse',
                    'steps': [
                        'Identify duplicate code patterns',
                        'Extract common functionality',
                        'Organize into logical modules',
                        'Update import statements'
                    ]
                }
            ],
            
            DecisionType.TESTING_APPROACH: [
                {
                    'title': 'Comprehensive Unit Testing',
                    'conditions': {
                        'current_coverage': lambda x: x < 0.8,
                        'language': [LanguageType.PYTHON, LanguageType.JAVASCRIPT, LanguageType.TYPESCRIPT]
                    },
                    'score_weight': 0.9,
                    'description': 'Implement comprehensive unit test suite',
                    'rationale': 'Low coverage indicates need for thorough unit testing',
                    'steps': [
                        'Identify untested functions and classes',
                        'Write unit tests for core functionality',
                        'Add edge case testing',
                        'Achieve 80%+ code coverage'
                    ]
                },
                {
                    'title': 'Integration Testing Focus',
                    'conditions': {
                        'frameworks': [FrameworkType.DJANGO, FrameworkType.FLASK, FrameworkType.EXPRESS],
                        'architecture': [ArchitecturePattern.MICROSERVICES, ArchitecturePattern.LAYERED]
                    },
                    'score_weight': 0.8,
                    'description': 'Focus on integration and API testing',
                    'rationale': 'Web applications and distributed systems need integration testing',
                    'steps': [
                        'Test API endpoints',
                        'Test database interactions',
                        'Test service integrations',
                        'Add end-to-end test scenarios'
                    ]
                }
            ],
            
            DecisionType.ARCHITECTURE_CHOICE: [
                {
                    'title': 'Clean Architecture',
                    'conditions': {
                        'complexity': ['high'],
                        'maintainability_requirements': ['high'],
                        'team_size': ['small', 'large']
                    },
                    'score_weight': 0.9,
                    'description': 'Implement Clean Architecture pattern',
                    'rationale': 'Best for complex, long-term projects requiring high maintainability',
                    'steps': [
                        'Define domain entities',
                        'Create use case layer',
                        'Implement repository pattern',
                        'Separate infrastructure concerns'
                    ]
                },
                {
                    'title': 'MVC Pattern',
                    'conditions': {
                        'frameworks': [FrameworkType.DJANGO, FrameworkType.SPRING],
                        'complexity': ['medium'],
                        'team_experience': ['medium']
                    },
                    'score_weight': 0.8,
                    'description': 'Use Model-View-Controller pattern',
                    'rationale': 'Well-established pattern suitable for web applications',
                    'steps': [
                        'Define model layer',
                        'Create view components',
                        'Implement controller logic',
                        'Establish clear separation'
                    ]
                },
                {
                    'title': 'Microservices Architecture',
                    'conditions': {
                        'scalability_needs': ['high'],
                        'team_size': ['large'],
                        'project_size': ['large']
                    },
                    'score_weight': 0.85,
                    'description': 'Decompose into microservices',
                    'rationale': 'Best for large, scalable systems with multiple teams',
                    'steps': [
                        'Identify service boundaries',
                        'Design service APIs',
                        'Implement service discovery',
                        'Add monitoring and logging'
                    ]
                }
            ]
        }
    
    def _load_pattern_library(self) -> Dict[str, Dict[str, Any]]:
        """Load library of design patterns and their applications"""
        return {
            'singleton': {
                'description': 'Ensure a class has only one instance',
                'use_cases': ['configuration', 'logging', 'database_connection'],
                'languages': [LanguageType.PYTHON, LanguageType.JAVA, LanguageType.CSHARP]
            },
            'factory': {
                'description': 'Create objects without specifying exact classes',
                'use_cases': ['object_creation', 'plugin_system', 'configuration_based_creation'],
                'languages': [LanguageType.PYTHON, LanguageType.JAVA, LanguageType.CSHARP, LanguageType.JAVASCRIPT]
            },
            'observer': {
                'description': 'Define one-to-many dependency between objects',
                'use_cases': ['event_handling', 'model_view_updates', 'notification_system'],
                'languages': [LanguageType.PYTHON, LanguageType.JAVA, LanguageType.JAVASCRIPT, LanguageType.TYPESCRIPT]
            },
            'strategy': {
                'description': 'Define family of algorithms and make them interchangeable',
                'use_cases': ['algorithm_selection', 'payment_processing', 'sorting_strategies'],
                'languages': [LanguageType.PYTHON, LanguageType.JAVA, LanguageType.CSHARP]
            }
        }
    
    def _load_best_practices(self) -> Dict[LanguageType, Dict[str, List[str]]]:
        """Load best practices for different languages and contexts"""
        return {
            LanguageType.PYTHON: {
                'general': [
                    'Follow PEP 8 style guide',
                    'Use type hints for better code documentation',
                    'Write docstrings for functions and classes',
                    'Use list comprehensions appropriately',
                    'Handle exceptions explicitly'
                ],
                'testing': [
                    'Use pytest for testing',
                    'Follow AAA pattern (Arrange, Act, Assert)',
                    'Use fixtures for test setup',
                    'Mock external dependencies',
                    'Test edge cases and error conditions'
                ],
                'performance': [
                    'Use built-in functions when possible',
                    'Avoid premature optimization',
                    'Profile before optimizing',
                    'Use generators for large datasets',
                    'Consider caching for expensive operations'
                ]
            },
            LanguageType.JAVASCRIPT: {
                'general': [
                    'Use const and let instead of var',
                    'Prefer arrow functions for callbacks',
                    'Use async/await for promises',
                    'Implement proper error handling',
                    'Use strict mode'
                ],
                'testing': [
                    'Use Jest or Mocha for testing',
                    'Test both success and failure cases',
                    'Mock API calls and external dependencies',
                    'Use snapshot testing for UI components',
                    'Test asynchronous code properly'
                ]
            },
            LanguageType.TYPESCRIPT: {
                'general': [
                    'Define interfaces for object shapes',
                    'Use union types appropriately',
                    'Leverage generic types for reusability',
                    'Enable strict type checking',
                    'Use enums for constants'
                ],
                'testing': [
                    'Type your test functions',
                    'Use type assertions in tests',
                    'Test type safety as well as functionality',
                    'Mock with proper typing',
                    'Use test utilities for complex types'
                ]
            }
        }
    
    def _evaluate_rule(self, rule: Dict[str, Any], context: DecisionContext,
                      requirements: Dict[str, Any]) -> float:
        """Evaluate how well a rule matches the current context"""
        conditions = rule.get('conditions', {})
        base_score = rule.get('score_weight', 0.5)
        
        matching_conditions = 0
        total_conditions = len(conditions)
        
        if total_conditions == 0:
            return base_score
        
        for condition_key, condition_value in conditions.items():
            if self._evaluate_condition(condition_key, condition_value, context, requirements):
                matching_conditions += 1
        
        # Calculate match percentage and apply to base score
        match_percentage = matching_conditions / total_conditions
        return base_score * match_percentage
    
    def _evaluate_condition(self, condition_key: str, condition_value: Any,
                          context: DecisionContext, requirements: Dict[str, Any]) -> bool:
        """Evaluate a single condition against context"""
        
        # Get actual value from context or requirements
        actual_value = None
        
        if hasattr(context, condition_key):
            actual_value = getattr(context, condition_key)
        elif condition_key in requirements:
            actual_value = requirements[condition_key]
        
        if actual_value is None:
            return False
        
        # Evaluate condition based on type
        if callable(condition_value):
            return condition_value(actual_value)
        elif isinstance(condition_value, list):
            if isinstance(actual_value, list):
                return any(item in condition_value for item in actual_value)
            else:
                return actual_value in condition_value
        elif isinstance(condition_value, str):
            return str(actual_value).lower() == condition_value.lower()
        else:
            return actual_value == condition_value
    
    def _extract_task_keywords(self, task_description: str) -> List[str]:
        """Extract keywords from task description"""
        # Simple keyword extraction - could use more sophisticated NLP
        keywords = []
        
        keyword_patterns = {
            'function': r'\b(?:function|method|procedure)\b',
            'class': r'\b(?:class|object|entity)\b',
            'algorithm': r'\b(?:algorithm|sort|search|optimize)\b',
            'api': r'\b(?:api|endpoint|service|rest)\b',
            'database': r'\b(?:database|sql|query|table)\b',
            'test': r'\b(?:test|testing|unit|integration)\b',
            'refactor': r'\b(?:refactor|improve|optimize|clean)\b',
            'new': r'\b(?:new|create|add|implement)\b',
            'fix': r'\b(?:fix|bug|error|issue)\b',
            'performance': r'\b(?:performance|speed|optimization|bottleneck)\b'
        }
        
        description_lower = task_description.lower()
        
        for keyword, pattern in keyword_patterns.items():
            if re.search(pattern, description_lower):
                keywords.append(keyword)
        
        return keywords
    
    def _assess_task_complexity(self, task_description: str, context: DecisionContext) -> str:
        """Assess task complexity based on description and context"""
        complexity_indicators = {
            'high': [
                'architecture', 'refactor', 'migrate', 'integrate', 'optimize',
                'complex', 'algorithm', 'distributed', 'scalable'
            ],
            'medium': [
                'implement', 'create', 'add', 'modify', 'update', 'enhance',
                'feature', 'service', 'component'
            ],
            'low': [
                'fix', 'small', 'simple', 'quick', 'minor', 'tweak', 'adjust'
            ]
        }
        
        description_lower = task_description.lower()
        
        for complexity, indicators in complexity_indicators.items():
            if any(indicator in description_lower for indicator in indicators):
                return complexity
        
        # Default to medium if no clear indicators
        return 'medium'
    
    def _create_decision_from_rule(self, decision_id: str, decision_type: DecisionType,
                                 rule: Dict[str, Any], score: float, context: DecisionContext,
                                 requirements: Optional[Dict[str, Any]]) -> Decision:
        """Create a decision object from a matching rule"""
        
        confidence = self._calculate_confidence(score)
        
        return Decision(
            id=decision_id,
            decision_type=decision_type,
            title=rule.get('title', 'Recommended Approach'),
            description=rule.get('description', ''),
            rationale=rule.get('rationale', 'Based on context analysis and best practices'),
            confidence=confidence,
            alternatives=[],  # Will be filled by caller
            context_factors=self._extract_context_factors(context, requirements),
            implementation_steps=rule.get('steps', []),
            validation_criteria=rule.get('validation', []),
            metadata={
                'rule_score': score,
                'rule_name': rule.get('title'),
                'context': context.__dict__,
                'requirements': requirements
            }
        )
    
    def _create_default_decision(self, decision_id: str, decision_type: DecisionType,
                               context: DecisionContext) -> Decision:
        """Create a default decision when no rules match"""
        
        return Decision(
            id=decision_id,
            decision_type=decision_type,
            title="Standard Approach",
            description="Apply standard practices for this type of task",
            rationale="No specific patterns matched, using general best practices",
            confidence=ConfidenceLevel.MEDIUM,
            alternatives=[],
            context_factors=self._extract_context_factors(context, {}),
            implementation_steps=[
                "Analyze requirements thoroughly",
                "Follow language best practices",
                "Implement incrementally",
                "Test thoroughly",
                "Document changes"
            ],
            validation_criteria=[
                "Code compiles without errors",
                "Tests pass",
                "Follows coding standards",
                "Documentation is updated"
            ],
            metadata={'default_decision': True}
        )
    
    def _calculate_confidence(self, score: float) -> ConfidenceLevel:
        """Calculate confidence level based on rule matching score"""
        if score >= 0.9:
            return ConfidenceLevel.VERY_HIGH
        elif score >= 0.7:
            return ConfidenceLevel.HIGH
        elif score >= 0.5:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def _extract_context_factors(self, context: DecisionContext,
                                requirements: Optional[Dict[str, Any]]) -> List[str]:
        """Extract relevant context factors that influenced the decision"""
        factors = []
        
        factors.append(f"Language: {context.language.value}")
        
        if context.frameworks:
            factors.append(f"Frameworks: {', '.join([f.value for f in context.frameworks])}")
        
        factors.append(f"Architecture: {context.architecture.value}")
        factors.append(f"Project size: {context.project_size}")
        factors.append(f"Team size: {context.team_size}")
        
        if context.performance_requirements != 'low':
            factors.append(f"Performance requirements: {context.performance_requirements}")
        
        if context.maintainability_requirements != 'low':
            factors.append(f"Maintainability requirements: {context.maintainability_requirements}")
        
        if context.constraints:
            factors.append(f"Constraints: {', '.join(context.constraints)}")
        
        return factors
    
    def get_decision_history(self, decision_type: Optional[DecisionType] = None) -> List[Decision]:
        """Get decision history, optionally filtered by type"""
        if decision_type:
            return [d for d in self.decision_history if d.decision_type == decision_type]
        return self.decision_history.copy()
    
    def get_pattern_recommendations(self, language: LanguageType,
                                  use_case: str) -> List[Dict[str, Any]]:
        """Get design pattern recommendations for a specific use case"""
        recommendations = []
        
        for pattern_name, pattern_info in self.pattern_library.items():
            if (language in pattern_info.get('languages', []) and
                use_case in pattern_info.get('use_cases', [])):
                recommendations.append({
                    'pattern': pattern_name,
                    'description': pattern_info['description'],
                    'applicability': 'high'
                })
        
        return recommendations
    
    def get_best_practices(self, language: LanguageType, category: str = 'general') -> List[str]:
        """Get best practices for a specific language and category"""
        language_practices = self.best_practices.get(language, {})
        return language_practices.get(category, [])