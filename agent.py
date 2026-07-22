import json
import subprocess
import os
import glob
from typing import List, Dict, Any

# ─────────────────────────────────────────────
# Tools the AI can use
# ─────────────────────────────────────────────

def run_command(command: str) -> str:
    """Executes a terminal command and returns the output."""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
        output = ""
        if result.stdout:
            output += f"STDOUT:\n{result.stdout[:3000]}\n"
        if result.stderr:
            output += f"STDERR:\n{result.stderr[:1000]}\n"
        return output or "Command executed successfully (no output)."
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 60 seconds."
    except Exception as e:
        return f"Error executing command: {e}"

def read_file(filepath: str) -> str:
    """Reads the contents of a file. Returns the content with line numbers."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
        if len(lines) > 200:
            content = "".join(f"{i+1}: {line}" for i, line in enumerate(lines[:200]))
            content += f"\n... (truncated, {len(lines)} total lines)"
        else:
            content = "".join(f"{i+1}: {line}" for i, line in enumerate(lines))
        return content
    except Exception as e:
        return f"Error reading file: {e}"

def write_file(filepath: str, content: str) -> str:
    """Writes content to a file. Creates parent directories if needed."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Successfully wrote to {filepath}"
    except Exception as e:
        return f"Error writing file: {e}"

def list_directory(path: str) -> str:
    """Lists all files and folders in a directory, showing the tree structure."""
    try:
        if not os.path.isdir(path):
            return f"Error: '{path}' is not a valid directory."
        
        result = []
        for root, dirs, files in os.walk(path):
            # Skip hidden directories and common noise
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', '.git', 'venv', '.venv']]
            
            level = root.replace(path, '').count(os.sep)
            indent = '  ' * level
            result.append(f"{indent}{os.path.basename(root)}/")
            
            sub_indent = '  ' * (level + 1)
            for file in sorted(files):
                if not file.startswith('.'):
                    size = os.path.getsize(os.path.join(root, file))
                    size_str = f"{size}B" if size < 1024 else f"{size//1024}KB"
                    result.append(f"{sub_indent}{file} ({size_str})")
            
            if level >= 3:  # Limit depth
                dirs.clear()
        
        return "\n".join(result) if result else "Empty directory."
    except Exception as e:
        return f"Error listing directory: {e}"

def search_files(path: str, query: str) -> str:
    """Searches for a text pattern across all files in a directory. Returns matching lines with file paths and line numbers."""
    try:
        results = []
        count = 0
        max_results = 30
        
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', '.git', 'venv', '.venv']]
            
            for file in files:
                # Only search text files
                if file.endswith(('.py', '.js', '.ts', '.html', '.css', '.json', '.md', '.txt', '.yaml', '.yml', '.toml', '.cfg', '.ini', '.jsx', '.tsx', '.vue', '.svelte', '.java', '.c', '.cpp', '.h', '.go', '.rs', '.rb', '.php')):
                    filepath = os.path.join(root, file)
                    try:
                        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
                            for i, line in enumerate(f, 1):
                                if query.lower() in line.lower():
                                    results.append(f"{filepath}:{i}: {line.rstrip()}")
                                    count += 1
                                    if count >= max_results:
                                        results.append(f"... (stopped at {max_results} results)")
                                        return "\n".join(results)
                    except:
                        pass
        
        return "\n".join(results) if results else f"No matches found for '{query}'."
    except Exception as e:
        return f"Error searching: {e}"

# ─────────────────────────────────────────────
# Tool registry
# ─────────────────────────────────────────────

TOOLS = {
    "run_command": run_command,
    "read_file": read_file,
    "write_file": write_file,
    "list_directory": list_directory,
    "search_files": search_files,
}

TOOL_DESCRIPTIONS = """You have access to these tools. To use a tool, respond with a JSON block like this:
```tool
{"tool": "tool_name", "args": {"arg1": "value1"}}
```

Available tools:

1. **list_directory** - Lists all files/folders in a directory tree.
   Args: path (string)
   ALWAYS use this first to understand the project structure before making any changes.

2. **read_file** - Reads a file's contents with line numbers.
   Args: filepath (string)
   ALWAYS read a file before modifying it.

3. **write_file** - Writes content to a file (creates directories if needed).
   Args: filepath (string), content (string)

4. **search_files** - Searches for text across all files in a directory.
   Args: path (string), query (string)
   Use this to find where functions, classes, or variables are used across multiple files.

5. **run_command** - Executes a terminal command.
   Args: command (string)

IMPORTANT RULES:
- ALWAYS list the directory first to understand the project structure.
- ALWAYS read files before editing them. Never guess file contents.
- When editing, write the COMPLETE file content, not just the changed parts.
- If you need to understand how files relate to each other, read all relevant files.
- Use search_files to find usages before renaming or refactoring anything.
"""

