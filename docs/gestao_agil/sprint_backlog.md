# Sprint Backlog — Grupo 18

Datas baseadas no histórico real do repositório. Entrega final: 20 Dez 2026, 23:59.

## Sprint 1 — Desenho e base (1 a 10 Dez)
**Objetivo:** definir arquitetura e comportamento esperado do serviço, com os diagramas de estados (registo, sala comum, sala de equipa) e o GRL, e preparar o repositório. Revisão com o docente a 10 Dez, 17:30, online (ver `reunioes.md`).

| Item | Responsável | Prazo | Resultado |
|---|---|---|---|
| Product Backlog e user stories no Trello | Equipa | 1 Dez | Lista Done do Trello |
| GRL | João Matos | 8 Dez | `docs/GRL.*` (`2b3ac6f`) |
| Diagrama de estados do registo | João Matos | 10 Dez | `diagramas/Diagrama_Estados_Registo.pdf` |
| Diagramas de estados sala comum e sala de equipa | João Matos / António Moura | 10 Dez | `diagramas/` (`5bea0ff`, `caebb87`) |
| Diagramas de sequência | João Alves | Sprint 1 | `diagramas/sequencia/` (no repositório: `a9b553d`) |

## Sprint 2 — Implementação e testes (11 a 20 Dez)
**Objetivo:** implementar e testar registo, segurança, chamadas SIP, sala comum, sala de equipa e monitorização gNMI/YANG.

| Item | Responsável | Prazo | Resultado |
|---|---|---|---|
| Registo e segurança (US1, US2) | João Matos | 17 Dez | `3ea621f`, `d501f35` |
| Chamadas SIP (US3) | João Alves | 20 Dez | `0b06f99`, `00b24fa` |
| Sala comum (US4, US5) | João Alves | 20 Dez | `3f43317`, `7f8434e` |
| Sala de equipa (US6, US7) | António Moura | 20 Dez | `d8d4459`...`56f2792`, testes `6944f1d` |
| Monitorização gNMI/YANG (US8) | António Moura | 20 Dez | `d53de4c`...`10e66ed` |
| Diagramas coerentes com o código, README (US9, US10) | João Alves | 20 Dez | `a9b553d`, `8452479`, `fa9a733` |

**Plano de testes:** cada responsável testa a sua parte com Twinkle + EdgeShark e guarda evidências em `tests/sprint2/`.

## Retrospetiva
- Funcionou: divisão por funcionalidade; testes com capturas.
- A melhorar: configurar cedo os fins de linha (CRLF no Windows partiu o Twinkle); testar o clone limpo mais cedo; fechar o 403/480 da sala de equipa entre diagrama e código.
