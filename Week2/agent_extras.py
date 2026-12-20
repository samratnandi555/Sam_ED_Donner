"""Optional, human-approved tools for a mounted Google Drive and Windows."""
import os
import subprocess
from pathlib import Path

DRIVE_ROOT = Path(r"G:\My Drive").resolve()
TEXT_SUFFIXES = {".txt", ".md", ".csv", ".json"}
APP_COMMANDS = {"notepad": ["notepad.exe"], "calculator": ["calc.exe"], "explorer": ["explorer.exe"]}

def approve(prompt):
    return input(f"\n{prompt}\nType YES to approve: ").strip().upper() == "YES"

def drive_path(relative):
    path = (DRIVE_ROOT / relative).resolve()
    if not path.is_relative_to(DRIVE_ROOT):
        raise ValueError("Path must remain in My Drive")
    return path

def drive_search(name):
    if not approve(f"Search My Drive for {name!r}?"): return "Denied"
    matches = []
    for folder, _, files in os.walk(DRIVE_ROOT, followlinks=False):
        matches.extend(str(Path(folder, f).relative_to(DRIVE_ROOT)) for f in files if name.casefold() in f.casefold())
        if len(matches) >= 20: break
    print("Matches:", repr(matches[:20]))
    return matches[:20] if approve("Send these filenames to Colab via ngrok?") else "Declined"

def drive_read(path):
    p = drive_path(path)
    if p.suffix.lower() not in TEXT_SUFFIXES or not p.is_file(): raise ValueError("Existing text files only")
    if p.stat().st_size > 10000: raise ValueError("File exceeds 10 KB")
    if not approve(f"Read {path!r} from My Drive?"): return "Denied"
    content = p.read_text(encoding="utf-8")
    print("File contents:", repr(content))
    return content if approve("Send this text to Colab via ngrok?") else "Declined"
def drive_write(path, text):
    p = drive_path(path)
    if p.suffix.lower() not in TEXT_SUFFIXES or not p.is_file(): raise ValueError("Existing text files only")
    if p.stat().st_size > 10000 or len(text.encode("utf-8")) > 10000: raise ValueError("Limit is 10 KB")
    if not approve(f"Preview {path!r} for editing?"): return "Denied"
    current = p.read_text(encoding="utf-8"); print("Current:", repr(current))
    print("Proposed:", repr(text))
    if not approve(f"Replace {path!r} with the proposed text?"): return "Denied"
    if p.read_text(encoding="utf-8") != current: return "File changed; not updated"
    p.write_text(text, encoding="utf-8")
    return "Updated"
def open_app(name):
    if name not in APP_COMMANDS: return "Unknown app. Choose notepad, calculator, or explorer."
    if not approve(f"Open {name!r} on this computer?"): return "Denied"
    subprocess.Popen(APP_COMMANDS[name])
    return f"Opened {name}"

def notepad_draft(text):
    from uuid import uuid4
    if len(text.encode("utf-8")) > 10000: raise ValueError("Draft exceeds 10 KB")
    folder = (Path(__file__).resolve().parent / "agent_drafts").resolve()
    if not folder.is_relative_to(Path(__file__).resolve().parent): raise ValueError("Invalid draft folder")
    path = folder / f"draft-{uuid4().hex[:12]}.txt"
    print("Draft:", repr(text))
    if not approve(f"Create {path} and open it in Notepad?"): return "Denied"
    folder.mkdir(exist_ok=True)
    with path.open("x", encoding="utf-8") as f: f.write(text)
    subprocess.Popen(["notepad.exe", str(path)])
    return f"Created and opened {path.name} in agent_drafts; use this filename to read it."
def notepad_read_draft(name):
    folder = (Path(__file__).resolve().parent / "agent_drafts").resolve()
    if not folder.is_relative_to(Path(__file__).resolve().parent): raise ValueError("Invalid draft folder")
    if Path(name).name != name or not name.startswith("draft-") or not name.endswith(".txt"): raise ValueError("Use a draft filename")
    p = (folder / name).resolve()
    if p.parent != folder or not p.is_file(): raise ValueError("Draft not found")
    if p.stat().st_size > 10000: raise ValueError("Draft exceeds 10 KB")
    if not approve(f"Read {name!r}?"): return "Denied"
    content = p.read_text(encoding="utf-8")
    print("Draft:", repr(content))
    return content if approve("Send this draft to Colab via ngrok?") else "Declined"
