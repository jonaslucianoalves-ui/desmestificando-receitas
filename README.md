
# Desmestificando ReceItAs — MVP

Programa experimental para transcrição assistida de receitas médicas digitadas ou manuscritas.

## O que faz

- Recebe JPG, PNG ou WEBP.
- Melhora contraste e nitidez.
- Envia a imagem para um modelo multimodal.
- Extrai paciente, prescritor, data, medicamentos, concentração, quantidade e posologia.
- Mostra confiança e alternativas.
- Obriga conferência humana antes de exportar o resultado.

## Instalação no Windows

1. Instale o Python 3.11 ou superior.
2. Extraia esta pasta.
3. Clique duas vezes em `instalar.bat`.
4. Depois clique em `iniciar.bat`.
5. O navegador abrirá o programa.
6. Informe sua chave da API OpenAI na barra lateral.

Também é possível criar um arquivo `.env` a partir de `.env.exemplo`.

## Segurança

Este MVP não é dispositivo médico nem substitui análise farmacêutica. Não deve liberar dispensação automaticamente.

Antes de uso com dados reais:
- implemente autenticação;
- criptografe dados em repouso e trânsito;
- estabeleça política de retenção e descarte;
- registre acessos e alterações;
- formalize base legal e controles de LGPD;
- avalie contrato e política de tratamento de dados do provedor utilizado;
- execute validação com amostra representativa de receitas.

## Execução manual

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Observação

O modelo padrão fica configurado em `.env`. Caso sua conta não tenha acesso a ele, substitua por outro modelo com capacidade de visão disponível na sua conta.


## Uso no celular

Para abrir no celular, o aplicativo precisa ser publicado em um servidor.

Opções práticas:

1. Streamlit Community Cloud.
2. Render.
3. Railway.
4. Servidor próprio.

Depois de publicado, abra o endereço no Chrome do celular e use:

Menu ⋮ → Adicionar à tela inicial

Assim ele aparecerá como um aplicativo no Android.
