
import base64
import json
import os
from datetime import datetime
from io import BytesIO

import pandas as pd
import streamlit as st
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from openai import OpenAI

st.set_page_config(page_title="Desmestificando ReceItAs", page_icon="📋", layout="wide", initial_sidebar_state="collapsed")

SYSTEM_PROMPT = """
Você é um assistente de transcrição farmacêutica para receitas médicas brasileiras.
Sua função é TRANSCRITIVA, não prescritiva.

Regras obrigatórias:
1. Não invente texto ilegível.
2. Para cada campo, informe confiança entre 0 e 100.
3. Quando houver ambiguidade, apresente até 3 hipóteses.
4. Não confirme dose, indicação, validade jurídica ou dispensação.
5. Marque como "requer_conferencia": true qualquer item com confiança abaixo de 90,
   qualquer medicamento manuscrito, ou qualquer divergência entre nome e concentração.
6. Preserve exatamente unidades como mg, mcg, mL, gotas e comprimidos.
7. A saída deve ser SOMENTE JSON válido, sem markdown.
8. Não tente identificar assinatura por inferência.
9. Dados ausentes devem ser null.

Formato:
{
  "paciente": {"texto": null, "confianca": 0, "alternativas": []},
  "prescritor": {"texto": null, "confianca": 0, "alternativas": []},
  "conselho": {"texto": null, "confianca": 0, "alternativas": []},
  "data": {"texto": null, "confianca": 0, "alternativas": []},
  "tipo_receita_provavel": {"texto": null, "confianca": 0, "alternativas": []},
  "medicamentos": [
    {
      "nome": null,
      "concentracao": null,
      "forma": null,
      "quantidade": null,
      "posologia": null,
      "confianca": 0,
      "alternativas": [],
      "requer_conferencia": true,
      "observacao": null
    }
  ],
  "texto_livre": null,
  "alertas": [],
  "confianca_geral": 0
}
"""

def preprocess_image(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("RGB")
    max_side = 1800
    if max(img.size) > max_side:
        ratio = max_side / max(img.size)
        img = img.resize((int(img.width * ratio), int(img.height * ratio)))
    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageEnhance.Contrast(gray).enhance(1.45)
    gray = ImageEnhance.Sharpness(gray).enhance(1.4)
    return gray.filter(ImageFilter.SHARPEN)

def image_to_data_url(img: Image.Image) -> str:
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=92)
    encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"

def extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("A IA não retornou JSON reconhecível.")
    return json.loads(text[start:end+1])

def analyze_recipe(api_key: str, model: str, img: Image.Image) -> dict:
    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=model,
        input=[
            {
                "role": "system",
                "content": [{"type": "input_text", "text": SYSTEM_PROMPT}],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            "Transcreva esta receita. Analise letra manuscrita com cautela. "
                            "Não valide clinicamente e não complete trechos por adivinhação."
                        ),
                    },
                    {
                        "type": "input_image",
                        "image_url": image_to_data_url(img),
                    },
                ],
            },
        ],
    )
    return extract_json(response.output_text)

def confidence_label(value):
    try:
        value = int(value)
    except Exception:
        value = 0
    if value >= 90:
        return "🟢"
    if value >= 70:
        return "🟡"
    return "🔴"

def empty_result():
    return {
        "paciente": {"texto": None, "confianca": 0, "alternativas": []},
        "prescritor": {"texto": None, "confianca": 0, "alternativas": []},
        "conselho": {"texto": None, "confianca": 0, "alternativas": []},
        "data": {"texto": None, "confianca": 0, "alternativas": []},
        "tipo_receita_provavel": {"texto": None, "confianca": 0, "alternativas": []},
        "medicamentos": [],
        "texto_livre": None,
        "alertas": [],
        "confianca_geral": 0,
    }

st.markdown("""
<div class="app-header">
  <div class="app-logo">📋</div>
  <div>
    <div class="app-title">Desmestificando <span>ReceItAs</span></div>
    <div class="app-subtitle">Leitura assistida de receitas médicas</div>
  </div>
</div>
""", unsafe_allow_html=True)
st.caption("Ferramenta de transcrição assistida. A conferência e a decisão de dispensação continuam sendo do farmacêutico.")

