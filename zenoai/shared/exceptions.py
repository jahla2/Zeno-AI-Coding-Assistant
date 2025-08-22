"""
Custom exceptions for ZenoAI application
"""

class ZenoAIError(Exception):
    """Base exception for ZenoAI application"""
    pass

class LLMClientError(ZenoAIError):
    """Exception raised when LLM client fails"""
    pass

class ToolExecutionError(ZenoAIError):
    """Exception raised when tool execution fails"""
    pass

class FileOperationError(ZenoAIError):
    """Exception raised during file operations"""
    pass

class SecurityError(ZenoAIError):
    """Exception raised for security violations"""
    pass

class MemoryError(ZenoAIError):
    """Exception raised during memory operations"""
    pass

class ConfigurationError(ZenoAIError):
    """Exception raised for configuration issues"""
    pass