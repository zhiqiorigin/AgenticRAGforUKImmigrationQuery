from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama


class OllamaProvider:
    provider = "ollama"

    def __init__(self, model_name: str, base_url: str, *, temperature: float = 0.1):
        self.model_name = model_name
        self._client = ChatOllama(model=model_name, base_url=base_url, temperature=temperature)

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        response = self._client.invoke(messages)
        return str(response.content)
