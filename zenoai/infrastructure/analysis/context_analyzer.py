"""
Context Analyzer Module - Understanding code intent, architecture patterns, and frameworks
"""

import re
from pathlib import Path
from typing import Dict, List, Set, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from .static_analyzer import AnalysisResult, LanguageType


class ArchitecturePattern(Enum):
    MVC = "mvc"
    MVVM = "mvvm"
    MVP = "mvp"
    MICROSERVICES = "microservices"
    LAYERED = "layered"
    CLEAN_ARCHITECTURE = "clean_architecture"
    HEXAGONAL = "hexagonal"
    EVENT_DRIVEN = "event_driven"
    PIPE_AND_FILTER = "pipe_and_filter"
    UNKNOWN = "unknown"


class FrameworkType(Enum):
    # Python
    DJANGO = "django"
    FLASK = "flask"
    FASTAPI = "fastapi"
    PYTEST = "pytest"
    UNITTEST = "unittest"
    
    # JavaScript/TypeScript
    REACT = "react"
    VUE = "vue"
    ANGULAR = "angular"
    EXPRESS = "express"
    NESTJS = "nestjs"
    JEST = "jest"
    MOCHA = "mocha"
    
    # Java
    SPRING = "spring"
    JUNIT = "junit"
    HIBERNATE = "hibernate"
    
    # General
    UNKNOWN = "unknown"


@dataclass
class IntentInfo:
    """Information about code intent"""
    primary_purpose: str
    secondary_purposes: List[str]
    domain: str
    complexity_level: str
    business_logic_density: float


@dataclass
class ArchitectureInfo:
    """Information about architecture patterns"""
    primary_pattern: ArchitecturePattern
    secondary_patterns: List[ArchitecturePattern]
    layer_structure: List[str]
    coupling_level: str
    cohesion_level: str


@dataclass
class FrameworkInfo:
    """Information about detected frameworks"""
    frameworks: List[FrameworkType]
    versions: Dict[str, str]
    patterns: List[str]
    conventions: List[str]


@dataclass
class TestCoverageInfo:
    """Information about test coverage"""
    test_files: List[str]
    tested_functions: Set[str]
    untested_functions: Set[str]
    test_frameworks: List[FrameworkType]
    coverage_estimate: float


@dataclass
class ContextAnalysisResult:
    """Result of contextual analysis"""
    intent: IntentInfo
    architecture: ArchitectureInfo
    frameworks: FrameworkInfo
    test_coverage: TestCoverageInfo
    dependencies_graph: Dict[str, Set[str]]
    code_smell_patterns: List[Dict[str, Any]]


