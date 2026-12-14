# Jornada do Meio — Geração Assíncrona de Imagens com RabbitMQ, Django, React e Google Colab

Projeto prático da disciplina de Sistemas Distribuídos (**Projeto MOM – Middleware Orientado a Mensagens**), implementando Filas de Mensagens.

---

## 1. Descrição do Estudo de Caso

O sistema é uma **réplica do Midjourney**: uma aplicação web onde usuários se cadastram, fazem login e enviam prompts (`/imagine ...`) para gerar **imagens** e **vídeos** usando modelos abertos do Hugging Face executados em GPU na nuvem via **Google Colab Pro**.

Como a inferência de modelos generativos em GPU é uma tarefa pesada e demorada (vários segundos por imagem), processar o pedido de forma síncrona na requisição HTTP travaria o servidor web, geraria *timeouts* e impediria atender múltiplos usuários simultaneamente.

Para resolver esse problema de forma distribuída e assíncrona, foi utilizado um **broker de mensagens RabbitMQ** com uma fila durável (`image_generation_jobs`):

```text
[React Client] --HTTP--> [Django API Gateway (Produtor)]
                                  |
                                  | publica JSON persistente
                                  v
                     [RabbitMQ: image_generation_jobs]
                           /                  \
                          / (prefetch=1)       \ (prefetch=1)
                         v                      v
               [Worker 1 (Consumidor)]   [Worker 2 (Consumidor)]
                         \                      /
                          \----HTTP POST-------/
                                  v
                 [Google Colab GPU (FLUX.1-schnell + Wan2.1)]
```

1. O **Cliente React** envia o prompt para o **Backend Django (Produtor)**.
2. O **Django** registra o job no banco de dados com status `QUEUED`, publica uma mensagem persistente na fila `image_generation_jobs` no **RabbitMQ** e responde imediatamente ao usuário.
3. **Dois ou mais Consumidores** escutam a mesma fila simultaneamente.
4. **Cada mensagem é entregue a apenas um consumidor**, que envia o prompt para a GPU do Google Colab, salva a imagem gerada no backend e envia o `ACK` ao RabbitMQ.
5. Caso um consumidor seja interrompido durante o processamento ou fique offline, a mensagem não confirmada é automaticamente reenfileirada e assumida por outro consumidor ativo, sem perda de pedidos.

---

## 2. Justificativa da Escolha do Paradigma (Filas de Mensagens)

Foi escolhida a **Opção A – Filas de Mensagens (Ponto-a-Ponto)** com o padrão *Competing Consumers* (consumidores concorrentes). Nesse estudo de caso, cada pedido de geração de imagem representa uma tarefa custosa em GPU que deve ser executada **exatamente uma vez** por um único worker disponível.

Usar filas garante:
- **Processamento exclusivo:** cada prompt é consumido por apenas um worker, evitando desperdício de GPU com gerações duplicadas.
- **Balanceamento de carga natural:** novos workers podem ser iniciados para dividir a carga de trabalho automaticamente.
- **Tolerância a falhas e amortecimento de picos:** se um worker cair ou se houver um pico de prompts, as mensagens permanecem seguras na fila durável do RabbitMQ até serem processadas e confirmadas (`ACK`).

---

## 3. Estrutura do Projeto

```text
chatbot/
├── docker-compose.yml              # Broker RabbitMQ + Management UI (porta 15672)
├── .env.example                    # Variáveis de ambiente compartilhadas
├── backend/                        # Django + DRF (Cadastro/Login + Produtor RabbitMQ)
├── worker/                         # Consumidores Python (pika) que chamam a GPU do Colab
├── colab/
│   └── midjourney_colab_gpu.ipynb  # Notebook Google Colab com FLUX.1-schnell + Wan2.1 + FastAPI + Cloudflared
├── frontend/                       # Cliente React + Vite
└── README.md
```

---

## 4. Instruções de Execução (Tudo via Docker)

### Pré-requisitos
- **Docker Desktop** em execução
- Conta no **Google Colab Pro** (GPU A100 ou L4)

---

### Passo 1 — Subir o Modelo no Google Colab

1. Abra o [Google Colab](https://colab.research.google.com/) e faça upload de `colab/midjourney_colab_gpu.ipynb`.
2. Em **Ambiente de execução → Alterar o tipo de ambiente de execução**, selecione **GPU A100** (ou **L4**).
3. Execute todas as células em ordem e copie a URL pública exibida no final (ex.: `https://xxxxx.trycloudflare.com`).
4. Cole essa URL em `COLAB_API_URL=` no arquivo `.env` na raiz do projeto.

---

### Passo 2 — Subir toda a stack com um único comando

Na raiz do projeto:

```powershell
docker compose up --build
```

Isso sobe automaticamente:
- **RabbitMQ (Broker):** `http://localhost:15672` (usuário `guest` / senha `guest`)
- **Backend Django (Produtor):** `http://localhost:8000`
- **Consumidor 1 (`worker-1`)** e **Consumidor 2 (`worker-2`)** conectados na fila `image_generation_jobs`
- **Frontend React:** `http://localhost:5173`

Para acompanhar apenas os logs do produtor e dos 2 consumidores em outro terminal:
```powershell
docker compose logs -f backend worker-1 worker-2
```

Para derrubar um consumidor ao vivo durante a apresentação (simulando falha):
```powershell
docker compose stop worker-1
```

Para religar o consumidor:
```powershell
docker compose start worker-1
```

Para encerrar tudo:
```powershell
docker compose down
```

