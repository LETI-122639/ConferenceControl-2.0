# Testes — Chamadas SIP e Sala comum (ConferenceControl 2.0, grupo 18)

## Ambiente
- Kamailio 6.0.3 (`kamailio_a`, domínio `acme.operador`) com o script Python KEMI `registrar-proxy-tm.py`.
- Servidor de conferências ("focus", RFC 4579): Asterisk com ConfBridge no contentor `conferencia`, porta SIP 5070.
- Terminais Twinkle 1.11.0 em Docker: Alice e Carol (`acme.operador`), Bob (`outro.operador`).
- Capturas com EdgeShark/Wireshark na interface `eth0` do `kamailio_a`, filtro `sip`.
- Arranque: `docker compose -f compose-proxy-tm.yaml up -d`.

## Alterações ao script (`registrar-proxy-tm.py`)
1. `record_route()` antes do `t_relay()` do INVITE, para o ACK e o BYE passarem pelo proxy.
2. Sala comum: INVITE para `common@acme.operador` (de utilizadores `acme.operador`) é reenviado para `sip:common@conferencia:5070`.
3. Utilizadores de outros domínios recebem `403 Forbidden` (verificação do domínio de origem, `$fd`, já existente).

## Chamadas SIP

| # | Cenário | Resultado esperado | Resultado obtido | Evidências |
|---|---|---|---|---|
| 1 | Registo de Alice e Carol | 200 OK, "registration succeeded" | OK | `01_registo_Alice_Carol_OK.png` |
| 2 | Alice liga para Carol, Carol atende, Alice desliga | INVITE, 100, 180, 200 OK, ACK, BYE, 200 OK, tudo através do proxy | OK; ACK e BYE passam pelo `kamailio_a` (Record-Route); 13 s entre o 180 e o 200 (tempo até a Carol atender) | `chamada_alice_carol.pcapng`, `02_`, `03_`, `04_` |
| 3 | Alice liga para utilizador inexistente (Dave) | `404 Not Found` e ACK, sem reencaminhamento | OK | `teste3_404_utilizador_inexistente.pcapng`, `05_`, `06_` |
| 4 | Carol faz deregisto (`Expires: 0`) e a Alice liga-lhe | `REGISTER` Expires 0 com 200 OK (0 bindings); depois INVITE com `404 Not Found` | OK | `teste4_carol_deregister.pcapng`, `07_` a `10_` |

Nota: o `teste3` também apanhou um `REGISTER` da Carol (deregisto), que não faz parte desse teste.

## Sala comum (`sip:common@acme.operador`)

| # | Cenário | Resultado esperado | Resultado obtido | Evidências |
|---|---|---|---|---|
| 5a | Alice entra na sala | INVITE para `common@acme.operador`, reenviado pelo Kamailio para `common@conferencia:5070`; 200 OK; ACK; `confbridge list 1` com 1 participante | OK | `teste5_sala_comum.pcapng`, `13_`, `14_`, `15_` |
| 5b | Carol entra na sala | Mesmo caminho; `confbridge list 1` com 2 participantes (alice e carol) | OK | `16_`, `17_`, `18_` |
| 5c | Saída (BYE) | BYE e 200 OK pelo proxy; depois da Alice sai só a Carol; depois da Carol a conferência deixa de existir | OK ("No conference bridge named '1' found!") | `19_`, `20_` |
| 6a | Bob (`outro.operador`) liga para `common` (o Twinkle completa para `common@outro.operador`) | `403 Forbidden` e ACK, sem INVITE para o servidor de conferências | OK | `teste6a_sala_comum_externo_outro_operador.pcapng`, `21_`, `22_` |
| 6b | Bob liga para `sip:common@acme.operador` | `403 Forbidden` e ACK, sem INVITE para o servidor de conferências | OK | `teste6b_sala_comum_externo_acme_operador.pcapng`, `23_`, `24_` |

Notas:
- Não há `180 Ringing` na sala comum porque o Asterisk atende logo.
- O 403 para externos vem da verificação do domínio de origem do INVITE (Segurança).
- No teste 5 o Bob repete o `REGISTER` com `403 Forbidden` de 30 em 30 s (domínio `outro.operador`), o que é esperado.

## Conclusão
Todos os testes acima passaram com o comportamento esperado. Diagramas de referência: F1–F25 (registo e chamadas) e F26–F70 (salas), na pasta `diagramas/`.
