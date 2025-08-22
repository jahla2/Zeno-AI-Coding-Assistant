"""
Persistent Memory System for ZenoAI

Implements both short-term context memory and long-term episodic memory
for maintaining context across sessions and enabling intelligent recall.
"""

import json
import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import uuid

# Memory configuration
MEMORY_DIR = Path("workspace/.zenoai_memory")
EPISODES_FILE = MEMORY_DIR / "episodes.jsonl"
SESSION_FILE = MEMORY_DIR / "current_session.json"
MAX_SESSION_LENGTH = 50  # Max interactions per session
MAX_EPISODES_TO_KEEP = 1000  # Total episodes to maintain
EPISODE_SUMMARY_MAX_LENGTH = 200  # Max length for episode summaries

@dataclass
class Interaction:
    """Single interaction within a session"""
    timestamp: float
    user_input: str
    assistant_response: str
    tools_used: List[str]
    success: bool
    artifacts_touched: List[str]  # Files, directories, etc.
    importance: float

@dataclass
class Episode:
    """Complete task episode with summary"""
    id: str
    start_time: float
    end_time: float
    goal: str  # Original user request
    steps: List[str]  # High-level steps taken
    artifacts_touched: List[str]  # All files/paths touched
    summary: str  # 1-3 sentence summary
    success: bool
    interactions_count: int
    tools_used: List[str]
    keywords: List[str]  # For retrieval

