"""Anota lo que se dicen los agentes. No decide nada y nunca impide trabajar.

Escribe en .agentes/registro/ lo que luego leen:
  conversaciones.jsonl  encargos y entregas (tools/historial.py los presenta como un chat)
  guardia.jsonl         rechazos del hook de seguridad
"""

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

SUBAGENT_TOOLS = ("Agent", "Task", "runSubagent", "agent")
HIDE = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(-----END [A-Z ]*PRIVATE KEY-----|$)"),
    re.compile(r"\b(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|sk-[A-Za-z0-9_-]{20,}|xox[abprs]-[A-Za-z0-9-]{10,})"),
)
HIDE_ASSIGNED = re.compile(r"(?i)(password|passwd|pwd|secret|api[_-]?key|token|contrase[ñn]a)(\\?[\"']?\s*[:=]\s*\\?[\"']?)[^\s\"',}\\]{6,}")


def folder():
    path = Path(os.environ.get("AGENTES_REGISTRO") or Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".") / ".agentes" / "registro")
    path.mkdir(parents=True, exist_ok=True)
    ignore = path / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    return path


def clean(text):
    for pattern in HIDE:
        text = pattern.sub("«oculto»", text)
    return HIDE_ASSIGNED.sub(r"\1\2«oculto»", text)


def append(name, row):
    row = {"fecha": dt.datetime.now().isoformat(timespec="seconds"), **row}
    with open(folder() / name, "a", encoding="utf-8") as file:
        file.write(json.dumps(row, ensure_ascii=False) + "\n")


def say(source, target, kind, text):
    if text:
        append("conversaciones.jsonl", {"de": source, "a": target, "tipo": kind, "texto": clean(text)[:20000]})


def text_of(response):
    """Texto de la respuesta de un subagente, venga como cadena o como lista de bloques."""
    if isinstance(response, dict):
        response = response.get("content", "")
    if isinstance(response, list):
        return "\n".join(b.get("text", "") for b in response if isinstance(b, dict))
    return response if isinstance(response, str) else ""


def record(event):
    name = event.get("hook_event_name", "")
    caller = event.get("agent_type") or "orquestador"
    if name == "SubagentStop":
        say(event.get("agent_type") or "subagente", "orquestador", "entrega", event.get("last_assistant_message", ""))
        return
    if event.get("tool_name") not in SUBAGENT_TOOLS:
        return
    data = event.get("tool_input") or {}
    target = data.get("subagent_type") or data.get("agentName") or "subagente"
    if name == "PreToolUse":
        say(caller, target, "encargo", data.get("prompt", ""))
    elif name == "PostToolUse":
        say(target, caller, "entrega", text_of(event.get("tool_response")))


if __name__ == "__main__":
    try:
        record(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except Exception as error:  # el registro nunca impide trabajar
        sys.stderr.write(f"registro.py no pudo anotar: {error!r}\n")
    sys.exit(0)
