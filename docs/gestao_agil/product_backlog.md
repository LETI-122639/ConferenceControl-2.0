# Product Backlog — ConferenceControl 2.0 (Grupo 18)

Estimativas em story points (sequência de Fibonacci), por comparação do esforço relativo entre histórias: mais pontos para as que têm mais estado, mais participantes ou mais mensagens SIP envolvidas. Cada história corresponde a um cartão do Trello (lista Done).

| ID | User story | Responsável | SP | Prioridade | Estado | Commits / evidências |
|---|---|---|---|---|---|---|
| US1 | Como utilizador de `acme.operador`, quero registar-me e fazer deregisto, para ficar contactável. | João Matos | 5 | Alta | Feito | `3ea621f`, `438c42a`; `tests/sprint2/descriçaotestesRegistoUtilizador.txt` |
| US2 | Como operador, quero que registos de outros domínios recebam 403, para proteger a rede. | João Matos | 2 | Alta | Feito | `d501f35`, `2085213`; `tests/sprint2/Teste_Segurança` |
| US3 | Como utilizador registado, quero chamar outro utilizador registado (404 se não estiver registado). | João Alves | 5 | Alta | Feito | `0b06f99`, `00b24fa`; `tests/sprint2/chamadas_sip` |
| US4 | Como utilizador de `acme.operador`, quero entrar e sair da sala comum `sip:common@acme.operador`. | João Alves | 5 | Alta | Feito | `3f43317`, `7f8434e`; `tests/sprint2/sala_comum` |
| US5 | Como utilizador externo, quero ser bloqueado (403) ao tentar a sala comum, para a rede ficar protegida. | João Matos / João Alves | 2 | Média | Feito | `d501f35`, `7f8434e` |
| US6 | Como chefe de equipa, quero abrir a sala de equipa; sala fechada responde 480 aos restantes. | António Moura | 5 | Alta | Feito | `d8d4459` ... `56f2792`; `tests/sprint2/Teste_Sala_Equipa` |
| US7 | Como chefe de equipa, quero aprovar (`#`) ou rejeitar (`*`) pedidos de entrada, recebidos por SIP MESSAGE. | António Moura | 8 | Alta | Feito | `56f2792`, `6944f1d` |
| US8 | Como operador, quero ver KPIs das conferências (totais, ativas, falhadas, rejeitadas) por gNMI/YANG. | António Moura | 8 | Alta | Feito | `d53de4c`, `4aae5aa`, `3694ea5`, `bfed1db`, `10e66ed`; `tests/sprint2/Testes_gnmi` |
| US9 | Como equipa, queremos diagramas de estados e de sequência coerentes com o código. | João Alves | 3 | Média | Feito | `8bde12e`, `caebb87`, `a9b553d`, `8452479`; `diagramas/` |
| US10 | Como equipa, queremos repositório com README, arranque reprodutível e fins de linha LF. | João Alves | 2 | Média | Feito | `a38a587`, `fa9a733` |
| US11 | (Opcional) Como utilizador, quero entrar na sala de equipa com PIN `0000` enviado por MESSAGE. | — | 5 | Baixa | Não implementado | Ver `diagramas/sequencia/README.md` |

Total estimado: 50 SP. Entregues: 45 SP (US1–US10). A US11 é opcional e ficou fora do âmbito.
