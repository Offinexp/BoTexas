from flask import Flask, request, render_template_string
from agent_runner import run_browser_use_task
from datetime import datetime

app = Flask(__name__)

def get_message(status_code, details=""):
    today = datetime.now().strftime("%d/%m/%Y")
    
    # details chega assim: "10km ao Norte (X)||12km ao Sul (Y)||..."
    
    html_lista = ""
    mais_proximo = ""

    if "||" in details:
        items = details.split("||")
        mais_proximo = items[0] # O primeiro é o mais perto
        
        # Monta a lista HTML
        html_lista = "<ul style='padding-left: 20px; margin-top: 10px; color: #444;'>"
        for item in items:
            html_lista += f"<li style='margin-bottom: 8px;'>{item}</li>"
        html_lista += "</ul>"
    else:
        # Caso só tenha 1 foco
        mais_proximo = details
        html_lista = f"<strong>{details}</strong>"

    if "FIRE_RISK_EXTREME" in status_code:
        return f"""
        <div style="background-color: #ffebee; border-left: 6px solid #b71c1c; padding: 25px; border-radius: 8px;">
            <h2 style="color: #b71c1c; margin-top: 0;">🚨 PERIGO IMEDIATO</h2>
            <p style="font-size: 1.1em;">Foram detectados os seguintes focos:</p>
            
            {html_lista}
            
            <div style="background: white; padding: 15px; border: 2px solid #ffcdd2; color: #b71c1c; font-size: 1.1em; border-radius: 6px; margin-top: 15px;">
                <strong>📍 O MAIS PRÓXIMO:</strong> Está a {mais_proximo}.
            </div>
            <small style="display:block; margin-top:15px">Fonte: NASA FIRMS - {today}</small>
        </div>
        """

    elif "FIRE_RISK_HIGH" in status_code:
        return f"""
        <div style="background-color: #fff3e0; border-left: 6px solid #e65100; padding: 25px; border-radius: 8px;">
            <h2 style="color: #e65100; margin-top: 0;">🔥 ALERTA DE INCÊNDIO</h2>
            
            <p style="font-size: 1.1em;">Foram detectados os focos nas distâncias:</p>
            
            {html_lista}
            
            <div style="background: white; padding: 15px; border: 2px solid #ffe0b2; color: #e65100; font-size: 1.1em; border-radius: 6px; margin-top: 15px;">
                <strong>📍 PONTO CRÍTICO:</strong> O mais próximo está a {mais_proximo}.
            </div>
            
            <small style="display:block; margin-top:15px">Fonte: NASA FIRMS - {today}</small>
        </div>
        """
    
    elif "FIRE_SAFE" in status_code:
        return f"""
        <div style="background-color: #e8f5e9; border-left: 6px solid #2e7d32; padding: 25px; border-radius: 8px;">
            <h2 style="color: #2e7d32; margin-top: 0;">✅ ÁREA SEGURA</h2>
            <p>Nenhum foco de calor num raio de 50km em nenhuma direção.</p>
            <small>Fonte: NASA FIRMS - {today}</small>
        </div>
        """

    else:
        return f"<div style='padding:20px; background:#f0f0f0;'>❓ {status_code} - {details}</div>"

HTML_PAGE = """
<!doctype html>
<html lang="pt-br">
<head>
    <meta charset="utf-8">
    <title>BoTexas</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: 'Segoe UI', sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; background-color: #f4f6f8; }
        .container { background: white; padding:60px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
        h1 { color: #d35400; text-align: center; } 
        input, button { width: 100%; padding: 15px; margin-bottom: 15px; border-radius: 6px; border: 1px solid #ccc; font-size: 16px; box-sizing: border-box}
        button { background: #d35400; color: white; border: none; font-weight: bold; cursor: pointer; }
        button:hover { background: #e67e22; }
        label { margin-bottom: 12px}
    </style>
    <script>
        function handleSubmit() {
            var btn = document.querySelector("button");
            if (btn) { btn.disabled = true; btn.textContent = "📡 Analisando múltiplos locais..."; }
        }
    </script>
</head>
<body>
    <div class="container">
        <h1>🛰️BoTexas</h1>
        <p style="text-align:center; color:#666;">Detecção de incêndios</p>
        
        <form method="post" onsubmit="handleSubmit()">
            <label><strong>Sua Localização:</strong></label>
            <input type="text" name="location" placeholder="Ex: Austin, TX" value="{{ location or '' }}" required>
            <button type="submit">Consultar</button>
        </form>

        {% if result %}
        <div style="margin-top: 30px;">
            {{ result|safe }}
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    final_html = ""
    location = ""
    if request.method == "POST":
        location = request.form.get("location", "").strip()
        if location:
            raw = run_browser_use_task(location)
            status, det = raw.split("|", 1) if "|" in raw else (raw, raw)
            final_html = get_message(status, det)
    return render_template_string(HTML_PAGE, result=final_html, location=location)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)