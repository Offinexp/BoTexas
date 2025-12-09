# app.py
from flask import Flask, request, render_template_string
from agent_runner import run_browser_use_task

app = Flask(__name__)

HTML_PAGE = """
<!doctype html>
<html lang="pt-br">
<head>
    <meta charset="utf-8">
    <title>Agent com browser_use</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 900px;
            margin: 20px auto;
        }
        textarea {
            width: 100%;
            height: 150px;
            font-family: monospace;
            padding: 8px;
        }
        button {
            margin-top: 10px;
            padding: 8px 16px;
            cursor: pointer;
        }
        .result {
            margin-top: 20px;
            white-space: pre-wrap;
            background: #f5f5f5;
            padding: 12px;
            border-radius: 4px;
            border: 1px solid #ddd;
        }
        .label {
            font-weight: bold;
        }
    </style>
    <script>
        function handleSubmit() {
            // Ao clicar em "Executar", limpa (ou mostra "Executando...")
            var box = document.getElementById("result-box");
            if (box) {
                box.textContent = "Executando...";
            }
        }
    </script>
</head>
<body>
    <h1>Agent com browser_use</h1>

    <form method="post" onsubmit="handleSubmit()">
        <label class="label" for="task">Prompt (tarefa do agente):</label><br>
        <textarea id="task" name="task" placeholder="Digite aqui a tarefa para o agente...">{{ task or '' }}</textarea><br>
        <button type="submit">Executar</button>
    </form>

    <div class="result">
        <div class="label">Resultado:</div>
        <pre id="result-box">{{ result or '' }}</pre>
    </div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    task = ""

    if request.method == "POST":
        task = request.form.get("task", "").strip()

        if task:
            # 🔹 Aqui a gente adiciona as instruções fixas
            task_full = f"""{task}

INSTRUÇÕES DE FORMATO DE RESPOSTA (MUITO IMPORTANTE):
- Depois de terminar toda a navegação, você DEVE responder APENAS um JSON, nada mais.
- O JSON deve estar neste formato exato:
{{
  "pode_queimar": true | false | null,
  "motivo": "string explicando se pode ou não queimar",
  "cidades_com_aviso": ["Aransas", "Archer", "..."]
}}
Onde:
- "pode_queimar": true  -> pode queimar
- "pode_queimar": false -> NÃO pode queimar
- "pode_queimar": null  -> não foi possível determinar
- "cidades_com_aviso": lista (possivelmente vazia) das cidades/condados com aviso de queimada.

⚠️ Não escreva NENHUM texto fora desse JSON. Não escreva comentários, emojis ou legendas, apenas o JSON puro.
"""

            result = run_browser_use_task(task_full)
        else:
            result = "Informe um prompt antes de executar."

    return render_template_string(HTML_PAGE, result=result, task=task)


if __name__ == "__main__":
    app.run(debug=True)
