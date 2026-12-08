import asyncio

from app.llm.ollama_client import LLMError, OllamaClient


async def main() -> None:
    client = OllamaClient()
    try:
        resp = await client.chat(
            [{"role": "user", "content": "Reply with one word: ready"}]
        )
        print("Model replied:", resp.content.strip())
    except LLMError as exc:
        print("FAILED:", exc)
    finally:
        await client.aclose()


if __name__ == "__main__":
    asyncio.run(main())