#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify the new clean architecture structure works correctly
"""

import sys
if sys.platform.startswith('win'):
    sys.stdout.reconfigure(encoding='utf-8')

def test_imports():
    """Test that all key imports work"""
    print("Testing imports...")
    
    try:
        # Test main application import
        from zenoai.app.main import CleanAgent
        print("[OK] Main CleanAgent import successful")
        
        # Test infrastructure imports
        from zenoai.infrastructure.ui.console_ui import ZenoUI
        print("[OK] UI import successful")
        
        from zenoai.infrastructure.llm.client import chat
        print("[OK] LLM client import successful")
        
        # Test domain services
        from zenoai.domain.services.agent_service import orchestrator
        print("[OK] Agent service import successful")
        
        # Test shared utilities
        from zenoai.shared.constants import DEFAULT_MODEL
        from zenoai.shared.exceptions import ZenoAIError
        print("[OK] Shared utilities import successful")
        
        # Test tool imports
        from zenoai.infrastructure.tools.file_operations import read_file
        from zenoai.infrastructure.tools.search_tools import grep_search
        print("[OK] Tool imports successful")
        
        print("\n*** All imports successful! Clean architecture is working correctly.")
        return True
        
    except ImportError as e:
        print(f"X Import failed: {e}")
        return False

def test_agent_creation():
    """Test that we can create an agent instance"""
    print("\nTesting agent creation...")
    
    try:
        from zenoai.app.main import CleanAgent
        agent = CleanAgent()
        print("[OK] CleanAgent instance created successfully")
        
        # Test that key components are initialized
        assert hasattr(agent, 'ui'), "Agent should have UI component"
        assert hasattr(agent, 'claude_executor'), "Agent should have tool executor"
        assert hasattr(agent, 'conversation_messages'), "Agent should have conversation history"
        
        print("[OK] Agent components initialized correctly")
        return True
        
    except Exception as e:
        print(f"X Agent creation failed: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("ZenoAI Clean Architecture Structure Test")
    print("=" * 60)
    
    success = True
    success &= test_imports()
    success &= test_agent_creation()
    
    print("\n" + "=" * 60)
    if success:
        print("*** All tests passed! Clean architecture is working correctly.")
        print("[OK] Project structure reorganization successful!")
    else:
        print("X Some tests failed. Check the errors above.")
    print("=" * 60)
    
    return success

if __name__ == "__main__":
    main()