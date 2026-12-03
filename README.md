# EcoFit · Backend

Backend do EcoFit, também identificado como **BB Massoterapia AI** na API e no repositório. O projeto organiza a oferta de sessões de massoterapia para colaboradores do Banco do Brasil. O aplicativo permite consultar vagas, reservar e cancelar sessões próprias. A administração mantém a agenda e os cadastros. Os agentes ajudam no agendamento em linguagem natural e oferecem orientações gerais de bem-estar.

<img width="1632" height="806" alt="Imagem de apresentação do projeto EcoFit" src="https://github.com/user-attachments/assets/1048c2b3-e08b-406b-a8d4-ca98433a7235" />

![Python 3.12.5 no Render](https://img.shields.io/badge/Python-3.12.5-3776AB)
![FastAPI 0.116.1](https://img.shields.io/badge/FastAPI-0.116.1-009688)
![API 0.3.0](https://img.shields.io/badge/API-0.3.0-293DCA)

[API](https://bb-massoterapia-ai.onrender.com) · [Swagger](https://bb-massoterapia-ai.onrender.com/docs) · [OpenAPI](https://bb-massoterapia-ai.onrender.com/openapi.json) · [Aplicativo mobile](https://github.com/WesleyTelles/frontend-bb-massoterapia)

## Índice

- [Estado da entrega](#estado-da-entrega)
- [Funcionalidades e perfis](#funcionalidades-e-perfis)
- [Stack e arquitetura](#stack-e-arquitetura)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Regras de negócio](#regras-de-negócio)
- [Agenda automática](#agenda-automática)
- [Agendamento direto e inteligente](#agendamento-direto-e-inteligente)
- [Banco de dados e migrations](#banco-de-dados-e-migrations)
- [Endpoints](#endpoints)
- [Exemplos da API](#exemplos-da-api)
- [Execução local](#execução-local)
- [Segurança e privacidade](#segurança-e-privacidade)
- [Testes](#testes)
- [Demonstração no Swagger](#demonstração-no-swagger)
- [Integração com o aplicativo](#integração-com-o-aplicativo)
- [Deploy e operação](#deploy-e-operação)
- [Limitações e evolução](#limitações-e-evolução)
- [Equipe e contexto acadêmico](#equipe-e-contexto-acadêmico)
- [Documentação complementar](#documentação-complementar)

## Estado da entrega

| Situação | Evidência |
| --- | --- |
| Contrato publicado | Em 3 de dezembro de 2026, o OpenAPI público v0.3.0 apresentou os mesmos 25 caminhos, 30 operações e componentes do código local da `main` (`d031bdc`). Inclui reserva direta, cancelamento próprio, chat e bem-estar. |
| Serviços públicos consultados | `GET /health`, `/health/db`, `/ready`, `/docs` e `/openapi.json` responderam HTTP 200 no momento da consulta. |
| Alterações locais de API | A comparação do OpenAPI não mostrou rotas locais adicionais. O contrato HTTP por si só não identifica a revisão implantada de lógica interna, como o reconhecimento de datas no chat. |
| Aplicativo | A branch `feature/ecofit-experiencia-agendamento` (`444e5df`) consome a reserva direta, o histórico, o cancelamento próprio e os agentes. |
| Experimental ou fora do escopo | Cancelamento textual permanece na branch `feature/langgraph-cancelamento`. Remarcação dedicada ainda não tem contrato na API atual. |

## Funcionalidades e perfis

| Área | Funcionalidades |
| --- | --- |
| Contas | Login por e-mail e senha, token JWT, identidade da sessão e provisionamento administrativo de contas individuais |
| Agenda | Geração automática, consulta de vagas, criação administrativa de lotes e bloqueios de dias ou intervalos |
| Sessões | Reserva manual ou conversacional, histórico, cancelamento próprio e atualização administrativa de status |
| Agentes | Recepção para consultar, selecionar e confirmar horários e agente de bem-estar com orientações gerais |
| Operação | Leitura agregada da agenda, diagnóstico da API e do banco e verificação de prontidão |

| Ação | Colaborador | Administrador |
| --- | --- | --- |
| Consultar identidade e vagas | Própria identidade e vagas disponíveis | Própria identidade e vagas disponíveis |
| Consultar cadastro e reservas | Próprio cadastro e reservas | Cadastros e reservas de todos. `/agendamentos/me` exige vínculo próprio |
| Reservar | Para o próprio vínculo ativo | Pode indicar o colaborador no corpo conforme o contrato |
| Cancelar | Própria sessão em `/agendamentos/{agendamento_id}/cancelar` | Atualização administrativa em `/agendamentos/{agendamento_id}/status` |
| Concluir ou registrar falta | — | Atualização administrativa de status |
| Gerenciar contas, disponibilidades e bloqueios | — | Cadastro/provisionamento, criação de disponibilidades, sincronização e gestão de bloqueios |
| Usar chat e bem-estar | Sim | Sim. A confirmação no chat exige um colaborador definido |

`admin` e `colaborador` são os únicos perfis JWT reconhecidos pela API. `massoterapeutas` é uma entidade de referência com rotas de cadastro e consulta. A leitura operacional `/agenda/atendimentos` usa `X-Agenda-Key` e retorna somente dados agregados. A antiga terceirizada permanece no histórico de migrations e registros inativos.

## Stack e arquitetura

| Tecnologia | Responsabilidade |
| --- | --- |
| Python 3.12.5 no Render, FastAPI 0.116.1 e Uvicorn 0.35.0 | Runtime, aplicação ASGI, rotas HTTP e Swagger/OpenAPI |
| Pydantic | Validação de requisições, respostas HTTP e envelopes das RPCs. A versão é resolvida pelas dependências |
| Supabase SDK 2.x e PostgreSQL | Data API, chamadas RPC, persistência e integridade transacional |
| LangGraph 1.x e `langchain-google-genai` 2.x | Grafo de criação e chamadas controladas ao Google Gemini |
| PyJWT 2.x e `pwdlib[argon2]` | Emissão e verificação de JWT e hash de senhas |
| `holidays`, `zoneinfo` e `tzdata` | Calendário nacional e conversão de datas de Brasília |
| `pytest` 8.x, HTTPX/TestClient e psycopg 3 opcional | Testes de contrato, regressão e transações em PostgreSQL |
| Render | Hospedagem do processo da API conforme o Blueprint |

Os pins e intervalos estão nos [requisitos da aplicação](requirements.txt) e nos [requisitos de teste PostgreSQL](requirements-postgres-test.txt).

```mermaid
flowchart TD
  Mobile["EcoFit mobile · React Native / Expo / TypeScript"] -->|"HTTPS REST · Bearer JWT"| API["FastAPI · rotas e schemas"]
  API --> Auth["Autenticação JWT, perfis e vínculo"]
  Auth --> Direto["Rotas REST · vagas, reserva, histórico e cancelamento"]
  Auth --> Chat["Chat · recepção e contexto da sessão"]
  Auth --> Bem["Agente de bem-estar"]
  Auth --> Grafo["LangGraph · criação estruturada ou textual"]
  Chat -->|"Consulta de vagas"| Servicos["Serviços de negócio compartilhados"]
  Chat -->|"Seleção e confirmação"| Grafo
  Chat -->|"Orientação"| Bem
  Chat -.->|"Classificação complementar"| Gemini["Google Gemini"]
  Grafo -.->|"Interpretação de texto no endpoint do grafo"| Gemini
  Bem -.->|"Orientação contextual validada"| Gemini
  Direto --> Servicos
  Grafo --> Servicos
  Auth --> Repo["Repositories · SDK Supabase"]
  Servicos --> Repo
  Repo --> DB["Supabase / PostgreSQL · RPCs, locks e constraints"]
  Leitura["Leitura agregada · X-Agenda-Key"] --> Repo
```

O FastAPI publica contratos Pydantic e aplica as dependências de autorização nas rotas. Os serviços organizam as operações e traduzem erros de negócio. Os repositories encapsulam consultas e chamadas à Data API. A reserva e o cancelamento dependem de RPCs transacionais do PostgreSQL. O app oferece um canal direto quando o colaborador prefere escolher com o calendário ou quando a IA está indisponível.

O LangGraph separa interpretação, pré-validação e execução. O Gemini pode classificar mensagens, interpretar uma solicitação textual e gerar orientação contextual sob validação. A escolha final de uma vaga pelos fluxos de reserva passa pela mesma função transacional, com verificação de disponibilidade sob lock.

## Estrutura do repositório

```text
app/
  main.py                    FastAPI, CORS, ciclo de vida e saúde
  api/router.py              Registro das rotas expostas
  api/routes/                Endpoints REST e autorização
  core/                      Configuração, datas, JWT e senhas
  schemas/                   Contratos Pydantic
  services/                  Contas, agenda, disponibilidade e reservas
  database/repositories/     Consultas e RPCs via Supabase
  graphs/agendamento/        Estados, nós e condições da criação com LangGraph
  agents/                    Recepção, bem-estar, orquestração e interpretador
  llm/                       Classificação complementar via Gemini
  memory/                    Contexto temporário do chat
database/
  schema.sql                 Schema base
  auth_schema.sql            Schema inicial de contas
  migrations/                Evolução ordenada 001–008
docs/                        Guias de integração e repasse
tests/                       Testes HTTP, regras, agentes e PostgreSQL opcional
.env.example                 Configuração de exemplo
render.yaml                  Blueprint do Render
requirements*.txt            Dependências
```

## Regras de negócio

- Um lote de disponibilidade representa data, intervalo e capacidade. Cada vaga física tem um UUID próprio. O agendamento usa `horario_id` e `colaborador_id`. A referência a massoterapeuta é opcional nos registros históricos e fica fora da entrada de criação direta.
- O intervalo mínimo é de **15 dias entre datas** de sessões `AGENDADO` ou `CONCLUIDO` da mesma pessoa. O banco verifica tanto as datas anteriores quanto as posteriores à solicitação. `CANCELADO` e `FALTOU` ficam fora do cálculo.
- O PostgreSQL serializa disputas com locks e reforça a integridade com restrição de exclusão GiST e índice único parcial por vaga. A RPC revalida a disponibilidade no momento da escrita. Uma falha não deixa a vaga ocupada sem reserva.
- A sessão `AGENDADO` pode ser cancelada, concluída ou marcada como falta. Um estado final aceita somente repetição do próprio status. Cancelar preserva o registro no histórico e devolve a vaga física na mesma transação. A view ainda aplica calendário, bloqueios e horário. Repetir o cancelamento antigo preserva uma eventual reserva nova daquela vaga.

| Operação | Reenvio |
| --- | --- |
| Criar reserva | O contrato dispensa chave. Uma tentativa duplicada recebe conflito em vez de criar outra reserva |
| Cancelar sessão própria ou atualizar status | Repetir o mesmo estado retorna o registro persistido |
| Confirmar seleção no chat | Repetir a confirmação na sessão que ainda mantém o resultado retorna a reserva confirmada |
| Criar lote ou bloqueio | Envie `chave_idempotencia` UUID no JSON. A mesma chave e o mesmo conteúdo reaproveitam o resultado. A mesma chave com conteúdo diferente conflita |
| Sincronizar agenda | Reaproveita as disponibilidades conforme cobertura, sem reinicializar a ocupação existente |

## Agenda automática

O fuso efetivamente usado é **`America/Sao_Paulo`**, definido no código Python e no SQL. A janela inclui hoje e os 30 dias seguintes, totalizando 31 datas corridas.

| Período | Sessões de 30 minutos |
| --- | --- |
| Manhã | 09h40–10h10; 10h10–10h40; 10h40–11h10; 11h10–11h40 |
| Intervalo | Sem atendimento de 11h40 a 13h00 |
| Tarde | 13h00–13h30; 13h30–14h00; 14h00–14h30; 14h30–15h00; 15h00–15h30; 15h30–16h00 |

São dez intervalos por dia elegível, inicialmente com uma vaga por intervalo. `AGENDA_CAPACIDADE` aceita de 1 a 500 para **novos lotes**. Alterar a variável não redimensiona lotes existentes. No dia atual, o gerador não cria sessões já iniciadas.

### Feriados e exceções

Atendimento de segunda a sexta-feira, exceto feriados nacionais do Brasil calculados por `holidays`, categoria `PUBLIC`, sem subdivisão estadual, compensações ou pontos facultativos automáticos.

Feriados estaduais, municipais e institucionais podem ser representados por **bloqueios administrativos de dia inteiro**. Não há importador regional nem cadastro tipado de feriados locais. Não edite `calendario_atendimento.feriado` para registrar exceções locais: a sincronização recalcula esse campo a partir do calendário nacional.

Um bloqueio pode abranger o dia ou um intervalo semiaberto. Um bloqueio encerrado às 10h10 não afeta uma sessão iniciada às 10h10. Os registros persistem após novas gerações e cancelamentos. `DELETE /horarios/bloqueios/{bloqueio_id}` apenas os inativa. Nenhum bloqueio cancela automaticamente reservas anteriores. O administrador precisa avaliar os atendimentos afetados.

### Sincronização e prontidão

O lifespan inicia a sincronização em segundo plano. O worker verifica a necessidade de recuperação em intervalos de até cerca de um minuto, renova a agenda a cada hora e na mudança de dia. Reexecuções são idempotentes e permitem operar sem cadastro diário de horários.

A primeira sincronização só marca a agenda pronta após a RPC `verificar_prontidao_agenda` confirmar calendário e cobertura efetiva dos intervalos no banco. Fins de semana, feriados, bloqueios e sessões já iniciadas não são exigidos como vagas novas. A verificação também aceita a cobertura por lotes legados conforme a política de preservação.

A prontidão é exigida por `/ready`, pela criação de disponibilidades e pela criação de reservas, inclusive na confirmação pelo chat. Falhas de verificação devolvem **503** enquanto o processo continua disponível para diagnóstico.

Se o Render suspender a instância, não há manutenção da janela enquanto o processo estiver parado. Ao inicializar novamente, a prontidão é reiniciada e a janela é recomposta antes de aceitar novas reservas. Se o worker estiver desativado, execute a sincronização administrativa para atingir a prontidão.

## Agendamento direto e inteligente

| Canal | Como funciona | Uso de IA |
| --- | --- | --- |
| Direto | Consulta em `GET /horarios`, reserva em `POST /agendamentos`, histórico em `/agendamentos/me` e cancelamento próprio pelo ID | As operações funcionam sem Gemini e sem LangGraph |
| Conversacional | `POST /chat` identifica a intenção, consulta vagas reais e guarda as opções antes da seleção e confirmação | Classificação complementar quando necessária. A confirmação usa o grafo com a vaga já selecionada |
| Grafo por requisição | `POST /graph/agendamentos` exige `colaborador_id` e aceita uma vaga por `horario_id` ou uma solicitação por `mensagem` | O caminho textual usa Gemini com até 40 grupos de vagas consultadas. O caminho estruturado usa o ID informado |

Os endpoints REST e do grafo verificam quem pode reservar para o vínculo indicado. A criação termina em `criar_agendamento_transacional`. Na rota de cancelamento próprio, o servidor obtém o vínculo pelo JWT, confere a propriedade e usa `atualizar_status_agendamento`. O POST de cancelamento recebe apenas o UUID no caminho e retorna `AgendamentoResponse` com `status: CANCELADO` em HTTP 200.

### Recepção e agendamento

```mermaid
flowchart LR
  Turno["Mensagem e sessão"] --> Guardas["Identificação de risco e interpretação"]
  Guardas -->|"Saúde sensível"| Segura["Resposta segura"]
  Guardas -->|"Bem-estar"| Bem["Agente de bem-estar"]
  Guardas -->|"Agendamento"| Data{"Data suficiente?"}
  Data -->|"Não"| Pedir["Pedir informação"]
  Data -->|"Sim"| Consultar["Consultar vagas reais"]
  Consultar --> Opcoes["Oferecer até cinco opções"]
  Opcoes --> Escolha["Selecionar e confirmar no chat"]
  Escolha --> Grafo["LangGraph com horário definido"]
  Grafo --> RPC["RPC de criação com validação transacional"]
  RPC --> Estado["Reserva confirmada ou conflito"]
```

A recepção combina reconhecimento local, classificação complementar via Gemini e fallback determinístico. O fluxo atual consulta para **hoje**, **amanhã** ou uma **data explícita** em formatos como `DD/MM/AAAA` e `AAAA-MM-DD`. O extrator e o resolvedor reconhecem dias da semana, mas o orquestrador pede uma data suficiente antes de consultar. Use uma data explícita quando o dia da semana sozinho não completar o contexto. Quando há hora ou período reconhecidos, a busca filtra as vagas daquele dia.

O `session_id` é um UUID associado ao solicitante autenticado e ao colaborador da conversa. A sessão fica em memória do processo, com limite de mil contextos e TTL de inatividade de 30 minutos por padrão. Expiração reinicia o contexto. Reinício do processo pode exigir uma nova conversa. O servidor rejeita IDs de outro usuário e mudança de colaborador em uma sessão existente. Recusar a seleção em andamento descarta a escolha pendente. Reservas confirmadas são canceladas pela API direta ou por um administrador.

### Agente de bem-estar

O agente oferece orientações gerais de pré e pós-massagem, ergonomia, hidratação, descanso, relaxamento e bem-estar geral. Sinais de alerta, pedidos fora do limite profissional e assuntos fora do escopo recebem respostas adequadas à categoria, com encaminhamento quando aplicável. O serviço complementa orientação geral e não substitui avaliação, diagnóstico ou prescrição por profissional habilitado.

Guardrails locais antecedem o provedor para casos reconhecidos. A saída do Gemini é validada por schema, categorias e filtros de segurança. Indisponibilidade, timeout ou saída inadequada acionam fallback determinístico. A chamada contextual limita a saída a 700 tokens. `/agents/bem-estar` aceita uma mensagem por chamada e retorna `categoria`, `permitido`, `mensagem` e `encaminhamento`. Os detalhes de funcionamento e os resultados históricos de integração estão no [guia de bem-estar](database/README_bem_estar.md).

## Banco de dados e migrations

O banco usa o schema `public`. A view `vagas_agenda` calcula disponibilidade efetiva por calendário, bloqueios, horário e ocupação. O diagrama mostra chaves e vínculos físicos relevantes. Calendário e bloqueios se relacionam com a agenda pela lógica de data e intervalo nas consultas.

```mermaid
erDiagram
    COLABORADORES o|--o| USUARIOS : "vincula conta"
    COLABORADORES ||--o{ AGENDAMENTOS : "realiza"
    DISPONIBILIDADES ||--o{ HORARIOS_DISPONIVEIS : "agrupa vagas"
    HORARIOS_DISPONIVEIS ||--o{ AGENDAMENTOS : "mantém histórico"
    MASSOTERAPEUTAS o|--o{ DISPONIBILIDADES : "referência opcional"
    MASSOTERAPEUTAS o|--o{ HORARIOS_DISPONIVEIS : "referência opcional"
    MASSOTERAPEUTAS o|--o{ AGENDAMENTOS : "referência opcional"
    USUARIOS ||--o{ USUARIOS_AGENDA_LOTES : "vínculo legado"
    DISPONIBILIDADES ||--o{ USUARIOS_AGENDA_LOTES : "lote legado"

    COLABORADORES {
      uuid id PK
    }
    USUARIOS {
      uuid id PK
      uuid colaborador_id FK, UK
    }
    MASSOTERAPEUTAS {
      uuid id PK
    }
    DISPONIBILIDADES {
      uuid id PK
      uuid massoterapeuta_id FK
      uuid chave_idempotencia
    }
    HORARIOS_DISPONIVEIS {
      uuid id PK
      uuid disponibilidade_id FK
      uuid massoterapeuta_id FK
      int numero_vaga
    }
    AGENDAMENTOS {
      uuid id PK
      uuid colaborador_id FK
      uuid horario_id FK
      uuid massoterapeuta_id FK
      varchar status
    }
    CALENDARIO_ATENDIMENTO {
      date data PK
      boolean feriado
    }
    BLOQUEIOS_AGENDA {
      uuid id PK
      date data
      boolean ativo
    }
    USUARIOS_AGENDA_LOTES {
      uuid usuario_id PK, FK
      uuid disponibilidade_id PK, FK
    }
```

A migration 006 desativou o acesso da terceirizada e restringiu o acesso às estruturas legadas. As funções PostgreSQL centralizam a reserva, a atualização de status, a criação de disponibilidade, os bloqueios, a geração e a prontidão. O contexto conversacional fica em memória e as reservas confirmadas ficam em `agendamentos`.

| Migration | Finalidade |
| --- | --- |
| [001](database/migrations/001_usuarios_colaborador_vinculo.sql) | Exigir vínculo para usuário colaborador e validar contas preexistentes |
| [002](database/migrations/002_agendamentos_transacionais.sql) | Reserva/status transacionais, unicidade parcial e exclusão do intervalo de 15 dias com `btree_gist` |
| [003](database/migrations/003_disponibilidade_sem_profissional.sql) | Lotes/capacidade, migração do legado, profissional opcional e criação idempotente de disponibilidade |
| [004](database/migrations/004_acesso_terceirizada.sql) | Etapa histórica de acesso institucional, necessária no encadeamento de upgrade. Retirada pela 006 |
| [005](database/migrations/005_seguranca_permissoes.sql) | ACLs privadas, grants explícitos, RLS e restrição de colunas/execução |
| [006](database/migrations/006_remover_terceirizada.sql) | Inativar contas legadas da terceirizada sem apagá-las, impedir novas/reativação e remover suas RPCs |
| [007](database/migrations/007_agenda_automatica.sql) | Calendário, bloqueios, geração, leitura agregada, view efetiva, triggers e ordenação de locks |
| [008](database/migrations/008_prontidao_agenda.sql) | Verificação de calendário/cobertura real para prontidão operacional |

Em um banco **novo e vazio**, siga a sequência [schema.sql](database/schema.sql) → [auth_schema.sql](database/auth_schema.sql) → 001 → 002 → 003 → 004 → 005 → 006 → 007 → 008.

Para um banco **existente**, inventarie o que já foi aplicado e execute apenas as etapas pendentes, na ordem. Se estiver atualizado até 005, o próximo conjunto é 006 → 007 → 008. Não reaplique scripts iniciais, a 002 após a 003 ou a 005 após a 006: definições antigas podem substituir regras atuais ou depender de RPCs removidas. [rpc_agendamentos.sql](database/rpc_agendamentos.sql) não é um passo adicional de instalação após as migrations.

São necessários PostgreSQL 15 ou superior para a view `security_invoker`, autoridade sobre os objetos da aplicação, criação dos objetos/extensões requeridos e `service_role` com privilégios adequados. O schema inicial declara `pgcrypto` e `btree_gist`. A 002 utiliza `btree_gist`. A 007 não exige `pg_cron` nem nova extensão.

Antes de atualizar, execute manualmente os diagnósticos apropriados em ambiente controlado e revise o resultado. Cada migration tem sua própria transação. Uma falha preserva as etapas já confirmadas. Corrija conflitos existentes por decisão operacional, sem apagar histórico para contornar constraints.

A versão de código que exige prontidão depende da 008. Não publique/inicie essa versão em banco incompleto. Consulte o [guia da agenda](database/README_agenda_automatica.md) para isolamento, preflight e recuperação.

## Endpoints

### Operação e diagnóstico

| Método | Endpoint | Descrição | Autenticação | Perfil autorizado |
| --- | --- | --- | --- | --- |
| GET | `/` | Identificação da API | Pública | — |
| GET | `/health` | Saúde básica do processo | Pública | — |
| GET | `/health/db` | Consulta simples ao banco | Pública | — |
| GET | `/ready` | Prontidão efetiva da agenda | Pública | — |

### Autenticação e contas

| Método | Endpoint | Descrição | Autenticação | Perfil autorizado |
| --- | --- | --- | --- | --- |
| POST | `/auth/login` | Autenticar por e-mail/senha | Pública | — |
| GET | `/auth/me` | Identidade autenticada | Bearer JWT | `admin` e `colaborador` |
| POST | `/auth/colaboradores` | Provisionar conta de colaborador | Bearer JWT | admin |

### Colaboradores e massoterapeutas

| Método | Endpoint | Descrição | Autenticação | Perfil autorizado |
| --- | --- | --- | --- | --- |
| GET | `/colaboradores` | Listar cadastros | Bearer JWT | admin |
| POST | `/colaboradores` | Cadastrar colaborador | Bearer JWT | admin |
| GET | `/colaboradores/{colaborador_id}` | Consultar cadastro | Bearer JWT | admin ou próprio colaborador |
| GET | `/massoterapeutas` | Listar profissionais de referência | Bearer JWT | admin/colaborador |
| POST | `/massoterapeutas` | Cadastrar profissional | Bearer JWT | admin |
| GET | `/massoterapeutas/{massoterapeuta_id}` | Consultar profissional | Bearer JWT | admin/colaborador |

### Horários, bloqueios e leitura operacional

| Método | Endpoint | Descrição | Autenticação | Perfil autorizado |
| --- | --- | --- | --- | --- |
| GET | `/horarios` | Consultar vagas efetivas | Bearer JWT | admin/colaborador |
| POST | `/horarios` | Criar lote compatível com calendário | Bearer JWT | admin com agenda pronta |
| GET | `/horarios/{horario_id}` | Consultar vaga | Bearer JWT | admin/colaborador |
| POST | `/horarios/sincronizar` | Recuperar/sincronizar janela | Bearer JWT | admin |
| GET | `/horarios/bloqueios` | Listar exceções por período | Bearer JWT | admin |
| POST | `/horarios/bloqueios` | Bloquear dia/intervalo | Bearer JWT | admin |
| DELETE | `/horarios/bloqueios/{bloqueio_id}` | Inativar bloqueio | Bearer JWT | admin |
| GET | `/agenda/atendimentos` | Agenda agregada para profissionais | `X-Agenda-Key` | Leitor operacional |

### Agendamentos

| Método | Endpoint | Descrição | Autenticação | Perfil autorizado |
| --- | --- | --- | --- | --- |
| GET | `/agendamentos` | Listar reservas | Bearer JWT | admin |
| POST | `/agendamentos` | Reservar vaga | Bearer JWT | admin ou próprio colaborador. exige prontidão |
| GET | `/agendamentos/me` | Listar reservas do vínculo autenticado | Bearer JWT | admin/colaborador com vínculo |
| GET | `/agendamentos/{agendamento_id}` | Consultar reserva | Bearer JWT | admin ou proprietário |
| PATCH | `/agendamentos/{agendamento_id}/status` | Cancelar, concluir ou registrar falta | Bearer JWT | admin |
| POST | `/agendamentos/{agendamento_id}/cancelar` | Cancelar sessão própria | Bearer JWT | colaborador com vínculo ativo |
| POST | `/graph/agendamentos` | Criar reserva via LangGraph | Bearer JWT | admin ou próprio colaborador. exige prontidão |

### Agentes

| Método | Endpoint | Descrição | Autenticação | Perfil autorizado |
| --- | --- | --- | --- | --- |
| POST | `/chat` | Orientar ou consultar/selecionar/confirmar reserva | Bearer JWT | admin/colaborador (confirmação exige prontidão) |
| POST | `/agents/bem-estar` | Orientações gerais de massoterapia | Bearer JWT | admin/colaborador |

O FastAPI também serve Swagger e OpenAPI, além de `GET /redoc` e do redirecionamento interno `/docs/oauth2-redirect`. Os arquivos legados de recepção e confirmação em `app/api/routes/` que não constam de `app/api/router.py` ficam fora da superfície publicada.

`GET /horarios` aceita `disponivel`, `data`, `data_inicio`, `data_fim` e o filtro legado `massoterapeuta_id`. O filtro `disponivel=false` inclui vagas efetivamente indisponíveis por ocupação, calendário, bloqueio ou horário já iniciado. A consulta de bloqueios exige datas inicial e final e aceita até 31 dias inclusivos. A agenda operacional aceita as datas opcionalmente, dentro da janela vigente, com até 310 intervalos.

## Exemplos da API

Use um ambiente de testes para qualquer escrita. Os valores em maiúsculas representam credenciais ou IDs obtidos nesse ambiente. Os exemplos usam cURL em Bash, incluindo Git Bash no Windows.

```bash
BASE='http://127.0.0.1:8000'
curl -sS "$BASE/health"
curl -sS "$BASE/health/db"
curl -sS "$BASE/ready"

curl -sS -X POST "$BASE/auth/login" -H 'Content-Type: application/json' \
  -d '{"email":"colaborador@example.com","senha":"SENHA_DA_CONTA_DE_TESTE"}'
```

O login retorna `{"access_token":"JWT_DE_TESTE","token_type":"bearer"}`. Defina `TOKEN` em uma sessão de terminal privada. Obtenha o `colaborador_id` em `/auth/me` e o `horario_id` na lista de vagas antes de criar uma reserva.

```bash
curl -sS "$BASE/auth/me" -H "Authorization: Bearer $TOKEN"
curl -sS "$BASE/horarios?disponivel=true" -H "Authorization: Bearer $TOKEN"
curl -sS -X POST "$BASE/agendamentos" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d "{\"colaborador_id\":\"$COLABORADOR_ID\",\"horario_id\":\"$HORARIO_ID\"}"
curl -sS "$BASE/agendamentos/me" -H "Authorization: Bearer $TOKEN"
curl -sS -X POST "$BASE/agendamentos/$AGENDAMENTO_ID/cancelar" -H "Authorization: Bearer $TOKEN"
```

A reserva retorna HTTP 201. A consulta e o cancelamento usam o mesmo formato de registro. Exemplo fictício de retorno após cancelar.

```json
{
  "id": "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
  "colaborador_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  "massoterapeuta_id": null,
  "horario_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  "data_agendamento": "2026-12-08",
  "hora_inicio": "09:40:00",
  "hora_fim": "10:10:00",
  "status": "CANCELADO",
  "criado_em": "2026-12-03T13:00:00Z",
  "atualizado_em": "2026-12-03T14:00:00Z"
}
```

No chat, copie o `session_id` retornado e escolha uma opção existente. Somente confirme depois da seleção. O agente de bem-estar recebe uma mensagem independente.

```bash
curl -sS -X POST "$BASE/chat" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"mensagem":"Quero massagem amanhã de manhã."}'
curl -sS -X POST "$BASE/chat" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d "{\"session_id\":\"$SESSION_ID\",\"mensagem\":\"opção 1\"}"
curl -sS -X POST "$BASE/chat" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d "{\"session_id\":\"$SESSION_ID\",\"mensagem\":\"confirmo\"}"
curl -sS -X POST "$BASE/agents/bem-estar" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"mensagem":"Gostaria de orientações gerais sobre ergonomia."}'
```

A resposta do chat inclui `session_id`, `status`, `opcoes` e `agendamento` quando aplicável. Uma confirmação da reserva retorna HTTP 201. Em um conflito tratado pelo chat, consuma o `ChatResponse` de HTTP 409 e verifique o estado da conversa. Para um pedido sensível reconhecido, o bem-estar pode responder com `permitido: false` e encaminhamento em HTTP 200.

Exemplo ilustrativo de resposta do agente de bem-estar, com os campos do contrato.

```json
{
  "categoria": "ERGONOMIA",
  "permitido": true,
  "mensagem": "Faça pausas regulares e ajuste a altura da tela para uma postura confortável.",
  "encaminhamento": null
}
```

### Operações administrativas

```bash
curl -sS -X POST "$BASE/colaboradores" -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"nome":"Colaborador de Teste","email":"colaborador@example.com","matricula":"TESTE001"}'

curl -sS -X POST "$BASE/auth/colaboradores" -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d "{\"colaborador_id\":\"$COLABORADOR_ID\",\"senha\":\"SENHA_DE_TESTE_COM_12_CARACTERES_OU_MAIS\"}"

curl -sS -X PATCH "$BASE/agendamentos/$AGENDAMENTO_ID/status" \
  -H "Authorization: Bearer $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"status":"CANCELADO"}'

curl -sS -X POST "$BASE/horarios/bloqueios" -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d "{\"chave_idempotencia\":\"$UUID_DA_OPERACAO\",\"data\":\"$DIA_ISO\",\"motivo\":\"Bloqueio de teste\"}"
```

`DIA_ISO` usa `AAAA-MM-DD`. Um bloqueio sem horários age sobre o dia inteiro. Para limitar o bloqueio, envie `hora_inicio` e `hora_fim` em hora local. Ao criar um lote por `POST /horarios`, envie `chave_idempotencia`, `data`, `hora_inicio`, `hora_fim` e, se necessário, `capacidade`. A chave está no JSON. Criação de lote retorna 201 e repetição idempotente retorna 200. Inativação de bloqueio retorna 204.

| HTTP | Quando tratar |
| --- | --- |
| 401, 403 | Credenciais inválidas/expiradas ou operação fora do perfil/vínculo |
| 404 | Registro inexistente. A consulta e o cancelamento próprio também usam 404 para reserva alheia |
| 409 | Vaga ocupada, intervalo mínimo, transição incompatível ou concorrência |
| 422 | Corpo, parâmetro ou formato inválido |
| 502 | Falha de resposta do provedor nos caminhos do grafo que a declaram |
| 503 | Configuração ausente, indisponibilidade ou agenda ainda sem prontidão |
| 500 | Erro interno tratado sem expor diagnóstico ao cliente |

Respostas REST de erro normalmente usam `detail`. O grafo retorna `sucesso`, `mensagem`, `erro` e, quando disponíveis, sugestões. O chat diferencia falhas HTTP com `detail` de conflitos do fluxo com `ChatResponse`.

## Execução local

Use Git, Python 3.12 e um **projeto Supabase de desenvolvimento**. O Blueprint fixa Python 3.12.5. Uma chave Gemini habilita interpretação e geração contextual. O caminho direto funciona sem ela.

### Windows PowerShell

```powershell
git clone https://github.com/RenataGusmao/bb-massoterapia-ai.git
Set-Location bb-massoterapia-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Se a política do PowerShell impedir ativação, use `.\.venv\Scripts\python.exe` no lugar de `python`.

### Linux ou macOS

```bash
git clone https://github.com/RenataGusmao/bb-massoterapia-ai.git
cd bb-massoterapia-ai
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

### Configuração e inicialização

1. Prepare o Supabase de desenvolvimento pela sequência em [Banco de dados e migrations](#banco-de-dados-e-migrations).
2. Configure endereço e credencial de servidor do Supabase e preencha o segredo JWT no seu `.env`. Só preencha a chave Gemini se for testar os fluxos com o provedor.
3. Para um banco vazio, o operador provisiona o primeiro administrador por procedimento controlado. Use o hash produzido por `app.core.security.gerar_hash_senha` na coluna `usuarios.senha_hash` de uma conta com `role='admin'`. A API permite ao administrador cadastrar e provisionar colaboradores depois do primeiro login.
4. Inicie o serviço com o ambiente virtual ativo.

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Para provisionar o primeiro administrador em desenvolvimento, gere o hash sem colocar a senha no comando e use o resultado como valor de `senha_hash` no banco local de desenvolvimento.

```bash
python -c "from getpass import getpass; from app.core.security import gerar_hash_senha; print(gerar_hash_senha(getpass('Senha do administrador de teste: ')))"
```

```sql
INSERT INTO public.usuarios (email, senha_hash, role, ativo)
VALUES ('admin@example.com', '<HASH_ARGON2_GERADO_LOCALMENTE>', 'admin', true);
```

Abra o [Swagger local](http://127.0.0.1:8000/docs). Com o worker habilitado, a inicialização escreve calendário e disponibilidade no banco configurado. Use o endereço de desenvolvimento. `GET /health` precisa responder `{"status":"ok"}`. `GET /health/db` verifica acesso ao banco. Aguarde `GET /ready` retornar `{"status":"ready"}` antes de gravar reservas.

### Variáveis de ambiente

| Variável | Finalidade | Obrigatória | Exemplo ou padrão |
| --- | --- | --- | --- |
| `SUPABASE_URL` | Endereço do Supabase | Para operações de banco | `https://PROJETO_DE_TESTE.supabase.co` |
| `SUPABASE_SECRET_KEY` | Credencial de servidor com os grants necessários | Para operações de banco | `CHAVE_SERVIDOR_DE_TESTE` |
| `JWT_SECRET_KEY` | Segredo usado na emissão e validação | Sim, já na inicialização | `SEGREDO_LOCAL_GERADO` |
| `JWT_ALGORITHM` | Algoritmo JWT | Opcional | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do JWT, inteiro positivo | Opcional | `60` |
| `GOOGLE_API_KEY` | Chave Gemini prioritária | Para interpretação e geração via provedor | `CHAVE_GEMINI_DE_TESTE` |
| `GEMINI_API_KEY` | Alias quando a variável prioritária está vazia | Opcional | `CHAVE_GEMINI_DE_TESTE` |
| `GEMINI_MODEL` | Modelo solicitado ao provedor | Opcional | `gemini-flash-latest` |
| `SESSION_TTL_MINUTES` | TTL por inatividade da conversa | Opcional | `30` |
| `ALLOWED_ORIGINS` | Origens CORS separadas por vírgula | Opcional | `http://localhost:8081` para Expo Web. O código usa `*` quando a variável está ausente |
| `AGENDA_GERACAO_AUTOMATICA` | Habilita o worker interno | Opcional | `true` |
| `AGENDA_CAPACIDADE` | Capacidade de lotes novos | Opcional | `1`. A sincronização valida a faixa de 1 a 500 |
| `AGENDA_LEITURA_TOKEN_SHA256` | Hash SHA-256 hexadecimal da chave de leitura | Para a agenda agregada | `HASH_DE_64_CARACTERES_HEXADECIMAIS` |
| `API_KEY` | Configuração da dependência legada `X-API-Key` | Opcional | `CHAVE_LEGADA_DE_TESTE` |
| `PORT` | Porta usada pelo comando de start do Render | Fornecida pela hospedagem | `8000` em um exemplo local |

O código não declara uma variável de perfil de ambiente. Separe desenvolvimento, testes e produção pelas credenciais e URLs. O modelo disponível depende da conta no Gemini. O cliente configurado no servidor usa temperatura zero, timeout de 30 segundos e `max_retries=2`. [Arquivo de exemplo](.env.example) · [Configuração efetiva](app/core/config.py)

## Segurança e privacidade

- O JWT exige assinatura válida e claims `sub`, `exp` e `role`. A API consulta o usuário ativo e, para colaborador, valida o vínculo ativo. As dependências verificam o perfil na rota e a propriedade no recurso.
- Senhas são armazenadas como hash Argon2. A validação de entrada remove os valores de senha dos erros e os schemas públicos omitem o hash. Guarde segredos em variáveis de servidor.
- As migrations aplicam RLS, grants explícitos e restrições de execução das RPCs. A chave de servidor do Supabase fica no backend. A agenda agregada usa uma chave própria comparada ao hash configurado e não retorna identidade dos colaboradores.
- Locks, constraints e idempotência evitam gravações duplicadas em operações críticas. O chat associa o contexto ao usuário e ao vínculo. Respostas de chat e bem-estar usam `Cache-Control: no-store`.
- Em produção, use HTTPS entre o app e o Render. Restrinja as origens CORS Web conforme o ambiente. A API configura CORS sem credenciais de navegador.
- Envie ao chat apenas o contexto necessário. Mensagens elegíveis podem ser processadas pelo Gemini. Guardrails e fallback reduzem risco e não equivalem a avaliação clínica ou certificação de conformidade.

## Testes

| Grupo | Cobertura |
| --- | --- |
| HTTP, autenticação e segurança | Contratos, JWT inválido ou expirado, vínculo ativo, permissões, propriedade e provisionamento |
| Agenda e reservas | Intervalo mínimo, disponibilidade, prontidão, cancelamento próprio, reenvio e conflitos |
| PostgreSQL local real | Migrations, concorrência sob locks, rollback, capacidade, idempotência, grants/RLS e integridade |
| Recepção, grafo e bem-estar | Extração de datas, seleção, contexto, confirmação e fallback com provedor simulado |
| Gemini real opcional | Chamadas externas de interpretação. Requer opt-in, credencial e quota |

```bash
python -m pytest -q -rs
```

A revisão de **3 de dezembro de 2026** executou a suíte do commit `d031bdc` em cópia isolada e com PostgreSQL 17.12 local descartável. Resultado de **595 aprovados e 12 ignorados**. Os 12 ignorados exigem Gemini real e permaneceram desativados. Houve 80 avisos do ambiente, incluindo depreciação do TestClient, marca `live` não registrada e comprimento da chave JWT usada nos testes. O teste não usou Supabase de produção.

### PostgreSQL local opcional

```powershell
python -m pip install -r requirements-postgres-test.txt
$env:TEST_POSTGRES_DSN = "host=127.0.0.1 port=5432 dbname=bb_massoterapia_test user=USUARIO_TESTE password=SENHA_TESTE"
$env:TEST_POSTGRES_ALLOW_SCHEMA_SETUP = "1"
python -m pytest -q -rs
```

Use cluster exclusivo em loopback e banco vazio com nome iniciado por `bb_massoterapia_test`. Os testes criam e removem objetos, incluindo as roles `anon`, `authenticated` e `service_role`, que devem estar ausentes no início. O arquivo [tests/conftest.py](tests/conftest.py) desliga a agenda automática e isola prontidão nos testes comuns.

### Gemini real opcional

Com uma chave de teste e modelo configurados localmente, habilite `RUN_LIVE_LLM=1` e execute `python -m pytest tests/test_interpretador_llm.py -k live -q -rs`. `LIVE_RUNS` ajusta o número de repetições e tem padrão 3. Desabilite o opt-in depois da verificação.

## Demonstração no Swagger

1. Em um ambiente de teste, confira `/health`, `/health/db` e `/ready`. Abra `/docs`.
2. Faça `POST /auth/login` com um colaborador de teste. Em **Authorize**, cole o `access_token` no mecanismo **HTTPBearer**. Consulte `/auth/me` para conferir o vínculo.
3. Consulte `GET /horarios?disponivel=true`. Envie `colaborador_id` e o UUID da vaga para `POST /agendamentos`. Confira HTTP 201 e o registro em `/agendamentos/me`.
4. Tente reservar outra vaga dentro de 15 dias. Confira HTTP 409. Cancele a primeira reserva em `POST /agendamentos/{agendamento_id}/cancelar` e confirme `CANCELADO` no histórico. Reenvie para verificar o mesmo estado e, se a vaga ainda for elegível, confira seu retorno à lista.
5. Em uma data elegível, use `/chat` para pedir uma sessão, escolher uma opção e confirmar. Reenvie o `session_id` a cada turno. Use outra conta ou uma data a pelo menos 15 dias de qualquer sessão válida para demonstrar uma confirmação após o teste anterior.
6. Use `/agents/bem-estar` com um pedido geral de ergonomia e observe a categoria e o estado `permitido`.
7. Troque o JWT para o de um administrador. Consulte `/agendamentos`, demonstre alteração de status e consulte colaboradores, horários e bloqueios. Faça qualquer escrita somente em registros de teste.

## Integração com o aplicativo

O [front-end EcoFit](https://github.com/WesleyTelles/frontend-bb-massoterapia) usa React Native, Expo e TypeScript. `EXPO_PUBLIC_API_URL` aponta para o Render por padrão e pode ser substituída em desenvolvimento. O cliente consome REST e envia `Authorization: Bearer <token>`. O app revalida a sessão em `/auth/me`, guarda o token no SecureStore em Android/iOS e mantém a sessão Web em memória.

O calendário consulta disponibilidades por data. Ao confirmar, o app envia somente os IDs do vínculo e da vaga. O histórico consulta `/agendamentos/me`. Nos detalhes, o cancelamento próprio atualiza o estado local a partir da resposta e revalida histórico e vagas. O app diferencia conflitos de intervalo e apresenta as datas retornadas quando disponíveis. Os agentes mantêm os contratos de `/chat` e `/agents/bem-estar`. A administração envia as chaves de idempotência dos lotes e bloqueios no corpo.

O aplicativo chama apenas a API do EcoFit. O backend detém as credenciais do Supabase e do Gemini, o controle de autorização e a decisão de negócio. A auditoria conferiu os contratos do código e a exposição pública dos endpoints. A homologação de operações autenticadas em produção e em aparelhos físicos é separada.

## Deploy e operação

O [Blueprint do Render](render.yaml) declara serviço Python em plano Free, `pip install -r requirements.txt`, runtime Python 3.12.5 e verificação de saúde em `/health`.

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

| Rota | O que confirma |
| --- | --- |
| `/health` | Processo FastAPI respondendo |
| `/health/db` | Consulta simples a colaboradores no Supabase |
| `/ready` | Sincronização e cobertura efetiva da agenda verificadas |

Configure as credenciais no serviço do Render e confirme no painel a branch e as opções de implantação. A aplicação pressupõe schema compatível. Aplique migrations pendentes de forma controlada antes de publicar código que depende delas. Em janela de manutenção, recupere a prontidão e valide os fluxos em ambiente autorizado antes de liberar gravações. [Guia de agenda e recuperação](database/README_agenda_automatica.md)

Enquanto a instância estiver suspensa, o worker fica parado. Ao reiniciar, a agenda precisa completar a verificação para aceitar novas reservas. O cliente deve tratar o HTTP 503 e verificar o resultado anterior antes de reenviar uma escrita incerta.

## Limitações e evolução

- A API atual oferece cancelamento próprio e administrativo. A remarcação dedicada e o cancelamento de reservas confirmadas pelo chat permanecem fora da entrega atual. A branch experimental de cancelamento textual não integra esta `main`.
- A sessão conversacional é local ao processo. Persistência compartilhada para múltiplas instâncias é uma possibilidade de evolução.
- A agenda automática considera feriados nacionais. Exceções locais são administradas por bloqueios.
- Notificações, recuperação pública de senha, refresh tokens e login de massoterapeuta não fazem parte da API atual.
- A qualidade da interpretação contextual depende do modelo e da disponibilidade do Gemini. Os fluxos REST seguem disponíveis conforme o estado do banco e da agenda.

## Equipe e contexto acadêmico

O EcoFit foi desenvolvido no contexto de atendimento de massoterapia aos colaboradores do Banco do Brasil. Os registros de autoria e colaboração estão nos históricos dos repositórios. [Contribuidores do backend](https://github.com/RenataGusmao/bb-massoterapia-ai/graphs/contributors) · [Contribuidores do aplicativo](https://github.com/WesleyTelles/frontend-bb-massoterapia/graphs/contributors)

## Documentação complementar

| Documento | Como usar |
| --- | --- |
| [Agenda automática e operação](database/README_agenda_automatica.md) | Referência atual para calendário, chave de leitura, prontidão, locks e upgrade 006–008 |
| [Integração de bem-estar e chat](database/README_bem_estar.md) | Diagnóstico, origem da contribuição, contratos, segurança, testes e demonstração |
| [Agendamentos transacionais](database/README_agendamentos.md) | Regras, estados, conflitos e ambiente PostgreSQL descartável |
| [Cancelamento direto pelo colaborador](docs/AGENDAMENTO_DIRETO_COLABORADOR.md) | Matriz de integração, contrato HTTP e roteiro de teste local |
| [Disponibilidade sem profissional](database/README_disponibilidade.md) | Lotes, vagas, capacidade e preservação do legado |
| [Segurança e permissões](database/README_seguranca.md) | Escopo da 005 e limites dos privilégios padrão. Ler junto com o guia atual |
| [Acesso da terceirizada](database/README_terceirizada.md) | Registro histórico da 004, não uma funcionalidade ativa |
| [Diagnóstico de agendamentos](database/diagnostico_agendamentos.sql) | Inspeção manual de inconsistências. Conferir compatibilidade com o schema antes de executar |
| [Diagnóstico de segurança](database/diagnostico_seguranca.sql) | Inspeção de ACLs/RLS e pré-condições da etapa de segurança |
| [Preflight da agenda](database/diagnostico_pre_agenda_automatica.sql) | Catálogos e pré-condições antes do upgrade da agenda |
| [Diagnóstico institucional histórico](database/diagnostico_terceirizada.sql) | Referência da etapa 004, não checklist do modelo atual |
