# swim-video-engine

Motor de processamento de video para uma plataforma de analise tecnica de
natacao assistida por IA.

O n8n deve apenas orquestrar a chamada HTTP. Este servico valida o video,
executa FFprobe/FFmpeg, extrai e seleciona frames, chama a API da OpenAI com
entrada multimodal, valida o JSON retornado e devolve somente o JSON final.

## Stack

- Python 3.12
- FastAPI
- Uvicorn
- FFmpeg e FFprobe
- Docker e Docker Compose
- OpenAI SDK oficial
- Pydantic

## Arquitetura

```text
n8n
  |
  | HTTP POST multipart/form-data
  v
swim-video-engine
  |-- valida video
  |-- FFprobe
  |-- FFmpeg
  |-- selecao de frames
  |-- chamada OpenAI
  |-- valida resposta JSON
  `-- retorna JSON
```

## Estrutura

```text
app/
  api/          Camada HTTP
  services/     Orquestracao de caso de uso
  processors/   Validacao de video, FFprobe, FFmpeg e selecao de frames
  clients/      Cliente OpenAI
  prompts/      Prompt mestre
  knowledge/    Motor de analise, educativos e regras tecnicas
  schemas/      Contrato JSON/Pydantic da resposta
  utils/        Logging e subprocessos
```

## Endpoint

`POST /v1/analyze`

Content type: `multipart/form-data`

Campos:

- `video`: arquivo de video
- `frame_count`: quantidade final de frames enviados para o modelo
- `model`: modelo OpenAI com suporte a imagem e structured outputs
- `temperature`: temperatura da chamada

Exemplo:

```bash
curl -X POST http://localhost:8000/v1/analyze \
  -F "video=@/path/to/swim.mp4" \
  -F "frame_count=8" \
  -F "model=gpt-5.6" \
  -F "temperature=0.2"
```

Resposta: somente o JSON validado pelo schema `AnalysisResponse`.

## Configuracao

Copie `.env.example` para `.env` e defina `OPENAI_API_KEY`.

Variaveis principais:

- `OPENAI_API_KEY`
- `OPENAI_DEFAULT_MODEL`
- `MAX_UPLOAD_SIZE_MB`
- `MAX_DURATION_SECONDS`
- `DEFAULT_FRAME_COUNT`
- `MAX_FRAME_COUNT`
- `OPENAI_TIMEOUT_SECONDS`
- `OPENAI_MAX_OUTPUT_TOKENS`
- `LOG_LEVEL`

## Execucao local

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

FFmpeg e FFprobe precisam estar instalados no host.

## Docker

```bash
docker compose up --build -d
```

O Compose foi preparado para Portainer com:

- usuario nao-root no container
- filesystem `read_only`
- `tmpfs` em `/tmp`
- `cap_drop: ALL`
- `no-new-privileges`
- limite de memoria e CPU
- healthcheck

## Healthchecks

- `GET /health`: processo da API esta vivo
- `GET /ready`: verifica disponibilidade de `ffmpeg` e `ffprobe`

## Persistencia

O servico nao persiste videos, frames ou resultados.

Cada requisicao usa um diretorio temporario em `TMP_ROOT`. O diretorio e todo o
conteudo sao removidos ao final da requisicao, inclusive em caso de erro.

## Evolucao prevista

Os pontos de extensao ja estao separados para receber:

- OpenCV
- MediaPipe
- deteccao automatica do melhor trecho
- validacao automatica de qualidade do video
- comparacao entre videos
- suporte a outros estilos de nado

## Testes

```bash
pytest
```

Os testes atuais cobrem o seletor de frames e o contrato Pydantic da resposta.

