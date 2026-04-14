import asyncio
import logging
from typing import Any

from tools.base import BaseTool

logger = logging.getLogger(__name__)


class ClaudeTool(BaseTool):
    @property
    def name(self) -> str:
        return "ask_claude"

    @property
    def description(self) -> str:
        return (
            "Ask Claude (Anthropic) for help with difficult questions. "
            "Use this when you are unsure, the question requires deep reasoning, "
            "complex coding, math proofs, or expert-level analysis. "
            "Claude is a highly capable AI — treat it as a senior consultant."
        )

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The question or problem to ask Claude. Be specific and include all relevant context.",
                }
            },
            "required": ["question"],
        }

    async def execute(self, **kwargs: Any) -> str:
        question = kwargs.get("question", "").strip()
        if not question:
            return "Error: question is empty"

        try:
            proc = await asyncio.create_subprocess_exec(
                "claude",
                "-p", question,
                "--output-format", "text",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)

            if proc.returncode != 0:
                err = stderr.decode(errors="replace").strip()
                logger.error(f"claude -p failed (exit {proc.returncode}): {err}")
                return f"Error calling Claude: {err or 'unknown error'}"

            output = stdout.decode(errors="replace").strip()
            if not output:
                return "Claude returned empty response"

            # limit output to avoid flooding context
            if len(output) > 6000:
                output = output[:6000] + "\n... (truncated)"

            logger.info(f"ask_claude returned {len(output)} chars")
            return output

        except asyncio.TimeoutError:
            return "Error: Claude timed out (120s limit)"
        except FileNotFoundError:
            return "Error: 'claude' CLI not found. Install Claude Code: https://claude.ai/code"
        except Exception as e:
            return f"Error: {e}"
