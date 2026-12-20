# Sala de equipa (`sip:team@acme.operador`) - resultados dos testes (20 Dez 2026)

Ambiente: `docker compose -f src/compose-proxy-tm.yaml up -d --build`. Proxy `kamailio_a`, servidor de conferencias Asterisk `conferencia:5070` (extensao `team` -> ConfBridge 2), terminais Twinkle Alice, Carol, Leader (chefe de equipa, `acme.operador`) e Bob (`outro.operador`). Cenarios definidos em `guia_testes_sala_equipa.md`.

Captura completa (EdgeShark, `eth0` do `kamailio_a`): `teste_sala_equipa.pcapng`. Evidencias (prints e saidas de comandos) em `evidencias/`.

| # | Cenario | Resultado esperado | Resultado obtido | Evidencia |
|---|---|---|---|---|
| 1 | Bob (outro.operador) liga para a sala de equipa | 403 Forbidden | **OK** - Bob recebe 403 Forbidden | `01_twinkle_bob_403.png`, `teste_sala_equipa.pcapng` |
| 2 / 7 | Sala fechada: Alice liga antes de o chefe entrar (e apos o chefe sair) | 480 Temporarily Unavailable; KPI de rejeicoes +1 | **OK** - Alice recebe 480; `rejected-conferences` passa de 3 para 5 (480 da Alice e 403 do Bob) | `07_twinkle_alice_480_sala_fechada.png`, `kpis_rejected_5.png`, `kpis_gnmi.txt` |
| 3 | Chefe (Leader) abre a sala | INVITE reencaminhado para `sip:team@conferencia:5070`, 200 OK, ACK; 1 participante | **OK** | `03a_wireshark_leader_abre_sala.png`, `03b_confbridge_leader_na_sala.png` |
| 4 | Alice pede acesso, o chefe recebe SIP MESSAGE e aprova com `#` | INVITE retido (100 Trying), MESSAGE ao chefe, decisao do chefe, INVITE libertado; 2 participantes | **OK** - Alice entra (`confbridge list 2`: leader e alice). Neste teste o `#` foi enviado como mensagem de texto (SIP MESSAGE) | `04a_...png`, `04b_...png`, `04c_...png` |
| 5 | Carol pede acesso, o chefe rejeita com `*` | 603 Decline; Carol nao entra | **OK** - Carol recebe 603 Decline; a sala mantem leader e alice. A rejeicao tambem foi testada por DTMF (SIP INFO): a Alice, ao ligar de novo, recebeu 603 apos o `*` no teclado DTMF do Leader | `05a_...png`, `05b_...png`, `05c_...png`, `05d_dtmf_asterisco_alice_603.png` |
| 6 | Saidas: participantes saem e o chefe sai por ultimo | BYE encaminhado; sala fecha quando o chefe sai | **OK** - antes do Bye do Leader so o leader na sala; depois "No conference bridge named '2' found!" | `confbridge_sala_equipa.txt` |

## KPIs (gNMI)
Estado final (`kpis_gnmi.txt`): `total-conferences` 1, `active-conferences` 0, `rejected-conferences` 5, falhas 0 (valores persistentes e nao persistentes iguais).

## Limitacoes conhecidas
- A aprovacao com `#` por DTMF (SIP INFO) nao foi captada em separado; foi testada a aprovacao por mensagem e a rejeicao por mensagem e por DTMF.
- O diagrama de sequencia `ConferenceControl_Sequencia_Sprint1_completo.pdf` mostra 403 para sala fechada; a implementacao responde 480 Temporarily Unavailable, como pede o enunciado.
- O log do Kamailio (`kamailio_a.log`) so contem o arranque; a prova da sinalizacao esta na captura.
