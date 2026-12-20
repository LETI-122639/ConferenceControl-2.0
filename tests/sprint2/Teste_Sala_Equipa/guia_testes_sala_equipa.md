# Guia e Descrição de Testes: Sala de Equipa (`sip:team@acme.operador`)

## 1. Ambiente e Pré-requisitos
- **Proxy / Controlo de Conferências:** `kamailio_a` (`acme.operador`)
- **Servidor de Conferências ("focus"):** Asterisk (`conferencia:5070`), extensão `team` mapeada para `ConfBridge(2,default_bridge,default_user)`.
- **Terminais Twinkle:**
  - Chefe de equipa: `terminal_leader` (`sip:leadear@acme.operador`, configurado com `dtmf_transport=info` em `Leader.cfg`).
  - Colaboradoras: `terminal_alice` (`sip:alice@acme.operador`) e `terminal_carol` (`sip:carol@acme.operador`).
  - Utilizador externo: `terminal_bob` (`sip:bob@outro.operador`).
- **Agente gNMI:** `gnmi_server` (`TCP/50051` e `UDP/9999`).

Arranque completo (na máquina com XLaunch ativo):
```powershell
docker compose -f src/compose-proxy-tm.yaml up -d --build
```

Registar no Twinkle (`Registration -> Register`) os utilizadores **Alice**, **Carol** e **Leader** (`leadear@acme.operador`).

---

## 2. Cenários de Teste (Critérios de Aceitação do Trello)

| # | Cenário | Ação no Twinkle / Terminal | Resultado Esperado (SIP + Asterisk + KPI gNMI) |
|---|---|---|---|
| **1** | **Acesso proibido a rede externa** | No **Bob** (`outro.operador`), ligar para `sip:team@acme.operador` | Recebe **`403 Forbidden`**; não há `INVITE` para o Asterisk; KPI `rejected-conferences` incrementa `+1`. |
| **2** | **Sala de equipa ainda fechada** | Na **Alice** (`acme.operador`), ligar para `sip:team@acme.operador` antes do chefe entrar | Recebe **`480 Temporarily Unavailable`**; KPI `rejected-conferences` incrementa `+1`. |
| **3** | **Chefe de equipa abre a sala** | No **Leader** (`leadear@acme.operador`), ligar para `sip:team@acme.operador` | Kamailio encaminha para `sip:team@conferencia:5070`; chamada estabelecida (`200 OK` + `ACK`); `confbridge list 2` mostra 1 participante; KPIs `total-conferences` (`+1`) e `active-conferences` (`+1`). |
| **4** | **Pedido de funcionário + notificação `SIP MESSAGE` + aprovação `#`** | Com o **Leader** em chamada na sala, a **Alice** liga para `sip:team@acme.operador`. Na janela do **Leader**, confirmar a chegada do `SIP MESSAGE` (`sip:alice@acme.operador pretende aceder a sala da equipa`) e carregar na tecla **`#`** do teclado (DTMF / `SIP INFO`) | O Kamailio retém o `INVITE` da Alice (`100 Trying`), envia `MESSAGE` ao `leadear`, recebe `INFO` (`Signal=#`) respondendo `200 OK`, e liberta o `INVITE` da Alice para `sip:team@conferencia:5070`. `confbridge list 2` passa a mostrar **2 participantes** (`leadear` e `alice`). |
| **5** | **Pedido de funcionário + rejeição `*`** | Com a sala aberta, a **Carol** liga para `sip:team@acme.operador`. O **Leader** recebe o `SIP MESSAGE` com o AoR da Carol e carrega na tecla **`*`** | O Kamailio recebe `INFO` (`Signal=*`), responde `200 OK` ao `INFO`, termina o `INVITE` retido da Carol com **`603 Decline`**; KPI `rejected-conferences` incrementa `+1`; `confbridge list 2` mantém apenas `leadear` e `alice`. |
| **6** | **Saída de participante e fecho pelo chefe (último a sair)** | 1) **Alice** termina a chamada (`Bye`).<br>2) **Leader** termina a chamada (`Bye`). | 1) `BYE` encaminhado ao Asterisk (`confbridge list 2` fica só com `leadear`; sala continua aberta).<br>2) `BYE` do `leadear` fecha a sala (`No conference bridge named '2' found!`) e KPI `active-conferences` desce `-1`. |
| **7** | **Confirmação de sala fechada após saída do chefe** | **Alice** volta a ligar para `sip:team@acme.operador` | Volta a receber **`480 Temporarily Unavailable`**. |

---

## 3. Comandos Úteis de Verificação Durante os Testes

```powershell
# Verificar participantes ativos na Sala de Equipa (ConfBridge 2)
docker exec conferencia asterisk -rx "confbridge list 2"

# Consultar KPIs atualizados via gNMI Get
docker exec gnmi_server python gnmi_client.py get /conference-control/kpis

# Ver logs do Kamailio em tempo real (transicoes da sala de equipa)
docker logs -f kamailio_a
```

**Filtro Wireshark / EdgeShark (`eth0` do `kamailio_a`):**
- Sinalização SIP completa da Sala de Equipa: `sip`
- Ver apenas mensagens de controlo do chefe (`MESSAGE` e `INFO` DTMF): `sip.Method == "MESSAGE" or sip.Method == "INFO"`
