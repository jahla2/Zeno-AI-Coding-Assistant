import subprocess, shlex, re, signal
from dataclasses import dataclass

# Allow-list common safe developer commands. Expand as needed.
ALLOW_CMDS = {
    # Python & Package Management
    "python", "python3", "pip", "pip3", "pipenv", "poetry", "conda", "venv",
    
    # File & Directory Operations
    "dir", "ls", "cat", "type", "echo", "pwd", "cd", "tree", "find", "locate",
    "grep", "findstr", "rg", "head", "tail", "wc", "sort", "uniq", "which", "where",
    "touch", "mkdir", "cp", "copy", "mv", "move", "ln", "chmod", "chown",
    
    # Git & Version Control
    "git", "svn", "hg", "bzr",
    
    # Build Tools & Frameworks
    "node", "npm", "npx", "yarn", "pnpm", "ng", "vue", "react", "next",
    "dotnet", "nuget", "msbuild", "mvn", "gradle", "ant", "sbt",
    "make", "cmake", "autoconf", "automake", "ninja",
    "cargo", "rustc", "go", "gofmt", "composer", "php",
    
    # Testing & Quality
    "pytest", "jest", "mocha", "karma", "cypress", "selenium",
    "eslint", "tslint", "stylelint", "prettier", "black", "flake8",
    "phpunit", "rspec", "minitest",
    
    # Database & Tools
    "mysql", "psql", "sqlite3", "mongo", "redis-cli",
    
    # System & Process
    "ps", "top", "htop", "kill", "killall", "jobs", "nohup", "screen", "tmux",
    "curl", "wget", "ping", "telnet", "ssh", "scp", "rsync",
    
    # Text Processing
    "awk", "sed", "cut", "tr", "column", "paste", "diff", "patch",
    
    # Compression
    "tar", "gzip", "gunzip", "zip", "unzip", "7z",
    
    # Development Servers
    "serve", "http-server", "live-server", "nodemon", "uvicorn", "gunicorn",
    
    # Container & Cloud
    "docker", "docker-compose", "kubectl", "helm", "terraform", "aws", "gcloud", "az"
}

DENY_PATTERNS = [
    r"rm\s+-rf\s+/",
    r"shutdown",
    r"mkfs",
    r":\(\)\s*{\s*:.*",
    r"curl\s+.*\|\s*sh",
    r"wget\s+.*\|\s*sh"
]

@dataclass
class ShellResult:
    ok: bool
    code: int
    stdout: str
    stderr: str

def is_destructive(cmd: str) -> bool:
    if "sudo" in cmd: 
        return True
    for pat in DENY_PATTERNS:
        if re.search(pat, cmd):
            return True
    # crude heuristic: direct redirection write operations
    if " > " in cmd or " >> " in cmd:
        return True
    return False

def run(cmd: str, cwd: str, timeout_s: int = 20, dry_run: bool = False) -> ShellResult:
    exe = shlex.split(cmd)[0]
    if exe not in ALLOW_CMDS:
        return ShellResult(False, 1, "", f"Command '{exe}' not allowed by policy")
    if is_destructive(cmd):
        return ShellResult(False, 1, "", "Destructive or risky command blocked by policy")
    if dry_run:
        return ShellResult(True, 0, f"(dry-run) {cmd}", "")

    proc = subprocess.Popen(cmd, cwd=cwd, shell=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)
    try:
        out, err = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        proc.send_signal(signal.SIGINT)
        return ShellResult(False, 124, "", "Timeout")
    return ShellResult(proc.returncode==0, proc.returncode, out[:100_000], err[:20_000])
