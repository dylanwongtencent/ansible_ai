from __future__ import annotations

from typing import Any


def make_openai_chain(model: str = "gpt-4.1-mini") -> Any:
    from langchain_openai import ChatOpenAI  # type: ignore
    from langchain_core.prompts import ChatPromptTemplate  # type: ignore

    prompt = ChatPromptTemplate.from_template("You are a concise platform engineer. Answer:\n{input}")
    llm = ChatOpenAI(model=model)
    return prompt | llm
