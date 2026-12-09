"""Minimal terminal chat for manual testing.

Requires ``LLM_MODEL`` and ``LLM_API_KEY`` in the environment. Run with
``make chat`` or ``python -m wcag_assistant.generation``.
"""

from __future__ import annotations

import asyncio

from wcag_assistant.config import get_settings
from wcag_assistant.generation.answer import stream_answer
from wcag_assistant.generation.llm import AsyncLLMClient
from wcag_assistant.retrieval.pipeline import RetrievalConfig, build_default_pipeline
from wcag_assistant.schemas import ErrorEvent, FinalEvent, RetrievalEvent, TokenEvent
from wcag_assistant.tracing import build_tracer


async def main() -> int:
    settings = get_settings()
    if not settings.llm_model or not settings.llm_api_key.get_secret_value():
        print("Set LLM_MODEL and LLM_API_KEY (see .env.example) before chatting.")
        return 1

    tracer = build_tracer(settings)
    retriever = build_default_pipeline(settings, tracer=tracer)
    llm = AsyncLLMClient(settings)
    config = RetrievalConfig.from_settings(settings)

    print("WCAG assistant. Press Enter on an empty line to exit.")
    while True:
        try:
            question = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not question.strip():
            break

        async for event in stream_answer(
            question,
            retriever=retriever,
            llm=llm,
            settings=settings,
            retrieval_config=config,
            tracer=tracer,
        ):
            if isinstance(event, RetrievalEvent):
                print("Sources:")
                for source in event.sources:
                    print(f"  [{source.number}] {source.sc_id} {source.sc_title} ({source.level})")
            elif isinstance(event, TokenEvent):
                print(event.text, end="", flush=True)
            elif isinstance(event, FinalEvent):
                print()
                if event.refused:
                    print("(refused)")
            elif isinstance(event, ErrorEvent):
                print(f"\nError: {event.message}")
        print()
    tracer.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
