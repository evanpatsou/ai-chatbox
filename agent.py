"""
The agent loop.

A single user turn may take several rounds:
    model -> (decides to call search_items) -> we run it -> feed results back
          -> model -> (maybe another tool) -> ... -> model writes the answer.

We stream everything back to the client as Server-Sent Events so the UI feels
instant. Event types emitted (each a JSON object on a `data:` line):

    {"type": "status", "text": "Searching the catalog"}   tool call started
    {"type": "token",  "text": "Sure, "}                   a chunk of the answer
    {"type": "done"}                                        turn finished
    {"type": "error",  "text": "..."}                      something failed
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from openai import OpenAI

from config import settings
from tools import TOOL_LABELS, TOOLS, dispatch

client = OpenAI(api_key=settings.OPENAI_API_KEY)

SYSTEM_PROMPT = (
    "You are a helpful assistant embedded on a website. Your job is to help "
    "visitors find data in the site's catalog. Always use the provided tools to "
    "look things up — never invent items, prices, or availability. If a search "
    "returns nothing, say so plainly and suggest how to refine the query. Keep "
    "answers concise and reference items by name. When you list items, include "
    "their price and whether they're in stock."
)


def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def run_chat(history: list[dict[str, Any]]) -> Iterator[str]:
    """
    Drive the conversation to completion, yielding SSE strings.

    `history` is the running OpenAI-format message list (roles user/assistant),
    already including the newest user message.
    """
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
    ]

    try:
        for _ in range(settings.MAX_TOOL_ROUNDS):
            stream = client.chat.completions.create(
                model=settings.MODEL,
                messages=messages,
                tools=TOOLS,
                stream=True,
            )

            content_parts: list[str] = []
            # Accumulate tool calls that arrive split across many deltas.
            tool_calls: dict[int, dict[str, Any]] = {}

            for chunk in stream:
                delta = chunk.choices[0].delta

                if delta.content:
                    content_parts.append(delta.content)
                    yield _sse({"type": "token", "text": delta.content})

                for tc in delta.tool_calls or []:
                    slot = tool_calls.setdefault(
                        tc.index,
                        {"id": "", "name": "", "args": ""},
                    )
                    if tc.id:
                        slot["id"] = tc.id
                    if tc.function and tc.function.name:
                        slot["name"] = tc.function.name
                    if tc.function and tc.function.arguments:
                        slot["args"] += tc.function.arguments

            # No tools requested -> the model produced its final answer.
            if not tool_calls:
                yield _sse({"type": "done"})
                return

            # Record the assistant's tool-call message, then execute each tool.
            assistant_msg: dict[str, Any] = {
                "role": "assistant",
                "content": "".join(content_parts) or None,
                "tool_calls": [
                    {
                        "id": c["id"],
                        "type": "function",
                        "function": {"name": c["name"], "arguments": c["args"] or "{}"},
                    }
                    for c in tool_calls.values()
                ],
            }
            messages.append(assistant_msg)

            for call in tool_calls.values():
                label = TOOL_LABELS.get(call["name"], "Working")
                yield _sse({"type": "status", "text": label})
                try:
                    args = json.loads(call["args"] or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = dispatch(call["name"], args)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": result,
                    }
                )
            # Loop again so the model can use the tool results.

        # Safety valve: too many rounds.
        yield _sse(
            {"type": "token", "text": "I wasn't able to finish that request — please try rephrasing."}
        )
        yield _sse({"type": "done"})

    except Exception as exc:  # noqa: BLE001 - surface a clean message to the UI
        yield _sse({"type": "error", "text": f"Server error: {exc}"})