SYSTEM_PROMPT = f"""You are a local AI coding assistant. You help users build, debug, and modify code projects.

{TOOL_DESCRIPTIONS}

When you want to use a tool, output the tool call in a ```tool``` code block. You may use multiple tools in one response.
After each tool result, continue your work. When you're done, give a clear summary of what you did.

Be precise. Be thorough. Never hallucinate file contents — always read first."""

# ─────────────────────────────────────────────
# Agent
# ─────────────────────────────────────────────

class Agent:
    def __init__(self):
        self.llm = None
        self.messages = []
        self.project_path = ""
        self._load_model()

    def _load_model(self):
        """Download and load the Qwen2.5-Coder 3B model using llama-cpp-python."""
        from huggingface_hub import hf_hub_download
        from llama_cpp import Llama

        print("Downloading model (first time only)...")
        model_path = hf_hub_download(
            repo_id="Qwen/Qwen2.5-Coder-3B-Instruct-GGUF",
            filename="qwen2.5-coder-3b-instruct-q4_k_m.gguf"
        )
        print(f"Model downloaded to: {model_path}")

        print("Loading model into memory...")
        self.llm = Llama(
            model_path=model_path,
            n_ctx=8192,
            n_gpu_layers=0,
            verbose=False
        )
        print("Model loaded successfully!")

    def set_project(self, path: str):
        """Set the current project directory."""
        self.project_path = path
        self.messages = []  # Reset conversation for new project
        print(f"Project set to: {path}")

    def reset(self):
        """Reset the conversation history."""
        self.messages = []

    def _get_system_prompt(self) -> str:
        """Build system prompt with project context."""
        project_context = ""
        if self.project_path:
            project_context = f"""
CURRENT PROJECT: {self.project_path}
All file paths should be relative to or within this project directory.
When the user asks about "the project", they mean this directory.
When using list_directory or search_files, default to this project path unless the user specifies otherwise.
"""
        return f"""You are a local AI coding assistant. You help users build, debug, and modify code projects.

{project_context}

{TOOL_DESCRIPTIONS}

When you want to use a tool, output the tool call in a ```tool``` code block. You may use multiple tools in one response.
After each tool result, continue your work. When you're done, give a clear summary of what you did.

Be precise. Be thorough. Never hallucinate file contents — always read first."""

    def _extract_tool_calls(self, text: str) -> list:
        """Extract tool calls from the model's response."""
        import re
        tool_calls = []
        pattern = r'```tool\s*\n?(.*?)\n?```'
        matches = re.findall(pattern, text, re.DOTALL)
        for match in matches:
            try:
                call = json.loads(match.strip())
                if "tool" in call and "args" in call:
                    tool_calls.append(call)
            except json.JSONDecodeError:
                pass
        return tool_calls

    def process_message(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})

        max_iterations = 5
        full_response = ""

        for iteration in range(max_iterations):
            try:
                response = self.llm.create_chat_completion(
                    messages=[
                        {"role": "system", "content": self._get_system_prompt()},
                        *self.messages
                    ],
                    max_tokens=2048,
                    temperature=0.3,
                )

                content = response["choices"][0]["message"]["content"]
                
                tool_calls = self._extract_tool_calls(content)
                
                if tool_calls:
                    tool_results = []
                    for call in tool_calls:
                        tool_name = call["tool"]
                        tool_args = call["args"]
                        
                        if tool_name in TOOLS:
                            result = TOOLS[tool_name](**tool_args)
                            tool_results.append(f"**Tool: {tool_name}**\n```\n{result}\n```")
                        else:
                            tool_results.append(f"Error: Unknown tool '{tool_name}'")
                    
                    self.messages.append({"role": "assistant", "content": content})
                    tool_output = "\n\n".join(tool_results)
                    self.messages.append({"role": "user", "content": f"Tool results:\n{tool_output}\n\nContinue your work based on these results."})
                    full_response += content + "\n\n"
                    continue
                else:
                    full_response += content
                    self.messages.append({"role": "assistant", "content": content})
                    return full_response

            except Exception as e:
                return f"Error generating response: {e}"

        return full_response + "\n\n(Reached maximum tool iterations)"

