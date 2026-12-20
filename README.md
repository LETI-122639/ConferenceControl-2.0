# ConferenceControl 2.0 — Grupo 18 (IGRS, ISCTE)

Serviço SIP de conferências para a rede `acme.operador`, implementado com Kamailio 6.0.3 e script Python (KEMI), com terminais Twinkle em Docker.

## Estrutura
- `src/` — `compose-proxy-tm.yaml`, `scripts/` (Kamailio), `config/` (perfis Twinkle), `scripts_aux/`, `asterisk/` (servidor de conferências).
- `diagramas/` — diagramas de estados e de sequência.
- `docs/` — GRL; `docs/gestao_agil/` — Product Backlog, DoR/DoD, Sprint Backlog e registo de reuniões.
- `src/gnmi/` — agente gNMI (servidor/cliente Python) que expõe os KPIs; `yang/` — modelo YANG dos KPIs.
- `tests/sprint2/` — descrição dos testes, capturas (`.pcapng`) e prints.
- `yang/` — modelo YANG dos KPIs (gNMI).

## Como arrancar
1. Windows: abrir o XLaunch (servidor X) com acesso público.
2. Na pasta `src/`:
   ```
   docker compose -f compose-proxy-tm.yaml up -d --build
   ```
3. Surgem as janelas dos Twinkle de Alice, Carol e Leader/chefe de equipa (`acme.operador`) e Bob (`outro.operador`). Registar em cada janela (`Registration -> Register`); o Bob regista-se em `outro.operador` e recebe `403`, como esperado.
4. Capturas: EdgeShark em http://127.0.0.1:5001 (usar `127.0.0.1`, não `localhost`), interface `eth0` do `kamailio_a`, filtro `sip`.
5. Parar tudo: `docker compose -f compose-proxy-tm.yaml down -v`.

## Utilizadores
| Utilizador | AoR |
|---|---|
| Alice | `sip:alice@acme.operador` |
| Carol | `sip:carol@acme.operador` |
| Leader (chefe de equipa) | `sip:leader@acme.operador` (o script aceita também `leadear`, grafia do enunciado) |
| Bob (externo) | `sip:bob@outro.operador` |

## Funcionalidades
- Registo e deregisto em `acme.operador`; registos de outros domínios recebem `403`.
- Chamadas SIP entre utilizadores registados; `404` se o destinatário não estiver registado.
- Segurança: INVITE de utilizadores de outros domínios recebe `403`.
- Sala comum `sip:common@acme.operador`: os pedidos de utilizadores de `acme.operador` são reenviados para o servidor de conferências (Asterisk ConfBridge, porta 5070).
- Sala de equipa `sip:team@acme.operador`: sala fechada responde `480 Temporarily Unavailable`; o chefe abre a sala; os pedidos dos restantes chegam ao chefe por SIP MESSAGE e são aprovados (`#`) ou rejeitados (`*`, `603 Decline`); o chefe sai por último e a sala fecha; utilizadores externos recebem `403`.
- Monitorização gNMI: KPIs (conferências totais, ativas, falhadas, rejeitadas) guardados de forma persistente e não persistente, modelo em `yang/conference-control.yang`.

## Testes
Descrição, capturas e prints em `tests/sprint2/`: `testes_chamadas_sip_e_sala_comum.md`, `Teste_Sala_Equipa/resultados_testes_sala_equipa.md`, `Testes_gnmi/descricao_testes_gnmi.md` e os testes de registo e segurança.

## Verificar a sala de conferências
```
docker exec conferencia asterisk -rx "confbridge list 1"
```

## Verificar a sala de equipa e os KPIs
```
docker exec conferencia asterisk -rx "confbridge list 2"
docker exec gnmi_server python gnmi_client.py get /conference-control/kpis
```

## Nota para Windows
Os ficheiros de configuração têm de ter fins de linha LF (o `.gitattributes` trata disso). Se o Twinkle der "Syntax error in twinkle.sys", o clone converteu para CRLF.
