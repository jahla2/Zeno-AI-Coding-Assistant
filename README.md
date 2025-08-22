# ZenoAI - Interactive Coding Assistant

A clean, well-architected AI coding assistant following clean architecture principles.

## Architecture Overview

This project follows **Clean Architecture** principles with clear separation of concerns:

```
zenoai/
├── app/                    # 🎯 Application Layer
│   ├── cli.py             # Command line interface
│   └── main.py            # Main application logic (CleanAgent)
│
├── domain/                 # 🏢 Domain Layer (Business Logic)
│   ├── entities/          # Business entities
│   ├── interfaces/        # Abstract interfaces
│   └── services/          # Domain services
│       ├── agent_service.py    # Core agent orchestration
│       └── tool_executor.py    # Tool execution service
│
├── infrastructure/        # 🔧 Infrastructure Layer
│   ├── llm/              # Large Language Model integration
│   │   └── client.py     # LLM client implementation
│   ├── storage/          # Data persistence
│   │   └── memory.py     # Memory management
│   ├── tools/            # External tool integrations
│   │   ├── file_operations.py
│   │   ├── search_tools.py
│   │   └── shell_executor.py
│   └── ui/               # User interface components
│       ├── console_ui.py      # Console interface
│       └── progress_display.py # Progress tracking
│
└── shared/               # 🔗 Shared Utilities
    ├── constants.py      # Application constants
    ├── exceptions.py     # Custom exceptions
    ├── security.py       # Security controls
    └── utils.py          # Utility functions
```

## Key Features

- **Clean Architecture**: Proper separation of concerns
- **Domain-Driven Design**: Business logic isolated in domain layer
- **Dependency Inversion**: Infrastructure depends on domain, not vice versa
- **Single Responsibility**: Each module has one clear purpose
- **SOLID Principles**: Well-structured, maintainable code

## Running the Application

```bash
# Run the main application
python run_clean_agent.py

# Or run directly from the CLI module
python -m zenoai.app.cli
```

## Code Quality Improvements

### Before (Issues):
- ❌ Multiple duplicate agent files (agent.py, enhanced_agent.py, improved_agent.py, etc.)
- ❌ Monolithic structure with tools scattered in single directory
- ❌ Circular dependencies and unclear boundaries
- ❌ Mixed concerns (UI logic mixed with business logic)
- ❌ Inconsistent naming conventions

### After (Clean Architecture):
- ✅ Single responsibility principle - each file has one clear purpose
- ✅ Layered architecture with proper dependency direction
- ✅ Clear separation between domain logic and infrastructure
- ✅ Consistent naming following clean code principles
- ✅ Eliminated duplicate and unused code
- ✅ Modular, testable, and maintainable structure

## Layer Responsibilities

### 🎯 Application Layer
- Entry points and CLI interfaces
- Orchestrates use cases
- Handles user input/output

### 🏢 Domain Layer  
- Core business logic
- Domain entities and value objects
- Domain services and interfaces
- Independent of external concerns

### 🔧 Infrastructure Layer
- External integrations (LLM, file system, UI)
- Implementation of domain interfaces
- Technical details and frameworks

### 🔗 Shared Layer
- Common utilities and constants
- Custom exceptions
- Cross-cutting concerns

## Benefits of This Architecture

1. **Maintainability**: Easy to modify and extend
2. **Testability**: Each layer can be tested independently
3. **Flexibility**: Easy to swap implementations
4. **Clarity**: Clear boundaries and responsibilities
5. **Scalability**: Can grow without becoming messy

## Development Guidelines

- Keep domain layer pure (no external dependencies)
- Use dependency injection for infrastructure components
- Follow consistent naming conventions
- Maintain single responsibility principle
- Write tests for each layer independently