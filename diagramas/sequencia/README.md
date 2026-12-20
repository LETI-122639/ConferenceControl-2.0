# Diagramas de sequencia (Sprint 1) e correspondencia com a implementacao

Ficheiro de referencia: `ConferenceControl_Sequencia_Sprint1_completo.pdf`
(F1-F70, 26 transacoes, 5 dialogos; Call-ID, From/To tag, branch, barras RTP e Connection State Views).
Os enderecos IP, portas, branches e tags dos diagramas sao ilustrativos.

## Correspondencia diagrama <-> codigo (`src/scripts/registrar-proxy-tm.py`)

| Cenario (diagrama) | Mensagens | Implementado | Teste / evidencia |
|---|---|---|---|
| Registo / renovacao / deregisto | F1-F6 | Sim: `registrar.save('location',0)`, expires=0 remove | `tests/sprint2/` (testes 1 e 4) |
| REGISTER de dominio invalido | F7-F8 | Sim: `$td != SIP_DOMAIN` -> 403 | `tests/sprint2/Teste_Seguranca` |
| Validacao por PIN (MESSAGE para `validar@acme.operador`) | F9-F12 | **Nao** (alternativa opcional do enunciado; segurança feita por dominio) | - |
| Chamada entre utilizadores de acme.operador | F13-F22 | Sim: `lookup` + `record_route` + `t_relay` (INVITE/ACK/BYE) | testes 1-2 (Alice-Carol) |
| Destinatario nao registado | F23-F25 | Sim: 404 (+ ACK absorvido) | teste 3 |
| Sala comum (membro do dominio) | INVITE `sip:common@acme.operador` | Sim: R-URI reescrito para `sip:common@conferencia:5070` (Asterisk ConfBridge, o "focus") | teste 5 |
| Sala comum (utilizador externo) | 403 Forbidden + ACK | Sim: `$fd != SIP_DOMAIN` -> 403 | teste 6 |
| Sala de equipa fechada | INVITE `sip:team@acme.operador` | Sim, mas responde **480 Temporarily Unavailable** (o diagrama mostra 403; o enunciado pede "temporariamente indisponivel") | `tests/sprint2/Teste_Sala_Equipa/` |
| Chefe abre a sala / aprovacao `#` / rejeicao `*` (603) | INVITE, MESSAGE, INFO | Sim (`registrar-proxy-tm.py`, Asterisk ConfBridge 2). Aprovacao testada por MESSAGE; rejeicao por MESSAGE e por DTMF (INFO) | `tests/sprint2/Teste_Sala_Equipa/` |

## Diferencas intencionais entre diagrama e implementacao
- Diagrama: servidor de conferencias em `focus@192.168.1.200:5070`. Implementacao: contentor Docker `conferencia` (Asterisk, porta 5070), alcancavel como `conferencia:5070` na rede `sipnet`. A porta coincide; o IP e ilustrativo.
- Diagrama: o domínio é `acme.operador` (tal como o `SIP_DOMAIN` do compose).
- O enunciado escreve o AoR do chefe como `leadear@acme.operador` (gralha); os diagramas seguem o enunciado.

## Por implementar / fora dos diagramas de sequencia
- Validacao por PIN 0000 via SIP MESSAGE (opcional no enunciado): nao implementada; um MESSAGE recebe 403 "Forbiden method".
- Monitorizacao gNMI/KPIs e YANG: implementadas (`src/gnmi/`, `yang/`); o diagrama esta em `ConferenceControl_Sequencia_gNMI_YANG.pdf`.

## Nota sobre versoes
No branch local `sprint1-diagrama-sequencia` existem tambem 4 PDFs de uma versao anterior (pastas `final/` e `explicado/`: F26-F66, 503 para sala fechada, MESSAGE para `#`/`*`). Estao desatualizados face ao ficheiro `completo` e nao foram incluidos aqui.
