"""Call Codex CLI with an isolated working directory and record its JSON events."""

import json
from pathlib import Path
import subprocess
from time import perf_counter


def call_codex(binary, model, folder, prompt, *, resume=None, persist=False):
    command = [binary, "-a", "never", "exec"]
    if resume:
        command.extend(["resume", resume])
    else:
        command.extend(["--cd", str(folder), "--sandbox", "read-only", "--color", "never"])
    command.extend(["--ignore-user-config", "--skip-git-repo-check", "--json"])
    if model != "default":
        command.extend(["--model", model])
    if not resume and not persist:
        command.append("--ephemeral")
    command.append("-")
    start = perf_counter()
    completed = subprocess.run(command, input=prompt, encoding="utf-8",
                               capture_output=True, timeout=300, cwd=folder)
    try:
        events = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
    except ValueError as error:
        raise RuntimeError("Codex returned an invalid JSON event stream") from error
    failed = [event for event in events if event["type"] in {"error", "turn.failed"}]
    if completed.returncode or failed:
        problems = failed or [{"message": completed.stderr[-1000:]}]
        raise RuntimeError(f"Codex {model} failed: {problems}")
    items = [event["item"] for event in events if event["type"] == "item.completed"]
    messages = [item["text"] for item in items if item["type"] == "agent_message"]
    if any(item["type"] not in {"reasoning", "agent_message"} for item in items):
        raise RuntimeError("A Codex session used a tool in the isolated experiment")
    usage = next(event["usage"] for event in reversed(events)
                 if event["type"] == "turn.completed")
    if not messages or not messages[-1].strip():
        raise RuntimeError("Codex returned no final answer")
    return {
        "result": messages[-1].strip(),
        "thread_id": next(event["thread_id"] for event in events
                          if event["type"] == "thread.started"),
        "model": model,
        "input_tokens": usage["input_tokens"],
        "cached_input_tokens": usage.get("cached_input_tokens", 0),
        "output_tokens": usage["output_tokens"],
        "reasoning_output_tokens": usage.get("reasoning_output_tokens", 0),
        "cost_usd": None,
        "seconds": perf_counter() - start,
    }
