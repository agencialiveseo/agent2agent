# A2A Protocol: Pesquisa Técnica com Agentes de IA

Um sistema de comunicação entre agentes (Agent-to-Agent) que utiliza o Google ADK para orquestração e o CrewAI para pesquisa técnica especializada em frameworks de IA.

Este projeto demonstra como um agente "host" pode delegar tarefas complexas, como pesquisa técnica, a um agente especialista remoto, recebendo e formatando as respostas para o usuário final.

## Arquitetura do Sistema

O sistema é composto por dois agentes principais que se comunicam através do protocolo A2A (Agent-to-Agent):

1.  **Host Agent (`host_agent_adk`)**: Construído com o **Google Agent Development Kit (ADK)**. Ele serve como o ponto de entrada para o usuário, gerencia a comunicação e formata a resposta final.
2.  **Researcher Agent (`researcher_agent_crewai`)**: Construído com **CrewAI** e o **A2A-SDK**. É um agente especialista que recebe uma tarefa de pesquisa, utiliza suas ferramentas para encontrar informações e retorna o resultado bruto.

``` mermaid
flowchart TD
 subgraph subGraph0["Host Agent (Porta 8000)"]
        C["🎯 Host Agent<br>(Google ADK)"]
        H["🧠 Gemini 2.5 Flash<br>(Google)"]
        J["📝 Formatação Técnica"]
        K["💾 Gerenciamento de Sessão"]
  end
 subgraph subGraph1["Researcher Agent (Porta 10003)"]
        E["🔍 Researcher Agent<br>(CrewAI)"]
        I["🤖 GPT-4.1 Mini<br>(OpenAI)"]
        L["🔍 Pesquisa Especializada"]
  end
 subgraph s1["Comunicação"]
        D["📡 Protocolo A2A<br>(Agent-to-Agent)"]
        O["📋 Agent Cards"]
        P["📨 Message Requests"]
  end
    A["👤 Usuário"] --> B["🌐 Interface Web<br>(ADK Web UI)"]
    B --> C
    C --> D & J
    D --> E
    E --> F["🛠️ Ferramentas MCP<br>(@upstash/context7-mcp)"] & L
    F --> G["📚 Documentação<br>(CrewAI, ADK)"]
    C -.-> H
    E -.-> I
    J --> K
    s1 --> n1["Untitled Node"]

```

## Funcionalidades

-   **Comunicação Inter-Agentes**: Demonstra o padrão de comunicação A2A (Agent-to-Agent).
-   **Delegação de Tarefas**: O Host Agent delega a pesquisa para um agente especialista.
-   **Pesquisa Especializada**: O Researcher Agent usa o CrewAI e ferramentas de busca (`@upstash/context7-mcp`) para encontrar informações técnicas.
-   **Orquestração com ADK**: O Host Agent utiliza o Google ADK para gerenciar o fluxo e apresentar os resultados.
-   **Ambientes Virtuais Isolados**: Cada agente possui seu próprio ambiente virtual (`.venv`) gerenciado pelo `uv`.

## Pré-requisitos

-   Python 3.10+
-   [uv](https://github.com/astral-sh/uv): Uma ferramenta de instalação e resolução de pacotes Python.
-   Chaves de API da **OpenAI** e do **Google Gemini**.

## Instalação

O projeto é um monorepo com dois pacotes principais. Cada agente precisa ser instalado em seu próprio ambiente virtual.

1.  **Clone o repositório:**
    ```bash
    git clone https://github.com/agencialiveseo/agent2agent
    cd agent2agent
    ```

2.  **Crie um arquivo `.env`** no diretório `a2a_protocol/`. Este arquivo será usado por ambos os agentes.
    ```
    # a2a_protocol/.env

    GOOGLE_API_KEY="AI..."
    OPENAI_API_KEY="sk-..."
    ```

## Como Executar

Os dois agentes devem ser executados em terminais separados, pois eles se comunicam pela rede local.

### 1. Iniciar o Researcher Agent

Primeiro, inicie o agente especialista, que ficará ouvindo por requisições na porta `10003`.

```bash
# Navegue até o diretório do researcher agent
cd a2a_protocol/researcher_agent_crewai

# Crie o ambiente virtual e instale as dependências
uv venv
source .venv/bin/activate

# Instale as dependências
uv sync

# Inicie o agente
uv run --active .
```

Você deverá ver uma saída do `uvicorn` indicando que o servidor está rodando em `http://localhost:10003`.

### 2. Iniciar o Host Agent

Com o Researcher Agent rodando, inicie o Host Agent. Ele fornecerá uma interface web para interagir com o sistema.

```bash
# Em um novo terminal, navegue até o diretório do host agent
cd a2a_protocol/host_agent_adk

# Crie o ambiente virtual e instale as dependências
uv venv
source .venv/bin/activate

# Instale as dependências
uv sync

# Inicie a interface web do agente
uv run --active adk web
```

Após a inicialização, o ADK fornecerá uma URL para a interface web (geralmente `http://localhost:8000`). Acesse essa URL no seu navegador para começar a fazer perguntas ao sistema.
