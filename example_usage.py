"""
Example Usage of the Agentic Coding Assistant

This demonstrates the complete workflow as described in the specification:
- File System Interface & Discovery
- Code Analysis Pipeline  
- Task Planning & Execution
- Intelligent Decision Making
- Communication Protocol
- Status Updates & Change Reporting
"""

import asyncio
import json
from pathlib import Path

# Import the main orchestrator
from zenoai.infrastructure.orchestrator.agentic_assistant import AgenticCodingAssistant


def print_status_update(status_update):
    """Callback to print status updates in real-time"""
    timestamp = status_update.timestamp.strftime("%H:%M:%S")
    level = status_update.level.value.upper()
    message = status_update.message
    
    # Add color coding based on level
    if level == "SUCCESS":
        print(f"[{timestamp}] ✅ {message}")
    elif level == "ERROR":
        print(f"[{timestamp}] ❌ {message}")
    elif level == "WARNING":
        print(f"[{timestamp}] ⚠️  {message}")
    elif level == "INFO":
        print(f"[{timestamp}] ℹ️  {message}")
    else:
        print(f"[{timestamp}] {level}: {message}")


async def example_workflow():
    """Demonstrate the complete agentic coding assistant workflow"""
    
    print("🤖 Agentic Coding Assistant Demo")
    print("=" * 60)
    
    # Initialize the assistant with the current project
    project_path = Path(__file__).parent
    assistant = AgenticCodingAssistant(str(project_path))
    
    # Subscribe to status updates for real-time feedback
    assistant.subscribe_to_status(print_status_update)
    
    print(f"📁 Project Path: {project_path}")
    print()
    
    # Example 1: Analyze the codebase
    print("🔍 Example 1: Comprehensive Codebase Analysis")
    print("-" * 50)
    
    try:
        analysis_result = await assistant.analyze_codebase()
        
        print("\n📊 Analysis Summary:")
        insights = analysis_result.get('insights', [])
        for insight in insights:
            print(f"  • {insight}")
        
        print(f"\n📈 Statistics:")
        project_analysis = analysis_result.get('project_analysis', {})
        print(f"  • Files analyzed: {len(project_analysis)}")
        
        context_analysis = analysis_result.get('context_analysis')
        if context_analysis:
            print(f"  • Primary purpose: {context_analysis['intent']['primary_purpose']}")
            print(f"  • Architecture: {context_analysis['architecture']['primary_pattern']}")
            frameworks = context_analysis['frameworks']['frameworks']
            if frameworks:
                print(f"  • Frameworks: {', '.join(frameworks)}")
    
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
    
    print("\n" + "="*60 + "\n")
    
    # Example 2: Process a feature request
    print("🚀 Example 2: Feature Implementation Request")
    print("-" * 50)
    
    user_request = "Add input validation to user registration forms"
    print(f"📝 Request: {user_request}")
    print()
    
    try:
        # Process the request through the complete workflow
        result = await assistant.process_request(
            user_request,
            options={
                'dry_run': True,  # Don't actually modify files in demo
                'backup_enabled': True,
                'validation_enabled': True
            }
        )
        
        print(f"\n✅ Request Processing Complete!")
        print(f"📋 Session ID: {result.get('session_id')}")
        print(f"🎯 Success: {result.get('success')}")
        
        if result.get('execution_plan'):
            plan = result['execution_plan']
            print(f"📋 Plan: {plan.get('title')}")
            print(f"⏱️  Estimated effort: {plan.get('total_estimated_effort')} minutes")
            print(f"📝 Tasks: {len(plan.get('tasks', []))}")
    
    except Exception as e:
        print(f"❌ Request processing failed: {e}")
    
    print("\n" + "="*60 + "\n")
    
    # Example 3: Get improvement suggestions
    print("💡 Example 3: Improvement Suggestions")
    print("-" * 50)
    
    try:
        suggestions = await assistant.suggest_improvements()
        
        if suggestions:
            print("🔧 Recommended Improvements:")
            for i, suggestion in enumerate(suggestions[:5], 1):  # Show top 5
                print(f"  {i}. {suggestion['title']}")
                print(f"     Type: {suggestion['type']}")
                print(f"     Priority: {suggestion['priority']}")
                print(f"     Description: {suggestion['description']}")
                if 'estimated_effort' in suggestion:
                    print(f"     Effort: {suggestion['estimated_effort']} minutes")
                print()
        else:
            print("✨ No improvements needed - codebase looks good!")
    
    except Exception as e:
        print(f"❌ Failed to get suggestions: {e}")
    
    print("\n" + "="*60 + "\n")
    
    # Example 4: Session status
    print("📊 Example 4: Session Status")
    print("-" * 50)
    
    try:
        status = assistant.get_session_status()
        print("📋 Current Session:")
        print(f"  • Session ID: {status.get('session_id')}")
        print(f"  • Analysis completed: {status.get('analysis_completed')}")
        print(f"  • Context analyzed: {status.get('context_analyzed')}")
        print(f"  • Execution active: {status.get('execution_active')}")
        
        if status.get('active_plan'):
            plan = status['active_plan']
            print(f"  • Active plan: {plan.get('title')}")
    
    except Exception as e:
        print(f"❌ Failed to get status: {e}")
    
    print("\n🎉 Demo Complete!")
    print("The agentic coding assistant has demonstrated:")
    print("  ✅ File system interface and discovery")
    print("  ✅ Static analysis and contextual understanding") 
    print("  ✅ Task planning and decomposition")
    print("  ✅ Intelligent decision making")
    print("  ✅ Real-time status communication")
    print("  ✅ Change tracking and reporting")


async def simple_request_example():
    """Simple example showing just the main workflow"""
    
    print("🔥 Simple Request Example")
    print("=" * 40)
    
    # Initialize assistant
    assistant = AgenticCodingAssistant(".")
    assistant.subscribe_to_status(print_status_update)
    
    # Process a simple request
    result = await assistant.process_request(
        "Add error handling to the main functions",
        options={'dry_run': True}
    )
    
    print(f"\n🎯 Result: {'Success' if result['success'] else 'Failed'}")
    if result.get('execution_plan'):
        tasks = result['execution_plan'].get('tasks', [])
        print(f"📝 Generated {len(tasks)} tasks to complete the request")


if __name__ == "__main__":
    print("🤖 Agentic Coding Assistant Examples")
    print("Choose an example to run:")
    print("1. Complete workflow demonstration")
    print("2. Simple request example")
    
    choice = input("\nEnter choice (1-2): ").strip()
    
    try:
        if choice == "1":
            asyncio.run(example_workflow())
        elif choice == "2":
            asyncio.run(simple_request_example())
        else:
            print("Invalid choice. Running complete demo...")
            asyncio.run(example_workflow())
    except KeyboardInterrupt:
        print("\n\n👋 Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()