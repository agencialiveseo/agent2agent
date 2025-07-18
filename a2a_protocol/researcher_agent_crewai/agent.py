import os
from datetime import date
from typing import Type

from crewai import LLM, Agent, Crew, Process, Task
from dotenv import load_dotenv
from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters

load_dotenv()


class ResearcherAgent:
    """Agente que pesquisa informações técnicas sobre frameworks de IA."""

    SUPPORTED_CONTENT_TYPES = ["text/plain"]

    def __init__(self):
        """Inicializa o ResearcherAgent."""
        if os.getenv("OPENAI_API_KEY"):
            self.llm = LLM(
                model="gpt-4.1-mini",
                api_key=os.getenv("OPENAI_API_KEY"),
            )
        else:
            raise ValueError("OPENAI_API_KEY environment variable not set.")
        
        self.server_params =StdioServerParameters(
            command="npx", 
            args=["-y", "@upstash/context7-mcp"],
        )

    def invoke(self, user_question: str) -> str:
        """Inicia a equipe para pesquisar uma questão técnica."""
        
        # Usar o context manager aqui, onde as ferramentas são realmente utilizadas
        with MCPServerAdapter(self.server_params) as tools:
            print(f"Ferramentas MCP disponíveis: {[tool.name for tool in tools]}")
            
            researcher = Agent(
                role='Especialista em Pesquisa Técnica de Frameworks de IA',
                goal='Encontrar a informação técnica mais precisa e atualizada sobre CrewAI e ADK (Agent Development Kit) usando as ferramentas de busca disponíveis.',
                backstory=(
                    "Você é um engenheiro de software sênior com uma década de experiência na construção e "
                    "análise de frameworks de desenvolvimento para agentes de IA. Sua especialidade é "
                    "navegar por documentações técnicas, artigos de pesquisa e fóruns de desenvolvedores "
                    "para extrair a informação essencial. Você é metódico e preciso, sempre citando "
                    "as fontes e focando nos detalhes técnicos que resolvem o problema."
                ),
                verbose=True,
                allow_delegation=False,
                tools=tools,
                llm=self.llm,
            )

            research_task = Task(
                description=(
                    "1) Investigue a seguinte dúvida do usuário: '{user_question}'.\n"
                    "2) Conduza uma pesquisa detalhada sobre o framework em foco na dúvida do usuário. "
                    "3) Primeiro use a ferramenta resolve-library-id para obter o ID da documentação oficial do framework CrewAI e ADK."
                    "4) Depois use a ferramenta get-library-docs para obter o conteúdo da documentação oficial do framework CrewAI e ADK."
                    "5) Foque em informações técnicas, limitações conhecidas e as melhores práticas "
                    "relacionadas à dúvida."

                    "**Manual das Ferramentas Disponíveis:**\n"
                    "\n"
                    "1. **resolve-library-id**: Resolve o nome de uma biblioteca em um ID compatível com Context7.\n"
                    "   - libraryName (obrigatório): O nome da biblioteca para pesquisar\n"
                    "\n"
                    "2. **get-library-docs**: Busca documentação de uma biblioteca usando um ID compatível com Context7.\n"
                    "   - context7CompatibleLibraryID (obrigatório): ID exato compatível com Context7 (ex: '/mongodb/docs', '/vercel/next.js')\n"
                    "   - topic (opcional): Foca a documentação em um tópico específico (ex: 'routing', 'hooks')\n"
                    "   - tokens (opcional, padrão 10000): Número máximo de tokens para retornar. Valores menores que 10000 são automaticamente aumentados para 10000."
                ),
                expected_output=(
                    "Um relatório técnico em formato markdown, claro e conciso, contendo:\n"
                    "1. Um resumo da solução encontrada.\n"
                    "2. Links para a documentação oficial ou fontes da informação.\n"
                    "3. Pontos de atenção ou limitações a serem considerados."
                    "4. Se a dúvida do usuário não for sobre CrewAI ou ADK, retorne uma mensagem de erro informando que o framework não é suportado."
                    "5. Retorne apenas informações relacionadas a dúvida do usuário."
                    "**IMPORTANTE:** Não retorne exemplos de código, apenas a informação técnica."
                ),
                guardrail="Não retorne exemplos de código, apenas a informação técnica.",
                agent=researcher
            )

            crew = Crew(
                agents=[researcher],
                tasks=[research_task],
                process=Process.sequential,
                verbose=True,
                memory=False,
            )
            
            result = crew.kickoff(inputs={'user_question': user_question})
            return str(result)
