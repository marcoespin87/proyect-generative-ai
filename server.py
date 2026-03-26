import json
from pathlib import Path
from flask import Flask, request, Response, send_file
from deepagents import create_deep_agent
from tool import buscar_incidentes
from config import AGENT_MODEL, STORE_DISPLAY_NAME

SYSTEM_PROMPT = Path("prompt.md").read_text(encoding="utf-8")

app = Flask(__name__)

agent = create_deep_agent(
    model=AGENT_MODEL,
    tools=[buscar_incidentes],
    system_prompt=SYSTEM_PROMPT,
)


def extract_text(content):
    """Extrae texto limpio del content de un token (string o lista de dicts de Gemini)."""
    if not content:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text = block.get("text", "")
                # Filtrar bloques con signature (thought signature de Gemini)
                if "extras" in block and "signature" in block.get("extras", {}):
                    continue
                if text:
                    parts.append(text)
        return "".join(parts)
    return str(content)


@app.route("/")
def index():
    return send_file(Path(__file__).parent / "index.html")


@app.route("/api/status")
def status():
    return {"store": STORE_DISPLAY_NAME, "status": "online"}


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    pregunta = data.get("message", "").strip()
    if not pregunta:
        return {"error": "mensaje vacio"}, 400

    def sse(event_type, payload):
        return f"data: {json.dumps({'type': event_type, **payload})}\n\n"

    def generate():
        for chunk in agent.stream(
            {"messages": [{"role": "user", "content": pregunta}]},
            stream_mode="messages",
            subgraphs=True,
            version="v2",
        ):
            if chunk["type"] != "messages":
                continue

            token, metadata = chunk["data"]
            is_subagent = any(s.startswith("tools:") for s in chunk["ns"])
            source = "subagent" if is_subagent else "main"

            # Tool call chunks
            if hasattr(token, "tool_call_chunks") and token.tool_call_chunks:
                for tc in token.tool_call_chunks:
                    if tc.get("name"):
                        yield sse("tool_call", {"name": tc["name"], "source": source})
                    if tc.get("args"):
                        yield sse("tool_args", {"args": tc["args"], "source": source})

            # Tool results
            elif getattr(token, "type", "") == "tool" or type(token).__name__ == "ToolMessage":
                text = extract_text(getattr(token, "content", ""))
                name = getattr(token, "name", "tool")
                if text:
                    yield sse("tool_result", {
                        "name": name,
                        "content": text[:500],
                        "source": source,
                    })

            # AI text content
            else:
                text = extract_text(getattr(token, "content", ""))
                if text:
                    yield sse("token", {"content": text, "source": source})

        yield "data: [DONE]\n\n"

    return Response(generate(), mimetype="text/event-stream")


if __name__ == "__main__":
    print("=" * 60)
    print("  Incident Registry // http://localhost:5000")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=False)
