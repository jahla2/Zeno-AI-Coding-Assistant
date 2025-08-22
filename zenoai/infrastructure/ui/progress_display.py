"""
Progress tracking for LLM requests with token count and timing
"""

import time
import threading
from typing import Optional

try:
    from rich.console import Console
    from rich.live import Live
    from rich.text import Text
    from rich.panel import Panel
    RICH_AVAILABLE = True
    console = Console()
except ImportError:
    RICH_AVAILABLE = False
    console = None

class LLMProgressTracker:
    def __init__(self, ui):
        self.ui = ui
        self.start_time = None
        self.is_active = False
        self.live_display = None
        self.current_status = "Thinking..."
        self.elapsed_time = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.estimated_output = 0
        self.update_thread = None
        
    def start_progress(self, input_tokens: int, estimated_output: int):
        """Start progress tracking"""
        self.start_time = time.time()
        self.is_active = True
        self.input_tokens = input_tokens
        self.estimated_output = estimated_output
        self.output_tokens = 0
        self.elapsed_time = 0
        
        if RICH_AVAILABLE:
            self._start_live_display()
        else:
            self._start_simple_display()
    
    def stop_progress(self, elapsed_time: float, actual_input: int, actual_output: int):
        """Stop progress tracking with final stats"""
        self.is_active = False
        self.elapsed_time = elapsed_time
        self.input_tokens = actual_input
        self.output_tokens = actual_output
        
        if self.live_display:
            self.live_display.stop()
            
        if self.update_thread:
            self.update_thread.join(timeout=0.5)
            
        # Show final result
        self._show_completion_stats()
    
    def _start_live_display(self):
        """Start rich live display"""
        def update_display():
            with Live(console=console, refresh_per_second=2, transient=True) as live:
                self.live_display = live
                while self.is_active:
                    self.elapsed_time = time.time() - self.start_time
                    display = self._create_progress_display()
                    live.update(display)
                    time.sleep(0.5)
        
        self.update_thread = threading.Thread(target=update_display, daemon=True)
        self.update_thread.start()
    
    def _start_simple_display(self):
        """Start simple text display"""
        def update_display():
            while self.is_active:
                self.elapsed_time = time.time() - self.start_time
                print(f"\r✶ Thinking… ({self.elapsed_time:.1f}s · {self.input_tokens}+ tokens)", end="", flush=True)
                time.sleep(0.5)
        
        self.update_thread = threading.Thread(target=update_display, daemon=True)
        self.update_thread.start()
    
    def _create_progress_display(self):
        """Create rich progress display"""
        # Format elapsed time
        if self.elapsed_time < 60:
            time_str = f"{self.elapsed_time:.1f}s"
        else:
            minutes = int(self.elapsed_time // 60)
            seconds = self.elapsed_time % 60
            time_str = f"{minutes}m {seconds:.1f}s"
        
        # Format token info
        if self.output_tokens > 0:
            token_str = f"{self.input_tokens} input + {self.output_tokens} output = {self.input_tokens + self.output_tokens} total tokens"
        else:
            estimated_total = self.input_tokens + self.estimated_output
            token_str = f"{self.input_tokens} input + up to {self.estimated_output} output ≈ {estimated_total} tokens"
        
        # Create animated thinking indicator
        dots = "." * (int(self.elapsed_time * 2) % 4)
        thinking_text = f"✶ Thinking{dots:<3}"
        
        # Build the display text
        display_text = f"{thinking_text} ({time_str} · {token_str})"
        
        if RICH_AVAILABLE:
            # Create a panel for rich display
            text = Text(display_text, style="blue")
            panel = Panel(
                text,
                title="🧠 LLM Processing",
                border_style="blue",
                padding=(0, 1)
            )
            return panel
        else:
            return display_text
    
    def _show_completion_stats(self):
        """Show final completion statistics"""
        total_tokens = self.input_tokens + self.output_tokens
        
        if self.elapsed_time < 60:
            time_str = f"{self.elapsed_time:.1f}s"
        else:
            minutes = int(self.elapsed_time // 60)
            seconds = self.elapsed_time % 60
            time_str = f"{minutes}m {seconds:.1f}s"
        
        stats_message = f"✅ Completed in {time_str} · {total_tokens} tokens ({self.input_tokens} in + {self.output_tokens} out)"
        
        if RICH_AVAILABLE:
            console.print(f"[dim green]{stats_message}[/dim green]")
        else:
            print(f"\n{stats_message}")

def create_progress_callback(tracker: LLMProgressTracker):
    """Create a progress callback function for the LLM client"""
    
    def progress_callback(status: str, elapsed_time: float, input_tokens: int, output_tokens: int):
        if status == "starting":
            tracker.start_progress(input_tokens, output_tokens)  # output_tokens is actually estimated_output here
        elif status == "completed":
            tracker.stop_progress(elapsed_time, input_tokens, output_tokens)
    
    return progress_callback

# Usage example
if __name__ == "__main__":
    # Mock UI for testing
    class MockUI:
        pass
    
    # Test the progress tracker
    tracker = LLMProgressTracker(MockUI())
    
    # Simulate LLM request
    tracker.start_progress(input_tokens=250, estimated_output=500)
    
    # Simulate processing time
    import time
    time.sleep(3)
    
    # Simulate completion
    tracker.stop_progress(elapsed_time=3.2, actual_input=250, actual_output=324)