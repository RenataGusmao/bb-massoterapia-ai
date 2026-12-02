# Cancelamento direto do colaborador

## Matriz de integração

A auditoria comparou o front-end `feature/ecofit-experiencia-agendamento` em `0fe727b`, o back-end oficial em `558ab47` e o OpenAPI publicado v0.3.0.

| Funcionalidade no front-end | Endpoint existente | Pendência | Alteração necessária |
| --- | --- | --- | --- |
| Calendário e seleção de vaga | `GET /horarios?disponivel=true&data_inicio=AAAA-MM-DD&data_fim=AAAA-MM-DD` | Atendida | Preservar o contrato e as regras de disponibilidade |
| Confirmação manual e reserva administrativa | `POST /agendamentos` | Atendida | Preservar o contrato atual. O servidor autoriza o vínculo e a RPC aplica a periodicidade e valida a vaga |
| Histórico e detalhes próprios | `GET /agendamentos/me`, `GET /agendamentos/{agendamento_id}` | Atendida | Preservar |
| Cancelamento pelo próprio colaborador | O `PATCH /agendamentos/{agendamento_id}/status` já atendia a administração | A tela de detalhes ainda precisa chamar o novo contrato | Adicionado `POST /agendamentos/{agendamento_id}/cancelar` |
| Remarcação pelo colaborador | — | A branch analisada ainda não tem esse fluxo | Reavaliar o contrato quando a interface estiver implementada |
| Gestão de atendimentos e horários | `GET /agendamentos`, `PATCH /agendamentos/{agendamento_id}/status`, `/horarios`, `/horarios/bloqueios`, `/horarios/sincronizar` | Atendida | Preservar |
| Perfil, login e cadastros | `POST /auth/login`, `GET /auth/me`, `/colaboradores`, `POST /auth/colaboradores` | Atendida | Preservar |
| Agendamento conversacional e bem-estar | `POST /chat`, `POST /agents/bem-estar` | Atendida | Preservar |
| Navegação de massoterapeutas removida | A entidade e os contratos continuam disponíveis pela API | Atendida pelo front-end | Preservar |

## Contrato adicionado

`POST /agendamentos/{agendamento_id}/cancelar` atende o perfil `colaborador` com vínculo ativo. Envie `Authorization: Bearer <token>` e o UUID do agendamento no caminho. A operação dispensa corpo e chave de idempotência. A identidade vem do usuário autenticado e o status da operação é fixo em `CANCELADO`.

O serviço reaproveita `alterar_status_agendamento` e a RPC transacional `atualizar_status_agendamento`. Um agendamento em `AGENDADO` muda para `CANCELADO` e devolve a vaga física na mesma transação. O calendário ainda aplica suas próprias regras de disponibilidade. Um reenvio para um agendamento já cancelado retorna o registro existente, sem reabrir uma vaga que já foi reservada novamente. As regras para `CONCLUIDO` e `FALTOU` continuam retornando conflito.

### Resposta de sucesso

HTTP 200 com o schema `AgendamentoResponse`, o mesmo usado no histórico e na atualização administrativa.

```json
{
  "id": "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
  "colaborador_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  "massoterapeuta_id": null,
  "horario_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  "data_agendamento": "2099-01-02",
  "hora_inicio": "10:00:00",
  "hora_fim": "10:30:00",
  "status": "CANCELADO",
  "criado_em": "2026-12-02T12:00:00Z",
  "atualizado_em": "2026-12-02T13:00:00Z"
}
```

| HTTP | Situação |
| --- | --- |
| 401 | JWT ausente, inválido ou expirado, ou conta ou vínculo inválido conforme a autenticação existente |
| 403 | Perfil autenticado sem permissão para a rota de cancelamento próprio |
| 404 | Agendamento inexistente ou de outro colaborador. A resposta é a mesma nos dois casos |
| 409 | Estado incompatível ou conflito concorrente |
| 422 | UUID inválido |
| 500 | Erro interno controlado |
| 503 | Banco sem configuração ou falha na consulta do usuário durante a autenticação |

## Integração no aplicativo

Na tela de detalhes, ofereça uma confirmação explícita para sessões próprias em `AGENDADO`. Durante o envio, desabilite a ação. Após HTTP 200, use o registro retornado para atualizar os detalhes e revalide `/agendamentos/me` e as consultas de `/horarios`. Em HTTP 409, recarregue os detalhes antes de oferecer nova ação. A atualização de status pelo painel continua usando o `PATCH` administrativo com seu corpo atual.

## Teste no Swagger local

1. Em `http://localhost:8000/docs`, autentique um colaborador de teste com `POST /auth/login` e use o token em **Authorize**.
2. Consulte `GET /agendamentos/me` e copie o ID de uma sessão própria em `AGENDADO`.
3. Execute **Cancelar agendamento próprio**. Verifique HTTP 200 e `CANCELADO` no retorno e no histórico. Para uma vaga futura e elegível, verifique o reaparecimento em `GET /horarios?disponivel=true`.
4. Repita a chamada para o mesmo ID e confira que a resposta preserva o mesmo registro cancelado. Use a sessão de outro colaborador e um UUID inexistente em duas chamadas distintas para conferir o mesmo HTTP 404.
5. Teste uma sessão concluída ou marcada como falta para obter HTTP 409. Teste sem token para obter HTTP 401.

Exemplo em PowerShell com variáveis definidas para um ambiente local descartável.

```powershell
curl.exe -i -X POST "http://localhost:8000/agendamentos/$env:ECOFIT_TEST_AGENDAMENTO_ID/cancelar" `
  -H "Authorization: Bearer $env:ECOFIT_TEST_JWT"
```

## Validação executada

- Os 11 testes direcionados passaram. Cobriram JWT ausente, inválido e expirado, autorização por perfil e propriedade, reenvio, erros transacionais e contrato do Swagger.
- A suíte completa em PostgreSQL 17.12 descartável teve 584 testes aprovados. Os 12 testes que chamam o Gemini real ficaram desativados. A regressão local dos agentes foi executada.
- O OpenAPI local difere do OpenAPI publicado apenas pela nova operação de cancelamento.
