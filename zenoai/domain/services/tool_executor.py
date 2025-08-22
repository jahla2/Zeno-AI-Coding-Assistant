





"""
Claude-style tool execution display system
"""

from typing import Dict, Any, List

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.tree import Tree
    RICH_AVAILABLE = True
    console = Console()
except ImportError:
    RICH_AVAILABLE = False
    console = None

class ClaudeStyleToolExecutor:
    def __init__(self, ui):
        self.ui = ui
        self.tool_counter = 0
    
    def show_tool_plan(self, tools_to_execute: List[Dict[str, Any]]):
        """Show the planned tool executions like Claude"""
        if not tools_to_execute:
            return
            
        if RICH_AVAILABLE:
            console.print("\n[bold blue]🔧 Planned Tool Executions:[/bold blue]")
            
            tree = Tree("📋 Execution Plan")
            for i, tool in enumerate(tools_to_execute, 1):
                tool_name = tool.get("name", "unknown")
                args = tool.get("args", {})
                
                # Show key arguments
                key_args = []
                for key, value in args.items():
                    if key in ['cmd', 'path', 'pattern', 'content']:
                        if len(str(value)) > 50:
                            key_args.append(f"{key}={str(value)[:50]}...")
                        else:
                            key_args.append(f"{key}={value}")
                
                args_str = ", ".join(key_args) if key_args else "no args"
                tree.add(f"[green]{i}.[/green] [cyan]{tool_name}[/cyan] ({args_str})")
            
            console.print(tree)
            console.print()
        else:
            print("\n🔧 Planned Tool Executions:")
            print("📋 Execution Plan")
            for i, tool in enumerate(tools_to_execute, 1):
                tool_name = tool.get("name", "unknown")
                args = tool.get("args", {})
                key_args = []
                for key, value in args.items():
                    if key in ['cmd', 'path', 'pattern', 'content']:
                        if len(str(value)) > 50:
                            key_args.append(f"{key}={str(value)[:50]}...")
                        else:
                            key_args.append(f"{key}={value}")
                args_str = ", ".join(key_args) if key_args else "no args"
                print(f"  {i}. {tool_name} ({args_str})")
            print()
    
    def execute_tool_with_display(self, tool_name: str, args: Dict[str, Any], tool_function) -> Dict[str, Any]:
        """Execute a tool with Claude-style display"""
        self.tool_counter += 1
        
        if RICH_AVAILABLE:
            # Show tool execution header like Claude
            console.print(f"[bold green]●[/bold green] [cyan]{tool_name}[/cyan]")
            
            # Show key arguments
            if args:
                key_args = {k: v for k, v in args.items() if k in ['cmd', 'path', 'pattern', 'content']}
                if key_args:
                    for key, value in key_args.items():
                        if key == 'content' and len(str(value)) > 100:
                            console.print(f"  [dim]⎿ {key}: {str(value)[:100]}...[/dim]")
                        else:
                            console.print(f"  [dim]⎿ {key}: {value}[/dim]")
        else:
            # Fallback display
            print(f"● {tool_name}")
            if args:
                key_args = {k: v for k, v in args.items() if k in ['cmd', 'path', 'pattern', 'content']}
                if key_args:
                    for key, value in key_args.items():
                        if key == 'content' and len(str(value)) > 100:
                            print(f"  ⎿ {key}: {str(value)[:100]}...")
                        else:
                            print(f"  ⎿ {key}: {value}")
        
        # Execute the tool
        try:
            result = tool_function(tool_name, args)
            
            # Show result summary
            if isinstance(result, dict):
                if result.get("ok") is True:
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Completed successfully[/green]")
                    else:
                        print(f"  ✓ Completed successfully")
                elif result.get("ok") is False:
                    error_msg = result.get('stderr', 'Unknown error')
                    if RICH_AVAILABLE:
                        console.print(f"  [red]✗ Failed: {error_msg}[/red]")
                    else:
                        print(f"  ✗ Failed: {error_msg}")
                elif 'files' in result:
                    count = len(result['files']) if isinstance(result['files'], list) else result.get('total', 0)
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Found {count} files[/green]")
                    else:
                        print(f"  ✓ Found {count} files")
                elif 'results' in result:
                    count = len(result['results']) if isinstance(result['results'], list) else result.get('total', 0)
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Found {count} matches[/green]")
                    else:
                        print(f"  ✓ Found {count} matches")
                elif 'content' in result:
                    lines = len(result['content'].split('\n')) if result['content'] else 0
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Read {lines} lines[/green]")
                    else:
                        print(f"  ✓ Read {lines} lines")
                elif 'path' in result:
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Written to {result['path']}[/green]")
                    else:
                        print(f"  ✓ Written to {result['path']}")
                elif 'analysis' in result:
                    analysis = result['analysis']
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Analyzed {analysis['language']} file ({analysis['total_lines']} lines)[/green]")
                        if analysis.get('functions'):
                            console.print(f"    [dim]Found {len(analysis['functions'])} functions[/dim]")
                        if analysis.get('classes'):
                            console.print(f"    [dim]Found {len(analysis['classes'])} classes[/dim]")
                    else:
                        print(f"  ✓ Analyzed {analysis['language']} file ({analysis['total_lines']} lines)")
                        if analysis.get('functions'):
                            print(f"    Found {len(analysis['functions'])} functions")
                        if analysis.get('classes'):
                            print(f"    Found {len(analysis['classes'])} classes")
                elif 'edits_count' in result and result.get('success'):
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Updated {result['file_path']} with {result['lines_added']} additions and {result['lines_removed']} removals[/green]")
                    else:
                        print(f"  ✓ Updated {result['file_path']} with {result['lines_added']} additions and {result['lines_removed']} removals")
                else:
                    if RICH_AVAILABLE:
                        console.print(f"  [green]✓ Completed[/green]")
                    else:
                        print(f"  ✓ Completed")
            
            if RICH_AVAILABLE:
                console.print()  # Add spacing
            else:
                print()
            return result
            
        except Exception as e:
            if RICH_AVAILABLE:
                console.print(f"  [red]✗ Error: {str(e)}[/red]")
                console.print()
            else:
                print(f"  ✗ Error: {str(e)}")
                print()
            return {"error": str(e)}
    
    def show_execution_summary(self, tools_used: List[str], success_count: int, total_count: int):
        """Show execution summary like Claude"""
        if total_count == 0:
            return
            
        if success_count == total_count:
            status = "[green]✓ All operations completed successfully[/green]"
        else:
            status = f"[yellow]⚠ {success_count}/{total_count} operations completed[/yellow]"
        
        console.print(f"\n[bold]📊 Execution Summary:[/bold] {status}")
        console.print(f"[dim]Tools used: {', '.join(set(tools_used))}[/dim]")
        console.print()

# Example usage patterns like Claude:
def show_claude_style_example():
    """Show how the tool execution looks like Claude"""
    print("""
Example Claude-style tool execution:

🔧 Planned Tool Executions:
📋 Execution Plan
├── 1. Read (path=zenoai/agent.py)
├── 2. List (path=zenoai)
└── 3. Write (path=zenoai/__init__.py, content=...)

● Read(zenoai/agent.py)
  ⎿ Read 269 lines

● List(zenoai)
  ⎿ Listed 8 files

● Write(zenoai/__init__.py)
  ⎿ content: \"\"\"ZenoAi package\"\"\"
  ✓ Written to zenoai/__init__.py

📊 Execution Summary: ✓ All operations completed successfully
Tools used: Read, List, Write
    """)

if __name__ == "__main__":
    show_claude_style_example()