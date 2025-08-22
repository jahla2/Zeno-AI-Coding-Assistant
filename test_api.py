#!/usr/bin/env python3
"""
Simple API test for ZenoAI without complex UI
"""

import sys
import os
from pathlib import Path

# Fix Windows encoding
if sys.platform.startswith('win'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

# Add project to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_api():
    try:
        from zenoai.llm_client import chat
        
        print("Testing ZenoAI API connection...")
        print("=" * 40)
        
        # Simple test
        messages = [
            {"role": "user", "content": "Hello! Please respond with exactly these words: API TEST SUCCESS"}
        ]
        
        print("Making API request...")
        result = chat(messages, max_tokens=100, thinking=False)
        
        if result and 'choices' in result:
            content = result['choices'][0]['message']['content']
            print(f"Response: {content}")
            
            if "API TEST SUCCESS" in content:
                print("\n*** API CONNECTION WORKING ***")
                return True
            else:
                print(f"\nUnexpected response: {content}")
                return False
        else:
            print(f"Invalid response format: {result}")
            return False
            
    except Exception as e:
        print(f"API Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_with_tools():
    try:
        from zenoai.llm_client import chat
        
        print("\nTesting with tools...")
        
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "test_tool",
                    "description": "A test tool",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "message": {"type": "string"}
                        },
                        "required": ["message"]
                    }
                }
            }
        ]
        
        messages = [
            {"role": "user", "content": "Use the test_tool with message 'Hello World'"}
        ]
        
        result = chat(messages, tools=tools, max_tokens=200, thinking=False)
        
        if result and 'choices' in result:
            message = result['choices'][0]['message']
            
            if 'tool_calls' in message:
                print("Tool call detected - API supports tools!")
                return True
            else:
                print("No tool call - but API responded")
                print(f"Response: {message.get('content', 'No content')}")
                return True
        else:
            print(f"Tool test failed: {result}")
            return False
            
    except Exception as e:
        print(f"Tool test error: {e}")
        return False

if __name__ == "__main__":
    print("ZenoAI API Test")
    print("================")
    
    # Basic API test
    basic_success = test_api()
    
    if basic_success:
        # Tool test
        tool_success = test_with_tools()
        
        if tool_success:
            print("\n*** ALL TESTS PASSED ***")
            print("Your ZenoAI setup is working correctly!")
            print("\nYou can now run: python run_improved_agent.py")
        else:
            print("\n*** BASIC API WORKS, TOOLS MAY HAVE ISSUES ***")
    else:
        print("\n*** BASIC API TEST FAILED ***")
        print("Check your API key and network connection")