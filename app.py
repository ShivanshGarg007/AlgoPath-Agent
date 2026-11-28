"""Streamlit interface for the AlgoPath DSA study-planning agent."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from agent_core import MAX_HISTORY_TURNS, STEP_LIMIT, build_graph, make_llm

st.set_page_config(page_title="AlgoPath | DSA Study Planner", page_icon="🧭", layout="centered")


def _message_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        chunks = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                chunks.append(str(part.get("text", "")))
            elif isinstance(part, str):
                chunks.append(part)
        return "\n".join(chunks).strip()
    return str(content)


def _trim_history(messages: list[Any]) -> list[Any]:
    """Keep the latest complete user turns, including their tool-call/result messages."""
    user_positions = [index for index, message in enumerate(messages) if isinstance(message, HumanMessage)]
    if len(user_positions) <= MAX_HISTORY_TURNS:
        return messages
    return messages[user_positions[-MAX_HISTORY_TURNS] :]


def _execution_trace(messages: list[Any]) -> list[dict[str, str]]:
    trace: list[dict[str, str]] = []
    for message in messages:
        if isinstance(message, AIMessage):
            for call in getattr(message, "tool_calls", []) or []:
                args = json.dumps(call.get("args", {}), ensure_ascii=False, default=str)
                trace.append({
                    "kind": "call",
                    "title": f"Agent selected: {call.get('name', 'tool')}",
                    "body": args[:600],
                })
        elif isinstance(message, ToolMessage):
            trace.append({
                "kind": "result",
                "title": f"Tool result: {getattr(message, 'name', 'tool') or 'tool'}",
                "body": _message_text(message.content)[:1200],
            })
    return trace


if "history" not in st.session_state:
    st.session_state.history = []
if "turns" not in st.session_state:
    st.session_state.turns = []

st.title("🧭 AlgoPath")
st.caption("A DSA study-planning agent that looks up, calculates and drafts. Every tool action is visible.")

with st.sidebar:
    st.subheader("Your Gemini key")
    api_key = st.text_input(
        "Paste your Google AI Studio API key",
        type="password",
        help="Your key is used in this session to call Gemini. It is not written to a file or displayed in the chat.",
        key="visitor_gemini_key",
    )
    st.caption("Get a key from Google AI Studio. Your Gemini usage is subject to Google's current account limits.")
    st.divider()
    st.caption(f"Maximum graph steps: {STEP_LIMIT}")
    if st.button("Clear chat", use_container_width=True):
        st.session_state.history = []
        st.session_state.turns = []
        st.rerun()

st.info("Try: **Make me a 5-day Sliding Window plan. I can study 2 hours per day.**")

for turn in st.session_state.turns:
    with st.chat_message("user"):
        st.markdown(turn["question"])
    with st.chat_message("assistant"):
        st.markdown(turn["answer"])
        with st.expander("Agent steps", expanded=False):
            if turn["trace"]:
                for index, item in enumerate(turn["trace"], start=1):
                    st.markdown(f"**Step {index}: {item['title']}**")
                    st.code(item["body"], language="text")
            else:
                st.caption("No tools were needed for this answer.")

prompt = st.chat_input("Ask for a DSA topic lookup or study plan...")
if prompt:
    if not api_key.strip():
        st.warning("Paste your Gemini API key in the sidebar before sending a message.")
    else:
        with st.chat_message("user"):
            st.markdown(prompt)
        try:
            model = make_llm(api_key)
            graph = build_graph(model)
            input_messages = [*st.session_state.history, HumanMessage(content=prompt)]
            with st.chat_message("assistant"):
                with st.spinner("The agent is choosing its next step..."):
                    result = graph.invoke(
                        {"messages": input_messages},
                        config={"recursion_limit": STEP_LIMIT},
                    )
                new_messages = result["messages"][len(input_messages) :]
                final_message = next(
                    (message for message in reversed(new_messages) if isinstance(message, AIMessage) and not getattr(message, "tool_calls", None)),
                    None,
                )
                answer = _message_text(final_message.content) if final_message else "I could not produce a final answer from this run. Please try again."
                trace = _execution_trace(new_messages)
                st.markdown(answer)
                with st.expander("Agent steps", expanded=True):
                    if trace:
                        for index, item in enumerate(trace, start=1):
                            st.markdown(f"**Step {index}: {item['title']}**")
                            st.code(item["body"], language="text")
                    else:
                        st.caption("No tools were needed for this answer.")

            st.session_state.history = _trim_history(result["messages"])
            st.session_state.turns.append({"question": prompt, "answer": answer, "trace": trace})

        except GraphRecursionError:
            st.warning(
                f"The run reached the {STEP_LIMIT}-step safety limit and was stopped. "
                "The conversation history was not updated. Try a narrower question."
            )
        except Exception as exc:
            # Do not print or display the visitor's API key, even if an upstream
            # exception happens to include request details.
            safe_error = str(exc).replace(api_key, "[hidden key]") if api_key else str(exc)
            st.error(f"The agent could not complete this request ({type(exc).__name__}). Check your key, quota and input, then retry.")
            with st.expander("Technical detail"):
                st.code(safe_error[:1200], language="text")