class ContextAnalyzer:
    """Analyzes code context for intent, architecture, and framework patterns"""
    
    FRAMEWORK_INDICATORS = {
        FrameworkType.DJANGO: {
            'imports': ['django', 'django.db', 'django.http', 'django.urls'],
            'patterns': ['models.py', 'views.py', 'urls.py', 'settings.py'],
            'keywords': ['Model', 'View', 'URLPattern', 'HttpResponse']
        },
        FrameworkType.FLASK: {
            'imports': ['flask', 'Flask'],
            'patterns': ['app.py', 'run.py'],
            'keywords': ['@app.route', 'Flask(__name__)']
        },
        FrameworkType.FASTAPI: {
            'imports': ['fastapi', 'FastAPI'],
            'patterns': ['main.py'],
            'keywords': ['FastAPI()', '@app.get', '@app.post']
        },
        FrameworkType.REACT: {
            'imports': ['react', 'React'],
            'patterns': ['jsx', 'tsx', 'components'],
            'keywords': ['useState', 'useEffect', 'Component']
        },
        FrameworkType.EXPRESS: {
            'imports': ['express'],
            'patterns': ['server.js', 'app.js'],
            'keywords': ['express()', 'app.listen', 'app.get']
        },
        FrameworkType.SPRING: {
            'imports': ['org.springframework'],
            'patterns': ['Application.java'],
            'keywords': ['@SpringBootApplication', '@RestController', '@Service']
        }
    }
    
    ARCHITECTURE_INDICATORS = {
        ArchitecturePattern.MVC: {
            'patterns': ['models', 'views', 'controllers'],
            'files': ['model.py', 'view.py', 'controller.py'],
            'keywords': ['Model', 'View', 'Controller']
        },
        ArchitecturePattern.CLEAN_ARCHITECTURE: {
            'patterns': ['domain', 'infrastructure', 'application', 'interfaces'],
            'files': ['entities', 'use_cases', 'repositories'],
            'keywords': ['Entity', 'UseCase', 'Repository', 'Gateway']
        },
        ArchitecturePattern.MICROSERVICES: {
            'patterns': ['services', 'api-gateway', 'service-discovery'],
            'files': ['docker-compose.yml', 'Dockerfile'],
            'keywords': ['service', 'gateway', 'discovery']
        },
        ArchitecturePattern.LAYERED: {
            'patterns': ['presentation', 'business', 'data', 'persistence'],
            'files': ['dao', 'dto', 'service'],
            'keywords': ['DAO', 'DTO', 'Service', 'Layer']
        }
    }
    
    def __init__(self):
        self.analysis_cache: Dict[str, ContextAnalysisResult] = {}
    
    def analyze_project(self, project_path: str, static_results: Dict[str, AnalysisResult]) -> ContextAnalysisResult:
        """Perform comprehensive contextual analysis of a project"""
        cache_key = f"project:{project_path}"
        
        if cache_key in self.analysis_cache:
            return self.analysis_cache[cache_key]
        
        # Analyze intent
        intent = self._analyze_intent(static_results, project_path)
        
        # Analyze architecture
        architecture = self._analyze_architecture(static_results, project_path)
        
        # Detect frameworks
        frameworks = self._detect_frameworks(static_results)
        
        # Analyze test coverage
        test_coverage = self._analyze_test_coverage(static_results, project_path)
        
        # Build dependencies graph
        dependencies_graph = self._build_dependencies_graph(static_results)
        
        # Detect code smells
        code_smell_patterns = self._detect_code_smells(static_results)
        
        result = ContextAnalysisResult(
            intent=intent,
            architecture=architecture,
            frameworks=frameworks,
            test_coverage=test_coverage,
            dependencies_graph=dependencies_graph,
            code_smell_patterns=code_smell_patterns
        )
        
        self.analysis_cache[cache_key] = result
        return result
    
    def _analyze_intent(self, static_results: Dict[str, AnalysisResult], project_path: str) -> IntentInfo:
        """Analyze the primary intent and purpose of the code"""
        # Analyze file names and structure
        file_purposes = self._categorize_files(static_results.keys())
        
        # Analyze imports and dependencies
        domain_indicators = self._extract_domain_indicators(static_results)
        
        # Determine primary purpose
        primary_purpose = self._determine_primary_purpose(file_purposes, domain_indicators)
        
        # Determine secondary purposes
        secondary_purposes = self._determine_secondary_purposes(file_purposes, domain_indicators)
        
        # Determine domain
        domain = self._determine_domain(domain_indicators, project_path)
        
        # Calculate complexity and business logic density
        complexity_level = self._assess_complexity_level(static_results)
        business_logic_density = self._calculate_business_logic_density(static_results)
        
        return IntentInfo(
            primary_purpose=primary_purpose,
            secondary_purposes=secondary_purposes,
            domain=domain,
            complexity_level=complexity_level,
            business_logic_density=business_logic_density
        )
    
    def _analyze_architecture(self, static_results: Dict[str, AnalysisResult], project_path: str) -> ArchitectureInfo:
        """Analyze architecture patterns in the codebase"""
        # Analyze directory structure
        directory_structure = self._analyze_directory_structure(project_path)
        
        # Detect architecture patterns
        detected_patterns = self._detect_architecture_patterns(directory_structure, static_results)
        
        # Determine primary pattern
        primary_pattern = detected_patterns[0] if detected_patterns else ArchitecturePattern.UNKNOWN
        secondary_patterns = detected_patterns[1:] if len(detected_patterns) > 1 else []
        
        # Analyze layer structure
        layer_structure = self._extract_layer_structure(directory_structure)
        
        # Assess coupling and cohesion
        coupling_level = self._assess_coupling_level(static_results)
        cohesion_level = self._assess_cohesion_level(static_results)
        
        return ArchitectureInfo(
            primary_pattern=primary_pattern,
            secondary_patterns=secondary_patterns,
            layer_structure=layer_structure,
            coupling_level=coupling_level,
            cohesion_level=cohesion_level
        )
    
    def _detect_frameworks(self, static_results: Dict[str, AnalysisResult]) -> FrameworkInfo:
        """Detect frameworks used in the project"""
        detected_frameworks = []
        versions = {}
        patterns = []
        conventions = []
        
        # Check imports and dependencies
        all_imports = set()
        for result in static_results.values():
            for dep in result.dependencies:
                all_imports.add(dep.name)
        
        # Match against framework indicators
        for framework, indicators in self.FRAMEWORK_INDICATORS.items():
            score = 0
            
            # Check imports
            for import_name in indicators.get('imports', []):
                if any(import_name in imp for imp in all_imports):
                    score += 2
            
            # Check file patterns
            for pattern in indicators.get('patterns', []):
                if any(pattern in file_path for file_path in static_results.keys()):
                    score += 1
            
            # Check keywords in code
            for file_path, result in static_results.items():
                if result.error_info:
                    continue
                # Would need file content to check keywords
                # This is a simplified version
                if any(keyword.lower() in file_path.lower() for keyword in indicators.get('keywords', [])):
                    score += 1
            
            if score >= 2:  # Threshold for detection
                detected_frameworks.append(framework)
        
        return FrameworkInfo(
            frameworks=detected_frameworks,
            versions=versions,
            patterns=patterns,
            conventions=conventions
        )
    
    def _analyze_test_coverage(self, static_results: Dict[str, AnalysisResult], project_path: str) -> TestCoverageInfo:
        """Analyze test coverage in the project"""
        test_files = []
        tested_functions = set()
        untested_functions = set()
        test_frameworks = []
        
        # Identify test files
        for file_path, result in static_results.items():
            if self._is_test_file(file_path):
                test_files.append(file_path)
        
        # Extract all function names
        all_functions = set()
        for result in static_results.values():
            for func in result.functions:
                all_functions.add(func['name'])
        
        # Identify tested functions (simplified heuristic)
        for test_file in test_files:
            result = static_results.get(test_file)
            if result:
                for func in result.functions:
                    # Look for test functions that might test other functions
                    func_name = func['name']
                    if func_name.startswith('test_'):
                        # Try to infer what function is being tested
                        tested_name = func_name.replace('test_', '')
                        if tested_name in all_functions:
                            tested_functions.add(tested_name)
        
        untested_functions = all_functions - tested_functions
        
        # Detect test frameworks
        test_frameworks = self._detect_test_frameworks(static_results)
        
        # Calculate coverage estimate
        coverage_estimate = len(tested_functions) / len(all_functions) if all_functions else 0.0
        
        return TestCoverageInfo(
            test_files=test_files,
            tested_functions=tested_functions,
            untested_functions=untested_functions,
            test_frameworks=test_frameworks,
            coverage_estimate=coverage_estimate
        )
    
    def _build_dependencies_graph(self, static_results: Dict[str, AnalysisResult]) -> Dict[str, Set[str]]:
        """Build inter-file dependency graph"""
        graph = {}
        
        for file_path, result in static_results.items():
            graph[file_path] = set()
            
            # Add dependencies based on imports
            for dep in result.dependencies:
                if dep.is_local:
                    # Try to resolve local dependency to actual file
                    resolved_path = self._resolve_dependency_path(dep.source, file_path, static_results.keys())
                    if resolved_path:
                        graph[file_path].add(resolved_path)
        
        return graph
    
    def _detect_code_smells(self, static_results: Dict[str, AnalysisResult]) -> List[Dict[str, Any]]:
        """Detect code smell patterns across the project"""
        code_smells = []
        
        # God class detection
        for file_path, result in static_results.items():
            for cls in result.classes:
                if len(cls.get('methods', [])) > 20:  # Threshold for god class
                    code_smells.append({
                        'type': 'god_class',
                        'file': file_path,
                        'line': cls['line'],
                        'message': f"Class '{cls['name']}' has too many methods ({len(cls.get('methods', []))})",
                        'severity': 'warning'
                    })
        
        # Long parameter list detection
        for file_path, result in static_results.items():
            for func in result.functions:
                if len(func.get('args', [])) > 7:  # Threshold for long parameter list
                    code_smells.append({
                        'type': 'long_parameter_list',
                        'file': file_path,
                        'line': func['line'],
                        'message': f"Function '{func['name']}' has too many parameters ({len(func.get('args', []))})",
                        'severity': 'warning'
                    })
        
        # Duplicate code detection (simplified)
        function_signatures = {}
        for file_path, result in static_results.items():
            for func in result.functions:
                signature = f"{func['name']}_{len(func.get('args', []))}"
                if signature in function_signatures:
                    code_smells.append({
                        'type': 'duplicate_code',
                        'file': file_path,
                        'line': func['line'],
                        'message': f"Possible duplicate function '{func['name']}'",
                        'severity': 'info'
                    })
                else:
                    function_signatures[signature] = (file_path, func['line'])
        
        return code_smells
    
    def _categorize_files(self, file_paths: List[str]) -> Dict[str, List[str]]:
        """Categorize files by their apparent purpose"""
        categories = {
            'models': [],
            'views': [],
            'controllers': [],
            'services': [],
            'utils': [],
            'tests': [],
            'config': [],
            'api': [],
            'database': []
        }
        
        for file_path in file_paths:
            path_lower = file_path.lower()
            
            if any(keyword in path_lower for keyword in ['test', 'spec']):
                categories['tests'].append(file_path)
            elif any(keyword in path_lower for keyword in ['model', 'entity']):
                categories['models'].append(file_path)
            elif any(keyword in path_lower for keyword in ['view', 'template']):
                categories['views'].append(file_path)
            elif any(keyword in path_lower for keyword in ['controller', 'handler']):
                categories['controllers'].append(file_path)
            elif any(keyword in path_lower for keyword in ['service', 'business']):
                categories['services'].append(file_path)
            elif any(keyword in path_lower for keyword in ['util', 'helper', 'tool']):
                categories['utils'].append(file_path)
            elif any(keyword in path_lower for keyword in ['config', 'setting']):
                categories['config'].append(file_path)
            elif any(keyword in path_lower for keyword in ['api', 'endpoint', 'route']):
                categories['api'].append(file_path)
            elif any(keyword in path_lower for keyword in ['db', 'database', 'dao', 'repository']):
                categories['database'].append(file_path)
        
        return categories
    
    def _extract_domain_indicators(self, static_results: Dict[str, AnalysisResult]) -> Dict[str, int]:
        """Extract indicators about the application domain"""
        domain_keywords = {
            'web': ['http', 'url', 'request', 'response', 'server', 'client', 'api'],
            'data': ['database', 'sql', 'query', 'table', 'record', 'data'],
            'ml': ['model', 'train', 'predict', 'dataset', 'feature', 'algorithm'],
            'game': ['player', 'score', 'level', 'game', 'sprite', 'render'],
            'finance': ['account', 'transaction', 'payment', 'money', 'balance'],
            'ecommerce': ['product', 'cart', 'order', 'customer', 'inventory'],
            'social': ['user', 'friend', 'message', 'post', 'comment', 'like'],
            'iot': ['sensor', 'device', 'telemetry', 'signal', 'hardware']
        }
        
        domain_scores = {domain: 0 for domain in domain_keywords}
        
        # Count keyword occurrences in imports, function names, class names
        for result in static_results.values():
            all_names = []
            
            # Add dependency names
            all_names.extend([dep.name.lower() for dep in result.dependencies])
            
            # Add function names
            all_names.extend([func['name'].lower() for func in result.functions])
            
            # Add class names
            all_names.extend([cls['name'].lower() for cls in result.classes])
            
            # Score domains
            for domain, keywords in domain_keywords.items():
                for keyword in keywords:
                    domain_scores[domain] += sum(1 for name in all_names if keyword in name)
        
        return domain_scores
    
    def _determine_primary_purpose(self, file_purposes: Dict[str, List[str]], domain_indicators: Dict[str, int]) -> str:
        """Determine the primary purpose of the codebase"""
        # Count file categories
        category_counts = {cat: len(files) for cat, files in file_purposes.items() if files}
        
        # Determine purpose based on file distribution
        if category_counts.get('tests', 0) > sum(category_counts.values()) * 0.3:
            return "testing_framework"
        elif category_counts.get('api', 0) > 0 or category_counts.get('controllers', 0) > 0:
            return "web_application"
        elif category_counts.get('models', 0) > 0 and category_counts.get('database', 0) > 0:
            return "data_application"
        elif category_counts.get('utils', 0) > sum(category_counts.values()) * 0.5:
            return "utility_library"
        else:
            # Use domain indicators
            top_domain = max(domain_indicators, key=domain_indicators.get)
            if domain_indicators[top_domain] > 0:
                return f"{top_domain}_application"
            return "general_application"
    
    def _determine_secondary_purposes(self, file_purposes: Dict[str, List[str]], domain_indicators: Dict[str, int]) -> List[str]:
        """Determine secondary purposes of the codebase"""
        purposes = []
        
        category_counts = {cat: len(files) for cat, files in file_purposes.items() if files}
        
        if category_counts.get('tests', 0) > 5:
            purposes.append("comprehensive_testing")
        
        if category_counts.get('config', 0) > 3:
            purposes.append("configurable_system")
        
        if category_counts.get('utils', 0) > 5:
            purposes.append("utility_functions")
        
        return purposes
    
    def _determine_domain(self, domain_indicators: Dict[str, int], project_path: str) -> str:
        """Determine the application domain"""
        # Check project path for domain clues
        path_lower = project_path.lower()
        
        domain_path_keywords = {
            'web': ['web', 'api', 'server', 'http'],
            'ml': ['ml', 'ai', 'machine-learning', 'data-science'],
            'game': ['game', 'gaming'],
            'finance': ['finance', 'banking', 'payment'],
            'ecommerce': ['shop', 'store', 'ecommerce', 'commerce'],
            'social': ['social', 'chat', 'messaging'],
            'iot': ['iot', 'sensor', 'device']
        }
        
        for domain, keywords in domain_path_keywords.items():
            if any(keyword in path_lower for keyword in keywords):
                return domain
        
        # Fallback to indicators
        top_domain = max(domain_indicators, key=domain_indicators.get)
        return top_domain if domain_indicators[top_domain] > 0 else "general"
    
    def _assess_complexity_level(self, static_results: Dict[str, AnalysisResult]) -> str:
        """Assess the overall complexity level of the codebase"""
        total_complexity = 0
        complexity_count = 0
        
        for result in static_results.values():
            for func in result.functions:
                if 'complexity' in func:
                    total_complexity += func['complexity']
                    complexity_count += 1
        
        if complexity_count == 0:
            return "unknown"
        
        avg_complexity = total_complexity / complexity_count
        
        if avg_complexity < 3:
            return "low"
        elif avg_complexity < 7:
            return "medium"
        else:
            return "high"
    
    def _calculate_business_logic_density(self, static_results: Dict[str, AnalysisResult]) -> float:
        """Calculate the density of business logic in the codebase"""
        business_logic_files = 0
        total_files = len(static_results)
        
        for file_path, result in static_results.items():
            # Heuristic: files with models, services, or business logic keywords
            if (any(keyword in file_path.lower() for keyword in ['model', 'service', 'business', 'domain']) or
                len(result.classes) > 0 or len(result.functions) > 3):
                business_logic_files += 1
        
        return business_logic_files / total_files if total_files > 0 else 0.0
    
    def _analyze_directory_structure(self, project_path: str) -> List[str]:
        """Analyze the directory structure of the project"""
        try:
            path = Path(project_path)
            directories = []
            
            for item in path.rglob('*'):
                if item.is_dir():
                    relative_path = item.relative_to(path)
                    directories.append(str(relative_path))
            
            return directories
        except Exception:
            return []
    
    def _detect_architecture_patterns(self, directory_structure: List[str], static_results: Dict[str, AnalysisResult]) -> List[ArchitecturePattern]:
        """Detect architecture patterns from directory structure and code"""
        detected_patterns = []
        
        for pattern, indicators in self.ARCHITECTURE_INDICATORS.items():
            score = 0
            
            # Check directory patterns
            for dir_pattern in indicators.get('patterns', []):
                if any(dir_pattern in directory for directory in directory_structure):
                    score += 2
            
            # Check file patterns
            for file_pattern in indicators.get('files', []):
                if any(file_pattern in file_path for file_path in static_results.keys()):
                    score += 1
            
            if score >= 2:  # Threshold for detection
                detected_patterns.append(pattern)
        
        return sorted(detected_patterns, key=lambda x: x.value)
    
    def _extract_layer_structure(self, directory_structure: List[str]) -> List[str]:
        """Extract the layer structure from directory analysis"""
        common_layers = ['presentation', 'business', 'data', 'domain', 'infrastructure', 'application']
        
        detected_layers = []
        for layer in common_layers:
            if any(layer in directory for directory in directory_structure):
                detected_layers.append(layer)
        
        return detected_layers
    
    def _assess_coupling_level(self, static_results: Dict[str, AnalysisResult]) -> str:
        """Assess the coupling level between modules"""
        total_dependencies = 0
        total_files = len(static_results)
        
        for result in static_results.values():
            total_dependencies += len([dep for dep in result.dependencies if dep.is_local])
        
        if total_files == 0:
            return "unknown"
        
        avg_dependencies = total_dependencies / total_files
        
        if avg_dependencies < 2:
            return "low"
        elif avg_dependencies < 5:
            return "medium"
        else:
            return "high"
    
    def _assess_cohesion_level(self, static_results: Dict[str, AnalysisResult]) -> str:
        """Assess the cohesion level within modules"""
        # Simplified heuristic based on functions per file
        total_functions = 0
        total_files = len(static_results)
        
        for result in static_results.values():
            total_functions += len(result.functions)
        
        if total_files == 0:
            return "unknown"
        
        avg_functions_per_file = total_functions / total_files
        
        if avg_functions_per_file < 3:
            return "low"
        elif avg_functions_per_file < 8:
            return "medium"
        else:
            return "high"
    
    def _is_test_file(self, file_path: str) -> bool:
        """Check if a file is a test file"""
        path_lower = file_path.lower()
        return any(keyword in path_lower for keyword in ['test', 'spec', '_test.', '.test.'])
    
    def _detect_test_frameworks(self, static_results: Dict[str, AnalysisResult]) -> List[FrameworkType]:
        """Detect test frameworks used in the project"""
        test_frameworks = []
        
        test_framework_indicators = {
            FrameworkType.PYTEST: ['pytest', 'test_'],
            FrameworkType.UNITTEST: ['unittest', 'TestCase'],
            FrameworkType.JEST: ['jest', 'describe', 'it'],
            FrameworkType.MOCHA: ['mocha', 'describe', 'it'],
            FrameworkType.JUNIT: ['junit', '@Test']
        }
        
        all_imports = set()
        all_function_names = set()
        
        for result in static_results.values():
            all_imports.update(dep.name for dep in result.dependencies)
            all_function_names.update(func['name'] for func in result.functions)
        
        for framework, indicators in test_framework_indicators.items():
            if any(indicator in all_imports or 
                   any(indicator in name for name in all_function_names) 
                   for indicator in indicators):
                test_frameworks.append(framework)
        
        return test_frameworks
    
    def _resolve_dependency_path(self, dep_source: str, current_file: str, all_files: List[str]) -> Optional[str]:
        """Resolve a local dependency to an actual file path"""
        current_dir = Path(current_file).parent
        
        # Handle relative imports
        if dep_source.startswith('.'):
            # Simplified resolution - would need more sophisticated logic
            for file_path in all_files:
                if dep_source.replace('.', '/') in file_path:
                    return file_path
        
        return None