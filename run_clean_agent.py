#!/usr/bin/env python3
"""
Clean ZenoAI Agent Launcher

Simple, clean terminal interface with smart reasoning.
No verbose phase messages - just thinking box and clean execution.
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

def main():
    print("Starting ZenoAI Clean Agent")
    print("=" * 40)
    print("Simple interface, smart reasoning")
    print("No verbose phases - just clean execution")
    print("=" * 40)
    print()
    
    try:
        from zenoai.app.main import CleanAgent
        
        # Create and run the clean agent
        agent = CleanAgent()
        agent.run_clean_loop()
        
    except KeyboardInterrupt:
        print("\nAgent stopped by user")
    except ImportError as e:
        print(f"Import error: {e}")
        print("Make sure you're in the correct directory")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()