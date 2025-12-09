# agent_runner.py
import os
import asyncio
import json
import re
from dotenv import load_dotenv
from browser_use import Agent, Browser, BrowserConfig
from langchain_openai import ChatOpenAI

# Força headless (opcional, mas ajuda em servidor)
os.environ["HEADLESS"] = "true"

load_dotenv()


def _extract_final_text_from_history(history) -> str:
    """
    history = AgentHistoryList(...)
    Extrai o texto final do agente a partir da string de history.
    Prioridade:
      1) 'done': {'text': '...'}
      2) extracted_content='...' do último ActionResult
    """
    raw = str(history)

    # 1) Tenta pegar o texto do 'done': {'text': '...'}
    done_matches = re.findall(
        r"done'\s*:\s*\{\s*'text':\s*'(.*?)',\s*'success'",
        raw,
        re.DOTALL,
    )
    if done_matches:
        text = done_matches[-1]
        # arruma quebras de linha escapadas
        return text.replace("\\n", "\n").strip()

    # 2) Fallback: tenta pegar o último extracted_content='...'
    extracted_matches = re.findall(
        r"extracted_content='(.*?)'",
        raw,
        re.DOTALL,
    )
    if extracted_matches:
        text = extracted_matches[-1]
        return text.replace("\\n", "\n").strip()

    # 3) Se nada der certo, devolve tudo
    return raw


async def run_browser_use_task_async(task: str) -> str:
    """
    Roda o Agent do browser_use com o prompt recebido
    e retorna um texto já formatado em PT
    (SIM/NÃO + motivo + cidades).
    """

    browser_config = BrowserConfig(headless=True)
    browser = Browser(config=browser_config)

    llm = ChatOpenAI(model="gpt-4o")

    agent = Agent(
        task=task,
        llm=llm,
        browser=browser,
    )

    history = await agent.run()   # <- AgentHistoryList

    # Boa prática: fechar o browser depois de usar
    await browser.close()

    # Extrai o texto final (que DEVE ser o JSON puro)
    full_answer = _extract_final_text_from_history(history).strip()

    # 🔹 Tenta interpretar o resultado como JSON (contrato que forçamos no prompt)
    try:
        data = json.loads(full_answer)

        # Esperamos esse formato:
        # {
        #   "pode_queimar": true | false | null,
        #   "motivo": "string",
        #   "cidades_com_aviso": ["Aransas", "Archer", ...]
        # }
        pode = data.get("pode_queimar", None)
        motivo = data.get("motivo", "")
        cidades = data.get("cidades_com_aviso", [])

        if pode is True:
            status = "SIM, PODE QUEIMAR."
        elif pode is False:
            status = "NÃO, NÃO PODE QUEIMAR."
        else:
            status = "NÃO FOI POSSÍVEL DETERMINAR SE PODE QUEIMAR."

        if isinstance(cidades, list):
            cidades_txt = ", ".join(cidades) if cidades else "Nenhuma cidade com aviso de queimada retornada."
        else:
            # se vier algo estranho, só mostra como string
            cidades_txt = str(cidades)

        # Resposta final que você mostra na tela
        return (
            f"{status}\n\n"
            f"Motivo: {motivo}\n"
            f"Cidades com aviso de queimada: {cidades_txt}"
        )

    except json.JSONDecodeError:
        # Se o Agent não respeitar o formato, devolve o texto cru
        return full_answer


def run_browser_use_task(task: str) -> str:
    """
    Versão síncrona para ser chamada pelo Flask (app.py).
    """
    return asyncio.run(run_browser_use_task_async(task))
