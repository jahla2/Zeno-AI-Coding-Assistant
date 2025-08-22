import time
import threading
from typing import Optional, Dict, Tuple

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.markdown import Markdown
    from rich.syntax import Syntax
    from rich.live import Live
    from rich.table import Table
    from rich.align import Align
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("⚠️  Rich not installed. Install with: pip install rich>=13.0.0")
    print("Using basic terminal output instead...")

if RICH_AVAILABLE:
    console = Console()
else:
    # Fallback console for basic output
    class BasicConsole:
        def print(self, *args, **kwargs):
            print(*args)
        def input(self, prompt=""):
            return input(prompt)
        def clear(self):
            import os
            os.system('cls' if os.name == 'nt' else 'clear')
    console = BasicConsole()

class ZenoUI:
    def __init__(self):
        self.thinking_active = False
        self.thinking_thread: Optional[threading.Thread] = None
        self.progress: Optional[Progress] = None
        self.current_role = "🤖 ZenoAi (AI Coding Assistant) - ReyLabX"  # Default title
        
    def set_role_title(self, role_name: str):
        """Set the current role for display in UI"""
        self.current_role = f"🤖 ZenoAi {role_name} - ReyLabX"
        
    def show_welcome(self):
        """Show minimal welcome message"""
        if RICH_AVAILABLE:
            console.print("[bold blue]ZenoAi Terminal Agent[/bold blue] v0.1 - [dim]ReyLabX[/dim]")
            console.print()
        else:
            print("ZenoAi Terminal Agent v0.1 - ReyLabX")
            print()

    def start_thinking_animation(self, message: str = "Thinking..."):
        """Show static thinking message"""
        self.thinking_active = True
        
        if RICH_AVAILABLE:
            console.print(f"[dim blue]🧠 {message}[/dim blue]")
        else:
            print(f"🧠 {message}")
            
        # No animation thread needed - just static message

    def stop_thinking_animation(self):
        """Stop the thinking animation"""
        self.thinking_active = False
        # No animation to stop - just set flag

    def show_user_input(self, text: str):
        """Display user input with box for better visibility"""
        if RICH_AVAILABLE:
            user_panel = Panel(
                Text(text, style="white"),
                title="💬 User",
                border_style="green",
                padding=(0, 1)
            )
            console.print(user_panel)
            console.print()
        else:
            print(f"> {text}")
            print()

    def show_assistant_response(self, text: str, tools_used: list = None):
        """Display assistant response with box for better visibility"""
        if RICH_AVAILABLE:
            if text.strip():
                # Create response panel with Claude-style formatting
                response_text = text
                if tools_used:
                    response_text += f"\n\n[dim]Tools used: {', '.join(tools_used)}[/dim]"
                
                response_panel = Panel(
                    response_text,
                    title=f"{self.current_role}",
                    border_style="blue",
                    padding=(0, 1)
                )
                console.print(response_panel)
            else:
                console.print("[dim](No response)[/dim]")
            console.print()
        else:
            print(text)
            if tools_used:
                print(f"Tools used: {', '.join(tools_used)}")
            print()

    def show_tool_execution(self, tool_name: str, args: dict):
        """Show tool execution with Claude-style display"""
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

    def show_tool_result(self, result: dict):
        """Show tool execution result with Claude-style display"""
        if RICH_AVAILABLE:
            if isinstance(result, dict):
                if result.get("ok") is True:
                    console.print(f"  [green]✓ Completed successfully[/green]")
                elif result.get("ok") is False:
                    error_msg = result.get('stderr', 'Unknown error')
                    console.print(f"  [red]✗ Failed: {error_msg}[/red]")
                elif 'files' in result:
                    count = len(result['files']) if isinstance(result['files'], list) else result.get('total', 0)
                    console.print(f"  [green]✓ Found {count} files[/green]")
                elif 'results' in result:
                    count = len(result['results']) if isinstance(result['results'], list) else result.get('total', 0)
                    console.print(f"  [green]✓ Found {count} matches[/green]")
                elif 'content' in result:
                    lines = len(result['content'].split('\n')) if result['content'] else 0
                    console.print(f"  [green]✓ Read {lines} lines[/green]")
                elif 'path' in result:
                    console.print(f"  [green]✓ Written to {result['path']}[/green]")
                else:
                    console.print(f"  [green]✓ Completed[/green]")
            console.print()  # Add spacing
        else:
            if isinstance(result, dict):
                if result.get("ok") is True:
                    print(f"  ✓ Completed successfully")
                elif result.get("ok") is False:
                    error_msg = result.get('stderr', 'Unknown error')
                    print(f"  ✗ Failed: {error_msg}")
                elif 'files' in result:
                    count = len(result['files']) if isinstance(result['files'], list) else result.get('total', 0)
                    print(f"  ✓ Found {count} files")
                elif 'results' in result:
                    count = len(result['results']) if isinstance(result['results'], list) else result.get('total', 0)
                    print(f"  ✓ Found {count} matches")
                elif 'content' in result:
                    lines = len(result['content'].split('\n')) if result['content'] else 0
                    print(f"  ✓ Read {lines} lines")
                elif 'path' in result:
                    print(f"  ✓ Written to {result['path']}")
                else:
                    print(f"  ✓ Completed")
            print()

    def show_error(self, error_text: str):
        """Show error in a red box"""
        if RICH_AVAILABLE:
            panel = Panel(
                Text(error_text, style="bold red"),
                title="❌ Error",
                border_style="red",
                padding=(0, 1)
            )
            console.print(panel)
            console.print()
        else:
            print(f"❌ Error: {error_text}")

    def show_system_message(self, text: str):
        """Show system message like loop detection"""
        if RICH_AVAILABLE:
            console.print(f"[dim yellow]⚠️ {text}[/dim yellow]")
            console.print()
        else:
            print(f"⚠️ {text}")

    def get_user_input(self) -> str:
        """Get user input with a nice prompt"""
        try:
            if RICH_AVAILABLE:
                return console.input("[bold green]>[/bold green] ").strip()
            else:
                return input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            if RICH_AVAILABLE:
                console.print("\n[dim]Goodbye![/dim]")
            else:
                print("\nGoodbye!")
            return ""
    
    def _get_multiline_input_rich(self) -> str:
        """Simple multi-line input"""
        lines = []
        
        console.print("\n[dim]💡 Multi-line input mode (Enter on empty line to submit)[/dim]")
        console.print()
        
        while True:
            try:
                # Get input with simple prompts
                if not lines:
                    line = input("> ")
                else:
                    line = input("  ")
                
                # Check for submission
                if not line.strip() and lines:
                    break
                
                # Add the line
                lines.append(line)
                
            except (EOFError, KeyboardInterrupt):
                console.print("\n[red]Input cancelled[/red]")
                return ""
        
        result = '\n'.join(lines).strip()
        return result
    
    def _show_responsive_box(self, lines: list):
        """Show the responsive expanding box"""
        max_width = 160  # Wider for better display
        
        # Create top border
        print("╭" + "─" * (max_width - 2) + "╮")
        
        # Show content lines or empty line if no content
        if not lines:
            # Empty box with cursor prompt
            padding = " " * (max_width - 5)  # -5 for "│ > " and "│"
            print(f"│ > {padding}│")
        else:
            # Show all lines with content
            for i, line in enumerate(lines):
                prefix = "> " if i == 0 else "  "
                content = prefix + line
                padding = " " * max(0, max_width - 2 - len(content))
                print(f"│ {content}{padding}│")
        
        # Create bottom border
        print("╰" + "─" * (max_width - 2) + "╯")
        
        # Store box height for clearing
        self._current_box_height = (len(lines) if lines else 1) + 2  # +2 for borders
    
    def _clear_responsive_box(self, num_content_lines: int):
        """Clear the current responsive box"""
        box_height = num_content_lines + 2  # +2 for borders
        for _ in range(box_height):
            print("\033[A\033[K", end="")  # Move up and clear line
    
    def _draw_expanding_box(self, lines: list):
        """Draw the expanding input box"""
        max_width = 120
        
        # Create top border
        console.print("╭" + "─" * (max_width - 2) + "╮")
        
        # Display content lines
        for i, line in enumerate(lines):
            prefix = "> " if i == 0 else "  "
            content_line = prefix + line
            # Pad to full width
            padding = " " * max(0, max_width - 2 - len(content_line))
            console.print(f"│ {content_line}{padding}│")
        
        # Create bottom border
        console.print("╰" + "─" * (max_width - 2) + "╯")
        
        # Store the number of lines for clearing
        self._box_height = len(lines) + 2  # +2 for borders
    
    def _clear_expanding_box(self, num_lines: int):
        """Clear the current expanding box"""
        if hasattr(self, '_box_height'):
            # Move cursor up and clear each line
            for _ in range(self._box_height):
                console.print("\033[A\033[K", end="")  # Move up and clear line
    
    def _get_simple_multiline_input(self) -> str:
        """Simple fallback multiline input"""
        lines = []
        console.print("Enter your text (type 'DONE' on empty line to finish):")
        
        while True:
            try:
                line = input("> " if not lines else "  ")
                if line.strip().upper() == 'DONE' and not lines:
                    continue
                elif line.strip().upper() == 'DONE':
                    break
                elif not line.strip() and lines:
                    # Empty line with existing content
                    choice = input("Submit? (y/n): ").strip().lower()
                    if choice == 'y':
                        break
                    else:
                        continue
                lines.append(line)
            except (EOFError, KeyboardInterrupt):
                break
        
        return '\n'.join(lines).strip()
    
    def _show_final_input_box(self, content: str):
        """Show the final formatted input box"""
        lines = content.split('\n')
        max_width = 120
        
        # Create top border
        console.print("╭" + "─" * (max_width - 2) + "╮")
        
        # Display content lines
        for i, line in enumerate(lines):
            prefix = "> " if i == 0 else "  "
            content_line = prefix + line
            # Pad to full width
            padding = " " * max(0, max_width - 2 - len(content_line))
            console.print(f"│ {content_line}{padding}│")
        
        # Create bottom border
        console.print("╰" + "─" * (max_width - 2) + "╯")
    
    def _get_multiline_input_basic(self) -> str:
        """Basic multi-line input fallback"""
        lines = []
        print("Enter your prompt (type 'END' on a new line to finish):")
        
        while True:
            try:
                line = input("> " if not lines else "  ")
                if line.strip().upper() == 'END':
                    break
                lines.append(line)
            except (EOFError, KeyboardInterrupt):
                break
        
        return '\n'.join(lines).strip()
    

    def show_code(self, code: str, language: str = "python"):
        """Show code with syntax highlighting"""
        if RICH_AVAILABLE:
            syntax = Syntax(code, language, theme="monokai", line_numbers=True)
            console.print(syntax)
        else:
            print(f"Code ({language}):")
            print("-" * 20)
            for i, line in enumerate(code.split('\n'), 1):
                print(f"{i:3}: {line}")
            print("-" * 20)

    def clear_screen(self):
        """Clear the screen"""
        console.clear()

    def show_role_selection(self, roles_info: Dict[int, Tuple]) -> int:
        """Show role selection menu and return selected role number"""
        if RICH_AVAILABLE:
            # Create role selection table
            table = Table(show_header=True, header_style="bold cyan")
            table.add_column("Option", style="bold green", justify="center", width=8)
            table.add_column("Role", style="bold blue", width=25)
            table.add_column("Description", style="white", width=50)
            
            for option_num, (role_enum, role_name, description) in roles_info.items():
                table.add_row(str(option_num), role_name, description)
            
            # Show role table
            table_panel = Panel(
                Align.center(table),
                title="🎯 Available ZenoAi Specialization Modes",
                border_style="blue",
                padding=(1, 2)
            )
            console.print(table_panel)
            
            # Get user selection
            while True:
                try:
                    choice = console.input("\n[bold green]Choose your role (1-10):[/bold green] ").strip()
                    choice_num = int(choice)
                    if choice_num in roles_info:
                        selected_role = roles_info[choice_num]
                        
                        # Show selection confirmation
                        confirm_panel = Panel(
                            Text(f"✅ ZenoAi is now in {selected_role[1]} mode!\n\n{selected_role[2]}", 
                                 style="bold green", justify="center"),
                            title="⚡ Role Activated ⚡",
                            border_style="green",
                            padding=(1, 2)
                        )
                        console.print(confirm_panel)
                        console.print()
                        return choice_num
                    else:
                        console.print(f"[red]Invalid choice. Please select 1-{len(roles_info)}[/red]")
                except ValueError:
                    console.print("[red]Please enter a valid number[/red]")
                except (EOFError, KeyboardInterrupt):
                    console.print("\n[dim]Defaulting to General Developer mode...[/dim]")
                    return 1  # Default to general mode
        else:
            # Fallback for non-rich environments
            print("=" * 60)
            print("🎯 ZenoAi Role Selection")
            print("=" * 60)
            print("Choose your specialization mode:")
            print()
            print("Available Roles:")
            print("-" * 60)
            
            for option_num, (role_enum, role_name, description) in roles_info.items():
                print(f"{option_num}. {role_name}")
                print(f"   {description}")
                print()
            
            while True:
                try:
                    choice = input("Choose your role (1-10): ").strip()
                    choice_num = int(choice)
                    if choice_num in roles_info:
                        selected_role = roles_info[choice_num]
                        print(f"\n✅ ZenoAi is now in {selected_role[1]} mode!")
                        print(f"{selected_role[2]}")
                        print("=" * 60)
                        print()
                        return choice_num
                    else:
                        print(f"Invalid choice. Please select 1-{len(roles_info)}")
                except ValueError:
                    print("Please enter a valid number")
                except (EOFError, KeyboardInterrupt):
                    print("\nDefaulting to General Developer mode...")
                    return 1  # Default to general mode