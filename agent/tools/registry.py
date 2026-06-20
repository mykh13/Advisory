"""Tool registry: schemas, metadata, scoping, and dispatch.

Tools are exposed to the model as native OpenAI function schemas. Each carries
metadata used by the loop:
  - requires_confirmation: gated by the human-in-the-loop approval callback
    (e.g. ``memory_update`` — the agent's one autonomous persistent write).
  - terminal: ends the run (the local ``finish`` tool).

The deterministic ``routing_route`` tool is the moat: the model decides *to call*
it; the rules inside decide the partner.
"""
from __future__ import annotations

from typing import Any, Callable

from agent.deps import AgentDeps
from agent.tools import (
    briefing as briefing_tool,
    browser as browser_tool,
    extraction as extraction_tool,
    learning as learning_tool,
    memory as memory_tool,
    needs as needs_tool,
    retrieve as retrieve_tool,
    routing as routing_tool,
    web_fetch as web_fetch_tool,
    web_search as web_search_tool,
)

_NEED_ENUM = sorted(
    __import__("agent.data.seed", fromlist=["NEED_REQUIREMENTS"]).NEED_REQUIREMENTS.keys()
)


# name -> {schema, handler, requires_confirmation?, terminal?}
TOOLS: dict[str, dict[str, Any]] = {
    "memory_search": {
        "schema": {
            "description": "Read the longitudinal accumulated memory for a client "
                           "(summary, facts, promised follow-ups, prior sessions).",
            "parameters": {
                "type": "object",
                "properties": {"client_id": {"type": "string"}},
            },
        },
        "handler": lambda deps, a: memory_tool.search(deps, a.get("client_id")),
    },
    "memory_update": {
        "schema": {
            "description": "Merge new facts from the conversation into the client's "
                           "longitudinal memory. Persistent write — gated by approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "client_id": {"type": "string"},
                    "new_facts": {"type": "array", "items": {"type": "string"}},
                    "text": {"type": "string"},
                },
            },
        },
        "handler": lambda deps, a: memory_tool.update(
            deps, a.get("client_id"), a.get("new_facts"), a.get("text")
        ),
        "requires_confirmation": True,
    },
    "extraction_extract": {
        "schema": {
            "description": "Extract action items, package-insight exploration areas, "
                           "and detected need codes from the meeting transcript.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
            },
        },
        "handler": lambda deps, a: extraction_tool.extract(deps, a.get("text")),
    },
    "needs_detect": {
        "schema": {
            "description": "Detect client need codes from the conversation/description. "
                           "Feeds the routing tool. Detection only — not a routing decision.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
            },
        },
        "handler": lambda deps, a: needs_tool.detect(deps, a.get("text")),
    },
    "routing_route": {
        "schema": {
            "description": "Partner-routing engine. Given a detected need code, return "
                           "the routing class (self/internal/external) and a ranked, "
                           "compliance-filtered list of partners with visible rationale. "
                           "DETERMINISTIC — the rules decide the partner, not you.",
            "parameters": {
                "type": "object",
                "properties": {"need_code": {"type": "string", "enum": _NEED_ENUM}},
                "required": ["need_code"],
            },
        },
        "handler": lambda deps, a: routing_tool.route(deps, a["need_code"]),
    },
    "learning_suggest": {
        "schema": {
            "description": "CPD-gated course suggestion: if a need requires a licence "
                           "the advisor lacks, surface the unlocking course(s) and CPD status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "need_code": {"type": "string", "enum": _NEED_ENUM},
                    "licence_code": {"type": "string"},
                },
            },
        },
        "handler": lambda deps, a: learning_tool.suggest(
            deps, a.get("need_code"), a.get("licence_code")
        ),
    },
    "briefing_assemble": {
        "schema": {
            "description": "Assemble the advisor's morning briefing: due follow-ups, "
                           "renewals, client events, outstanding promised actions.",
            "parameters": {
                "type": "object",
                "properties": {"advisor_id": {"type": "string"}},
            },
        },
        "handler": lambda deps, a: briefing_tool.assemble(deps, a.get("advisor_id")),
    },
    "retrieve_search": {
        "schema": {
            "description": "Search the learning library (CPD knowledge journey) for "
                           "relevant material.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["query"],
            },
        },
        "handler": lambda deps, a: retrieve_tool.search(deps, a["query"], int(a.get("limit", 3))),
    },
    "web_search": {
        "schema": {
            "description": "Search the public web for current information. Uses OSS providers "
                           "(SearXNG when configured, otherwise DuckDuckGo). Returns untrusted "
                           "external snippets — verify before acting on them.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "count": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": ["query"],
            },
        },
        "handler": lambda deps, a: web_search_tool.search(
            deps, a["query"], int(a["count"]) if a.get("count") is not None else None
        ),
    },
    "web_fetch": {
        "schema": {
            "description": "Fetch and extract readable content from a public web page URL. "
                           "Uses guarded HTTP plus Readability-style extraction; automatically "
                           "retries with headless browser when the page is a JS shell or content "
                           "is too short (when browser is enabled). Content is untrusted external data.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string"},
                    "extract_mode": {
                        "type": "string",
                        "enum": ["markdown", "text"],
                        "description": "Return markdown-like text (default) or flattened text.",
                    },
                },
                "required": ["url"],
            },
        },
        "handler": lambda deps, a: web_fetch_tool.fetch(
            deps, a["url"], a.get("extract_mode") or "markdown"
        ),
    },
    "browser": {
        "schema": {
            "description": "Interactive browser automation for JS-heavy pages. Actions: status, "
                           "navigate, snapshot, click, type, screenshot, stop. Use snapshot refs "
                           "(@e1, @e2) for click/type.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "navigate", "snapshot", "click", "type", "screenshot", "stop"],
                    },
                    "url": {"type": "string"},
                    "ref": {"type": "string"},
                    "text": {"type": "string"},
                    "session_id": {"type": "string"},
                },
                "required": ["action"],
            },
        },
        "handler": lambda deps, a: browser_tool.browser(
            deps,
            a["action"],
            url=a.get("url"),
            ref=a.get("ref"),
            text=a.get("text"),
            session_id=a.get("session_id") or "default",
        ),
    },
    "finish": {
        "schema": {
            "description": "Call when the task is complete (or cannot proceed). Provide "
                           "a short summary of what you did for the advisor.",
            "parameters": {
                "type": "object",
                "properties": {"summary": {"type": "string"}},
                "required": ["summary"],
            },
        },
        "handler": lambda deps, a: {"finished": True, "summary": a.get("summary", "")},
        "terminal": True,
    },
}


def all_tool_names() -> list[str]:
    return list(TOOLS.keys())


def scoped_tool_schemas(available: list[str] | None = None) -> list[dict[str, Any]]:
    """OpenAI-format tool list. ``available`` scopes the set (defaults to all)."""
    names = list(available) if available is not None else list(TOOLS.keys())
    if "finish" not in names:
        names.append("finish")
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for name in names:
        if name in seen or name not in TOOLS:
            continue
        seen.add(name)
        out.append({"type": "function", "function": {"name": name, **TOOLS[name]["schema"]}})
    return out


def requires_confirmation(name: str) -> bool:
    return bool(TOOLS.get(name, {}).get("requires_confirmation"))


def is_terminal(name: str) -> bool:
    return bool(TOOLS.get(name, {}).get("terminal"))


def execute(deps: AgentDeps, name: str, args: dict[str, Any]) -> Any:
    """Dispatch a tool call. Returns a JSON-serializable result."""
    entry = TOOLS.get(name)
    if entry is None:
        raise ValueError(f"Unknown tool: {name}")
    handler: Callable[[AgentDeps, dict[str, Any]], Any] = entry["handler"]
    return handler(deps, args or {})
