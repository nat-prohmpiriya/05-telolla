import asyncio
import shlex
from typing import Any

from tools.base import BaseTool

# whitelist of allowed commands
ALLOWED_COMMANDS = {
    # system info
    "uptime", "whoami", "hostname", "uname", "arch",
    # disk & memory
    "df", "du", "free",
    # files (read-only)
    "ls", "cat", "head", "tail", "wc", "find", "file", "stat",
    # process
    "ps", "top",
    # network
    "ping", "curl", "dig", "nslookup", "ifconfig", "ip",
    # docker (read-only)
    "docker",
    # ollama
    "ollama",
    # utils
    "date", "cal", "echo", "grep", "awk", "sed", "sort", "uniq", "which",
}

# explicitly blocked subcommands
BLOCKED_PATTERNS = [
    "rm ", "rm\t", "rmdir", "mkfs",
    "sudo", "su ",
    "chmod", "chown",
    "reboot", "shutdown", "halt",
    "dd ", "format",
    "> /", ">> /",
    "docker rm", "docker rmi", "docker stop", "docker kill",
    "ollama rm", "ollama delete",
    "curl -X POST", "curl -X PUT", "curl -X DELETE",
    "wget",
    "python", "node", "ruby", "perl", "bash -c", "sh -c", "zsh -c",
    "eval", "exec",
    "env ", "export ",
    "kill", "killall", "pkill",
]


class BashTool(BaseTool):
    @property
    def name(self) -> str:
        return "bash"

    @property
    def description(self) -> str:
        allowed = ", ".join(sorted(ALLOWED_COMMANDS))
        return (
            f"Execute a shell command on the local machine. "
            f"Only read-only/safe commands allowed: {allowed}. "
            f"Destructive commands (rm, sudo, kill, etc.) are blocked."
        )

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "Shell command to execute",
                }
            },
            "required": ["command"],
        }

    async def execute(self, **kwargs: Any) -> str:
        command = kwargs.get("command", "").strip()
        if not command:
            return "Error: empty command"

        # validate command
        error = self._validate(command)
        if error:
            return error

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)

            output = ""
            if stdout:
                output += stdout.decode(errors="replace")
            if stderr:
                output += "\n[stderr] " + stderr.decode(errors="replace")

            # limit output size
            if len(output) > 4000:
                output = output[:4000] + "\n... (truncated)"

            return output.strip() or "(no output)"
        except asyncio.TimeoutError:
            return "Error: command timed out (30s limit)"
        except Exception as e:
            return f"Error: {e}"

    def _validate(self, command: str) -> str | None:
        # check blocked patterns
        for pattern in BLOCKED_PATTERNS:
            if pattern in command:
                return f"Blocked: '{pattern}' is not allowed"

        # check base command is in whitelist
        try:
            parts = shlex.split(command)
        except ValueError:
            parts = command.split()

        if not parts:
            return "Error: empty command"

        # handle pipe chains — validate each command
        segments = command.split("|")
        for segment in segments:
            segment = segment.strip()
            if not segment:
                continue
            try:
                seg_parts = shlex.split(segment)
            except ValueError:
                seg_parts = segment.split()
            if seg_parts and seg_parts[0] not in ALLOWED_COMMANDS:
                return f"Blocked: '{seg_parts[0]}' is not in allowed commands"

        return None
