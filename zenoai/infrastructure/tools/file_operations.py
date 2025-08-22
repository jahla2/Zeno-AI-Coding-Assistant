from pathlib import Path
import os

ROOT = (Path.cwd() / "workspace").resolve()
ROOT.mkdir(parents=True, exist_ok=True)

def _resolve_path(path: str) -> Path:
    """
    Resolve path - handle both workspace-relative and absolute Windows paths
    """
    path_obj = Path(path)
    
    # If it's an absolute path (Windows or Unix)
    if path_obj.is_absolute():
        # Allow access to absolute paths for development
        return path_obj.resolve()
    else:
        # Relative path - use workspace jail
        p = (ROOT / path).resolve()
        if ROOT not in p.parents and p != ROOT:
            raise PermissionError("Relative path escapes workspace jail")
        return p

def read_file(path: str, max_bytes: int = 200_000) -> str:
    """Read file from workspace or absolute path"""
    p = _resolve_path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return p.read_text(encoding="utf-8")[:max_bytes]

def write_file(path: str, content: str, allow_overwrite: bool = False) -> str:
    """Write file to workspace or absolute path"""
    p = _resolve_path(path)
    if p.exists() and not allow_overwrite:
        raise FileExistsError("Refusing to overwrite existing file without allow_overwrite=true")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return str(p)