class PersistentMemoryManager:
    """Manages both short-term and long-term memory"""
    
    def __init__(self):
        self.current_session: List[Interaction] = []
        self.current_episode_start: Optional[float] = None
        self.current_goal: Optional[str] = None
        
        # Ensure memory directory exists
        MEMORY_DIR.mkdir(exist_ok=True)
        
        # Load current session if exists
        self._load_current_session()
    
    def start_new_task(self, user_input: str):
        """Start tracking a new task/episode"""
        # Save previous episode if one exists
        if self.current_episode_start is not None:
            self._save_current_episode_if_substantial()
        
        # Start new episode
        self.current_episode_start = time.time()
        self.current_goal = user_input
        self.current_session = []
        
        # Save session state
        self._save_current_session()
    
    def add_interaction(self, user_input: str, assistant_response: str, 
                       tools_used: List[str] = None, artifacts_touched: List[str] = None,
                       success: bool = True):
        """Add an interaction to current session"""
        interaction = Interaction(
            timestamp=time.time(),
            user_input=user_input[:500],  # Truncate for storage
            assistant_response=assistant_response[:1000],
            tools_used=tools_used or [],
            success=success,
            artifacts_touched=artifacts_touched or [],
            importance=self._calculate_importance(user_input, assistant_response, tools_used)
        )
        
        self.current_session.append(interaction)
        
        # Limit session length
        if len(self.current_session) > MAX_SESSION_LENGTH:
            self.current_session = self.current_session[-MAX_SESSION_LENGTH:]
        
        # Save session state
        self._save_current_session()
    
    def get_short_term_context(self, max_interactions: int = 5) -> str:
        """Get recent interactions from current session"""
        if not self.current_session:
            return ""
        
        recent = self.current_session[-max_interactions:]
        context = "## Recent Session Context\n"
        
        for interaction in recent:
            context += f"User: {interaction.user_input}\n"
            context += f"Assistant: {interaction.assistant_response[:200]}...\n"
            if interaction.tools_used:
                context += f"Tools: {', '.join(interaction.tools_used)}\n"
            context += "\n"
        
        return context
    
    def recall_relevant_episodes(self, current_request: str, max_episodes: int = 3) -> List[Episode]:
        """Find relevant past episodes based on current request"""
        if not EPISODES_FILE.exists():
            return []
        
        # Extract keywords from current request
        current_keywords = self._extract_keywords(current_request)
        
        episodes = []
        try:
            with open(EPISODES_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        episode_data = json.loads(line)
                        episode = Episode(**episode_data)
                        episodes.append(episode)
        except:
            return []
        
        # Score episodes by relevance
        scored_episodes = []
        for episode in episodes:
            relevance_score = self._calculate_relevance(current_keywords, episode)
            if relevance_score > 0.3:  # Minimum relevance threshold
                scored_episodes.append((episode, relevance_score))
        
        # Sort by relevance and return top episodes
        scored_episodes.sort(key=lambda x: x[1], reverse=True)
        return [episode for episode, score in scored_episodes[:max_episodes]]
    
    def get_long_term_context(self, current_request: str) -> str:
        """Get relevant long-term context for current request"""
        relevant_episodes = self.recall_relevant_episodes(current_request, max_episodes=3)
        
        if not relevant_episodes:
            return ""
        
        context = "## Relevant Past Experience\n"
        for i, episode in enumerate(relevant_episodes, 1):
            time_ago = datetime.fromtimestamp(episode.end_time).strftime("%Y-%m-%d")
            context += f"**Episode {i}** ({time_ago}):\n"
            context += f"Goal: {episode.goal}\n"
            context += f"Summary: {episode.summary}\n"
            if episode.artifacts_touched:
                context += f"Files: {', '.join(episode.artifacts_touched[:3])}\n"
            context += "\n"
        
        return context
    
    def complete_current_episode(self, success: bool = True):
        """Mark current episode as complete and save it"""
        if self.current_episode_start is None:
            return
        
        self._save_current_episode(success)
        
        # Reset current episode tracking
        self.current_episode_start = None
        self.current_goal = None
        self.current_session = []
        self._save_current_session()
    
    def _save_current_episode(self, success: bool = True):
        """Save current episode to long-term storage"""
        if not self.current_session or not self.current_goal:
            return
        
        # Extract episode data
        all_tools = []
        all_artifacts = []
        steps = []
        
        for interaction in self.current_session:
            all_tools.extend(interaction.tools_used)
            all_artifacts.extend(interaction.artifacts_touched)
            if interaction.tools_used:
                step = f"Used {', '.join(set(interaction.tools_used))}"
                if step not in steps:
                    steps.append(step)
        
        # Generate summary
        summary = self._generate_episode_summary()
        
        # Create episode
        episode = Episode(
            id=str(uuid.uuid4()),
            start_time=self.current_episode_start,
            end_time=time.time(),
            goal=self.current_goal,
            steps=steps[:10],  # Limit steps
            artifacts_touched=list(set(all_artifacts))[:20],  # Limit artifacts
            summary=summary,
            success=success,
            interactions_count=len(self.current_session),
            tools_used=list(set(all_tools)),
            keywords=self._extract_keywords(self.current_goal + " " + summary)
        )
        
        # Save to episodes file
        EPISODES_FILE.parent.mkdir(exist_ok=True)
        with open(EPISODES_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(episode)) + "\n")
        
        # Cleanup old episodes if needed
        self._cleanup_old_episodes()
    
    def _save_current_episode_if_substantial(self):
        """Save episode only if it was substantial (multiple interactions or tool use)"""
        if (len(self.current_session) >= 2 or 
            any(interaction.tools_used for interaction in self.current_session)):
            self._save_current_episode()
    
    def _generate_episode_summary(self) -> str:
        """Generate a 1-3 sentence summary of the current episode"""
        if not self.current_session:
            return "No significant activity."
        
        # Count tool usage
        all_tools = []
        for interaction in self.current_session:
            all_tools.extend(interaction.tools_used)
        
        tool_counts = {}
        for tool in all_tools:
            tool_counts[tool] = tool_counts.get(tool, 0) + 1
        
        # Determine primary activity
        if not all_tools:
            return f"Discussed {self.current_goal[:100]}."
        
        most_used_tool = max(tool_counts.items(), key=lambda x: x[1])[0]
        
        # Generate contextual summary
        if most_used_tool == "fs_read":
            return f"Analyzed files to understand {self.current_goal[:50]}. Read {tool_counts['fs_read']} files."
        elif most_used_tool == "shell_run":
            return f"Executed commands for {self.current_goal[:50]}. Ran {tool_counts['shell_run']} commands."
        elif most_used_tool == "grep_search":
            return f"Searched codebase for {self.current_goal[:50]}. Performed {tool_counts['grep_search']} searches."
        elif most_used_tool == "fs_write":
            return f"Created/modified files for {self.current_goal[:50]}. Wrote {tool_counts['fs_write']} files."
        else:
            return f"Used {most_used_tool} to work on {self.current_goal[:50]}."
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text for retrieval"""
        import re
        
        # Clean and tokenize
        text = text.lower()
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text)
        
        # Filter out common words
        stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'man', 'end', 'few', 'got', 'let', 'put', 'say', 'she', 'too', 'use'}
        
        keywords = [word for word in words if word not in stop_words]
        
        # Return unique keywords, limited count
        return list(set(keywords))[:20]
    
    def _calculate_relevance(self, current_keywords: List[str], episode: Episode) -> float:
        """Calculate relevance score between current request and past episode"""
        if not current_keywords or not episode.keywords:
            return 0.0
        
        # Keyword overlap
        common_keywords = set(current_keywords) & set(episode.keywords)
        keyword_score = len(common_keywords) / len(set(current_keywords) | set(episode.keywords))
        
        # Recency bonus (episodes from last 30 days get bonus)
        days_ago = (time.time() - episode.end_time) / (24 * 3600)
        recency_score = max(0, 1 - (days_ago / 30)) * 0.2
        
        # Success bonus
        success_score = 0.1 if episode.success else 0
        
        return keyword_score + recency_score + success_score
    
    def _calculate_importance(self, user_input: str, assistant_response: str, tools_used: List[str]) -> float:
        """Calculate importance score for an interaction"""
        importance = 0.5  # Base importance
        
        # Tool usage increases importance
        if tools_used:
            importance += 0.2 * len(set(tools_used))
        
        # Code-related keywords increase importance
        code_keywords = ["debug", "fix", "implement", "refactor", "test", "error", "bug", "create", "write", "read"]
        if any(keyword in user_input.lower() for keyword in code_keywords):
            importance += 0.3
        
        # Longer responses indicate more work done
        if len(assistant_response) > 500:
            importance += 0.2
        
        return min(importance, 1.0)
    
    def _load_current_session(self):
        """Load current session from disk if it exists"""
        if SESSION_FILE.exists():
            try:
                with open(SESSION_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.current_episode_start = data.get("episode_start")
                    self.current_goal = data.get("goal")
                    
                    # Load interactions
                    interaction_data = data.get("interactions", [])
                    self.current_session = [
                        Interaction(**interaction) for interaction in interaction_data
                    ]
            except:
                # If loading fails, start fresh
                self.current_session = []
    
    def _save_current_session(self):
        """Save current session to disk"""
        data = {
            "episode_start": self.current_episode_start,
            "goal": self.current_goal,
            "interactions": [asdict(interaction) for interaction in self.current_session]
        }
        
        with open(SESSION_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    
    def _cleanup_old_episodes(self):
        """Remove old episodes if we exceed the maximum count"""
        if not EPISODES_FILE.exists():
            return
        
        episodes = []
        try:
            with open(EPISODES_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        episodes.append(json.loads(line))
        except:
            return
        
        if len(episodes) <= MAX_EPISODES_TO_KEEP:
            return
        
        # Sort by end time and keep the most recent
        episodes.sort(key=lambda x: x["end_time"], reverse=True)
        episodes_to_keep = episodes[:MAX_EPISODES_TO_KEEP]
        
        # Rewrite the file with only the episodes to keep
        with open(EPISODES_FILE, "w", encoding="utf-8") as f:
            for episode in episodes_to_keep:
                f.write(json.dumps(episode) + "\n")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get memory system statistics"""
        stats = {
            "current_session_length": len(self.current_session),
            "total_episodes": 0,
            "successful_episodes": 0,
            "total_interactions": 0,
            "most_used_tools": {},
            "memory_size_mb": 0
        }
        
        if EPISODES_FILE.exists():
            try:
                total_size = EPISODES_FILE.stat().st_size
                stats["memory_size_mb"] = total_size / (1024 * 1024)
                
                with open(EPISODES_FILE, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            episode = json.loads(line)
                            stats["total_episodes"] += 1
                            if episode.get("success", False):
                                stats["successful_episodes"] += 1
                            stats["total_interactions"] += episode.get("interactions_count", 0)
                            
                            for tool in episode.get("tools_used", []):
                                stats["most_used_tools"][tool] = stats["most_used_tools"].get(tool, 0) + 1
            except:
                pass
        
        return stats

# Global instance for easy access
memory_manager = PersistentMemoryManager()

# Backward compatibility functions
def save_interaction(user_input: str, assistant_response: str, tools_used: List[str] = None) -> None:
    """Backward compatible function for saving interactions"""
    memory_manager.add_interaction(user_input, assistant_response, tools_used)

def get_recent_context(max_interactions: int = 5) -> str:
    """Backward compatible function for getting recent context"""
    return memory_manager.get_short_term_context(max_interactions)