with st.sidebar:
    st.header("Configurações do aplicativo")
    api_key = st.text_input(
        "Chave da API OpenAI",
        value=os.getenv("OPENAI_API_KEY", ""),
        type="password",
        help="A chave fica apenas nesta sessão, salvo se você a definir no arquivo .env.",
    )
    model = st.text_input("Modelo com visão", value=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    st.warning("Não envie dados reais de pacientes sem base legal, controle de acesso e política de retenção adequada.")

st.markdown("""
<style>
.block-container {max-width: 980px; padding-top: 1rem; padding-bottom: 5rem;}
.app-header {display:flex; align-items:center; gap:14px; padding:14px 4px 18px 4px;}
.app-logo {font-size:42px; line-height:1;}
.app-title {font-size:30px; font-weight:800; line-height:1.05;}
.app-title span {letter-spacing:.5px;}
.app-subtitle {font-size:14px; opacity:.72; margin-top:5px;}
div[data-testid="stFileUploader"] {border:2px dashed rgba(128,128,128,.35); border-radius:18px; padding:10px;}
div.stButton > button {min-height:52px; border-radius:14px; font-size:17px; font-weight:700;}
div[data-testid="stCameraInput"] {border-radius:18px; overflow:hidden;}
@media (max-width: 640px) {
  .block-container {padding-left:.8rem; padding-right:.8rem; padding-top:.5rem;}
  .app-title {font-size:24px;}
  .app-logo {font-size:36px;}
  h2, h3 {font-size:20px !important;}
}
</style>
""", unsafe_allow_html=True)

st.subheader("Adicionar receita")
modo = st.radio(
    "Escolha como enviar",
    ["Tirar foto", "Escolher da galeria"],
    horizontal=True,
    label_visibility="collapsed"
)

if modo == "Tirar foto":
    uploaded = st.camera_input("Fotografe a receita inteira, com boa luz e sem sombras")
else:
    uploaded = st.file_uploader(
        "Escolha uma foto da receita",
        type=["jpg", "jpeg", "png", "webp"],
        label_visibility="collapsed"
    )

if uploaded:
    original = Image.open(uploaded)
    processed = preprocess_image(original)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Imagem original")
        st.image(original, use_container_width=True)
    with col2:
        st.subheader("Imagem tratada")
        st.image(processed, use_container_width=True)

    if st.button("Analisar receita", type="primary", use_container_width=True):
        if not api_key:
            st.error("Informe a chave da API para realizar a análise.")
        else:
            with st.spinner("Analisando. Trechos duvidosos serão marcados para conferência..."):
                try:
                    st.session_state["resultado"] = analyze_recipe(api_key, model, processed)
                except Exception as exc:
                    st.error(f"Falha na análise: {exc}")

resultado = st.session_state.get("resultado")

if resultado:
    st.divider()
    geral = resultado.get("confianca_geral", 0)
    st.subheader(f"{confidence_label(geral)} Resultado — confiança geral: {geral}%")

    campos = ["paciente", "prescritor", "conselho", "data", "tipo_receita_provavel"]
    labels = {
        "paciente": "Paciente",
        "prescritor": "Prescritor",
        "conselho": "Conselho profissional",
        "data": "Data",
        "tipo_receita_provavel": "Tipo provável",
    }

    cols = st.columns(2)
    for idx, campo in enumerate(campos):
        item = resultado.get(campo) or {}
        texto = item.get("texto") or "Não identificado"
        conf = item.get("confianca", 0)
        alternativas = item.get("alternativas") or []
        with cols[idx % 2]:
            st.text_input(
                f"{confidence_label(conf)} {labels[campo]} — {conf}%",
                value=str(texto),
                key=f"campo_{campo}",
            )
            if alternativas:
                st.caption("Alternativas: " + " | ".join(map(str, alternativas)))

    st.subheader("Medicamentos")
    medicamentos = resultado.get("medicamentos") or []
    if not medicamentos:
        st.warning("Nenhum medicamento foi identificado.")
    else:
        rows = []
        for i, med in enumerate(medicamentos, start=1):
            rows.append(
                {
                    "Item": i,
                    "Status": confidence_label(med.get("confianca", 0)),
                    "Medicamento": med.get("nome"),
                    "Concentração": med.get("concentracao"),
                    "Forma": med.get("forma"),
                    "Quantidade": med.get("quantidade"),
                    "Posologia": med.get("posologia"),
                    "Confiança": med.get("confianca"),
                    "Conferir": "SIM" if med.get("requer_conferencia", True) else "NÃO",
                    "Alternativas": " | ".join(map(str, med.get("alternativas") or [])),
                    "Observação": med.get("observacao"),
                }
            )
        df = pd.DataFrame(rows)
        edited = st.data_editor(df, use_container_width=True, hide_index=True, num_rows="dynamic")

        confirmacao = st.checkbox(
            "Confirmo que revisei a imagem original e corrigi todos os campos necessários."
        )

        alertas = resultado.get("alertas") or []
        if alertas:
            st.subheader("Alertas")
            for alerta in alertas:
                st.warning(str(alerta))

        export = {
            "gerado_em": datetime.now().isoformat(timespec="seconds"),
            "status": "CONFERIDO_PELO_FARMACEUTICO" if confirmacao else "PENDENTE_DE_CONFERENCIA",
            "campos": {
                campo: st.session_state.get(f"campo_{campo}", "")
                for campo in campos
            },
            "medicamentos": edited.to_dict(orient="records"),
            "resultado_original_ia": resultado,
        }

        st.download_button(
            "Baixar análise em JSON",
            data=json.dumps(export, ensure_ascii=False, indent=2),
            file_name="analise_receita.json",
            mime="application/json",
            disabled=not confirmacao,
            use_container_width=True,
        )

    with st.expander("Texto livre identificado"):
        st.write(resultado.get("texto_livre") or "Não disponível.")

    with st.expander("JSON bruto da análise"):
        st.json(resultado)
