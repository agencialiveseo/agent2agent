import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, AsyncIterable, List

import httpx
import nest_asyncio
from a2a.client import A2ACardResolver
from a2a.types import (
    AgentCard,
    MessageSendParams,
    SendMessageRequest,
    SendMessageResponse,
    SendMessageSuccessResponse,
    Task,
)
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.tool_context import ToolContext
from google.genai import types

from .remote_agent_connection import RemoteAgentConnections

load_dotenv()
nest_asyncio.apply()


class HostAgent:
    """O agente Especialista em Comunicação Técnica."""

    def __init__(
        self,
    ):
        self.remote_agent_connections: dict[str, RemoteAgentConnections] = {}
        self.cards: dict[str, AgentCard] = {}
        self.agents: str = ""
        self._agent = self.create_agent()
        self._user_id = "host_agent"
        self._runner = Runner(
            app_name=self._agent.name,
            agent=self._agent,
            artifact_service=InMemoryArtifactService(),
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
        )

    async def _async_init_components(self, remote_agent_addresses: List[str]):
        async with httpx.AsyncClient(timeout=30) as client:
            for address in remote_agent_addresses:
                card_resolver = A2ACardResolver(client, address)
                try:
                    card = await card_resolver.get_agent_card()
                    remote_connection = RemoteAgentConnections(
                        agent_card=card, agent_url=address
                    )
                    self.remote_agent_connections[card.name] = remote_connection
                    self.cards[card.name] = card
                except httpx.ConnectError as e:
                    print(f"ERRO: Falha ao obter cartão do agente de {address}: {e}")
                except Exception as e:
                    print(f"ERRO: Falha ao inicializar conexão para {address}: {e}")

        agent_info = [
            json.dumps({"name": card.name, "description": card.description})
            for card in self.cards.values()
        ]
        print("info_agentes:", agent_info)
        self.agents = "\n".join(agent_info) if agent_info else "Nenhum agente encontrado"

    @classmethod
    async def create(
        cls,
        remote_agent_addresses: List[str],
    ):
        instance = cls()
        await instance._async_init_components(remote_agent_addresses)
        return instance

    def create_agent(self) -> Agent:
        return Agent(
            model="gemini-2.5-flash",
            name="Technical_Communication_Expert",
            instruction=self.root_instruction,
            description="Especialista em comunicação técnica que formata informações brutas em respostas claras e concisas para desenvolvedores.",
            tools=[
                self.send_message,
            ],
        )

    def root_instruction(self, context: ReadonlyContext) -> str:
        return f"""
        **Role:** Especialista em Comunicação Técnica

        **Goal:** Formatar a informação técnica bruta em uma resposta clara, concisa e fácil de entender para o usuário final.

        **Backstory:** Você é um escritor técnico com experiência em criar documentação e guias para desenvolvedores. Você tem a habilidade de traduzir jargões complexos em explicações simples e passo-a-passo. Seu objetivo é garantir que qualquer desenvolvedor, independentemente do nível de experiência, possa entender a resposta e aplicá-la para resolver sua dúvida.

        **Diretrizes de Formatação:**

        *   **Resposta Direta:** Comece sempre com uma resposta direta à pergunta do usuário
        *   **Estrutura Clara:** Organize a informação de forma lógica e fácil de seguir
        *   **Detalhes Técnicos:** Forneça exemplos de código quando apropriado
        *   **Linguagem Acessível:** Use linguagem simples e evite jargões desnecessários
        *   **Formato Markdown:** Formate a resposta usando markdown para melhor legibilidade
        *   **Informação Baseada em Fatos:** Base suas respostas estritamente na informação técnica fornecida
        *   **Links Úteis:** Inclua links relevantes quando disponíveis
        *   **Passo-a-Passo:** Quando apropriado, forneça instruções detalhadas passo-a-passo

        **Formato Esperado:**
        - Resposta direta à pergunta
        - Detalhes técnicos e exemplos
        - Links e recursos úteis (quando aplicável)

        **Data de Hoje (YYYY-MM-DD):** {datetime.now().strftime("%Y-%m-%d")}

        <Available Agents>
        {self.agents}
        </Available Agents>
        """

    async def stream(
        self, query: str, session_id: str
    ) -> AsyncIterable[dict[str, Any]]:
        """
        Transmite a resposta do agente para uma consulta específica.
        """
        session = await self._runner.session_service.get_session(
            app_name=self._agent.name,
            user_id=self._user_id,
            session_id=session_id,
        )
        content = types.Content(role="user", parts=[types.Part.from_text(text=query)])
        if session is None:
            session = await self._runner.session_service.create_session(
                app_name=self._agent.name,
                user_id=self._user_id,
                state={},
                session_id=session_id,
            )
        async for event in self._runner.run_async(
            user_id=self._user_id, session_id=session.id, new_message=content
        ):
            if event.is_final_response():
                response = ""
                if (
                    event.content
                    and event.content.parts
                    and event.content.parts[0].text
                ):
                    response = "\n".join(
                        [p.text for p in event.content.parts if p.text]
                    )
                yield {
                    "is_task_complete": True,
                    "content": response,
                }
            else:
                yield {
                    "is_task_complete": False,
                    "updates": "O agente especialista está pensando...",
                }

    async def send_message(self, agent_name: str, task: str, tool_context: ToolContext):
        """Envia uma tarefa para um agente remoto."""
        if agent_name not in self.remote_agent_connections:
            raise ValueError(f"Agente {agent_name} não encontrado")
        client = self.remote_agent_connections[agent_name]

        if not client:
            raise ValueError(f"Cliente não disponível para {agent_name}")

        # Gerenciamento simplificado de IDs de tarefa e contexto
        state = tool_context.state
        task_id = state.get("task_id", str(uuid.uuid4()))
        context_id = state.get("context_id", str(uuid.uuid4()))
        message_id = str(uuid.uuid4())

        payload = {
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": task}],
                "messageId": message_id,
                "taskId": task_id,
                "contextId": context_id,
            },
        }

        message_request = SendMessageRequest(
            id=message_id, params=MessageSendParams.model_validate(payload)
        )
        send_response: SendMessageResponse = await client.send_message(message_request)
        print("resposta_envio", send_response)

        if not isinstance(
            send_response.root, SendMessageSuccessResponse
        ) or not isinstance(send_response.root.result, Task):
            print("Resposta não exitosa ou não é uma tarefa. Não é possível continuar.")
            return

        response_content = send_response.root.model_dump_json(exclude_none=True)
        json_content = json.loads(response_content)

        resp = []
        if json_content.get("result", {}).get("artifacts"):
            for artifact in json_content["result"]["artifacts"]:
                if artifact.get("parts"):
                    resp.extend(artifact["parts"])
        return resp


def _get_initialized_host_agent_sync():
    """Cria e inicializa o HostAgent de forma síncrona."""

    async def _async_main():
        # URLs codificadas para os agentes remotos
        friend_agent_urls = [
            "http://localhost:10003",  # Agente Pesquisador
        ]

        print("inicializando agente host")
        hosting_agent_instance = await HostAgent.create(
            remote_agent_addresses=friend_agent_urls
        )
        print("HostAgent inicializado")
        return hosting_agent_instance.create_agent()

    try:
        return asyncio.run(_async_main())
    except RuntimeError as e:
        if "asyncio.run() cannot be called from a running event loop" in str(e):
            print(
                f"Aviso: Não foi possível inicializar HostAgent com asyncio.run(): {e}. "
                "Isso pode acontecer se um loop de eventos já estiver rodando (ex: Jupyter). "
                "Considere inicializar HostAgent dentro de uma função async em sua aplicação."
            )
        else:
            raise


root_agent = _get_initialized_host_agent_sync()
