# ConferenceControl 2.0 — Grupo 18 (IGRS, ISCTE)

Serviço SIP de conferências para a rede `acme.operador`, implementado com Kamailio 6.0.3 e script Python (KEMI), com terminais Twinkle em Docker.

## Estrutura
- `src/` — `compose-proxy-tm.yaml`, `scripts/` (Kamailio), `config/` (perfis Twinkle), `scripts_aux/`, `asterisk/` (servidor de conferências).
- `diagramas/` — diagramas de estados e de sequência.
- `docs/` — GRL.
- `tests/sprint2/` — descrição dos testes, capturas (`.pcapng`) e prints.
- `yang/` — modelo YANG dos KPIs (gNMI).

## Como arrancar
1. Windows: abrir o XLaunch (servidor X) com acesso público.
2. Na pasta `src/`:
   ```
   docker compose -f compose-proxy-tm.yaml up -d
   ```
3. Surgem as janelas dos Twinkle de Alice e Carol (`acme.operador`) e Bob (`outro.operador`). Alice e Carol registam-se sozinhas.
4. Capturas: EdgeShark em http://127.0.0.1:5001 (usar `127.0.0.1`, não `localhost`), interface `eth0` do `kamailio_a`, filtro `sip`.
5. Parar tudo: `docker compose -f compose-proxy-tm.yaml down -v`.

## Utilizadores
| Utilizador | AoR |
|---|---|
| Alice | `sip:alice@acme.operador` |
| Carol | `sip:carol@acme.operador` |
| Bob (externo) | `sip:bob@outro.operador` |

## Funcionalidades
- Registo e deregisto em `acme.operador`; registos de outros domínios recebem `403`.
- Chamadas SIP entre utilizadores registados; `404` se o destinatário não estiver registado.
- Segurança: INVITE de utilizadores de outros domínios recebe `403`.
- Sala comum `sip:common@acme.operador`: os pedidos de utilizadores de `acme.operador` são reenviados para o servidor de conferências (Asterisk ConfBridge, porta 5070).
- Sala de equipa e monitorização gNMI: ver o board do Trello (IGRS26G18).

## Testes
Descrição, capturas e prints em `tests/sprint2/` (ver `testes_chamadas_sip_e_sala_comum.md`).

## Verificar a sala de conferências
```
docker exec conferencia asterisk -rx "confbridge list 1"
```
