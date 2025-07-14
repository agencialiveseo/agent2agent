"""Este arquivo serve como ponto de entrada principal da aplicação.

Ele inicializa o servidor A2A, define as capacidades do agente,
e inicia o servidor para lidar com requisições recebidas.
"""

import logging
import os

import uvicorn
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
)
from agent import ResearcherAgent
from agent_executor import ResearcherAgentExecutor
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MissingAPIKeyError(Exception):
    """Exceção para chave de API ausente."""


def main():
    """Ponto de entrada para o Agente de Pesquisa de Frameworks de IA."""
    host = "localhost"
    port = 10003
    try:
        if not os.getenv("OPENAI_API_KEY"):
            raise MissingAPIKeyError("Variável de ambiente OPENAI_API_KEY não configurada.")

        capabilities = AgentCapabilities(streaming=False)
        skill = AgentSkill(
            id="technical_research",
            name="Pesquisa Técnica de Frameworks de IA",
            description="Pesquisa informações técnicas precisas e atualizadas sobre CrewAI e ADK (Agent Development Kit).",
            tags=["pesquisa", "frameworks", "IA", "CrewAI", "ADK", "documentação"],
            examples=[
                "Como implementar um agente com CrewAI?",
                "Quais são as limitações do ADK?",
                "Como usar tasks condicionais no CrewAI?",
                "Qual a diferença entre CrewAI e ADK?",
                "Como configurar memória em agents CrewAI?",
            ],
        )

        agent_host_url = os.getenv("HOST_OVERRIDE") or f"http://{host}:{port}/"
        agent_card = AgentCard(
            name="Especialista em Frameworks de IA",
            description="Especialista em pesquisa técnica de frameworks de IA, focado em CrewAI e ADK (Agent Development Kit). Fornece informações precisas, exemplos de código e melhores práticas.",
            url=agent_host_url,
            version="1.0.0",
            defaultInputModes=ResearcherAgent.SUPPORTED_CONTENT_TYPES,
            defaultOutputModes=ResearcherAgent.SUPPORTED_CONTENT_TYPES,
            capabilities=capabilities,
            skills=[skill],
        )

        request_handler = DefaultRequestHandler(
            agent_executor=ResearcherAgentExecutor(),
            task_store=InMemoryTaskStore(),
        )
        server = A2AStarletteApplication(
            agent_card=agent_card, http_handler=request_handler
        )

        uvicorn.run(server.build(), host=host, port=port)

    except MissingAPIKeyError as e:
        logger.error(f"Erro: {e}")
        exit(1)
    except Exception as e:
        logger.error(f"Ocorreu um erro durante a inicialização do servidor: {e}")
        exit(1)


if __name__ == "__main__":
    main()
