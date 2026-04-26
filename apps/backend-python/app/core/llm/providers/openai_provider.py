from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI


class OpenAIProvider:
    provider = "openai"

    def __init__(self, model_name: str, api_key: str, base_url: str | None = None):
        self.model_name = model_name
        kwargs = {"model": model_name, "api_key": api_key, "temperature": 0.3}
        if base_url:
            kwargs["base_url"] = base_url
        self._client = ChatOpenAI(**kwargs)

    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        response = self._client.invoke(messages)
        return str(response.content)

