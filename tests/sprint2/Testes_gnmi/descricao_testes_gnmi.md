# Descrição dos Testes — Monitorização de KPIs (YANG e gNMI)

## 1. Ambiente
- **Serviço:** contentor `gnmi_server` (`src/gnmi/`), porta TCP `50051` (gNMI) e porta UDP `9999` (eventos KPI enviados pelo Kamailio).
- **Modelo YANG:** `yang/conference-control.yang`.
- **Ferramentas:** `src/gnmi/gnmi_client.py` e `pyang`.

Arranque (a partir da pasta `src/`):
```powershell
docker compose -f compose-proxy-tm.yaml up -d --build gnmi_server
```

---

## 2. Testes Executados

### Teste 1 — Validação do Modelo YANG (`pyang`)
```powershell
docker run --rm -v "${PWD}/yang:/yang:ro" src-gnmi_server pyang -f tree /yang/conference-control.yang
```

Resultado:
```text
module: conference-control
  +--rw conference-control
     +--ro kpis
        +--ro persistent
        |  +--ro total-conferences?           uint64
        |  +--ro failed-conferences?          uint64
        |  +--ro failed-server-unavailable?   uint64
        |  +--ro failed-network?              uint64
        |  +--ro rejected-conferences?        uint64
        |  +--ro active-conferences?          uint32
        |  +--ro last-updated?                string
        +--ro non-persistent
           +--ro total-conferences?           uint64
           +--ro failed-conferences?          uint64
           +--ro failed-server-unavailable?   uint64
           +--ro failed-network?              uint64
           +--ro rejected-conferences?        uint64
           +--ro active-conferences?          uint32
           +--ro last-updated?                string
```
O modelo compilou sem erros, com os contadores em leitura apenas (`ro`) separados em `persistent` e `non-persistent`.

---

### Teste 2 — `gNMI Capabilities`
```powershell
docker exec gnmi_server python gnmi_client.py capabilities
```

Resultado:
```text
gNMI Version: 0.8.0
Supported Models:
  - conference-control (org=ACME Operador - IGRS 2026/27, version=2026-12-20)
Supported Encodings: ['JSON', 'JSON_IETF']
```

---

### Teste 3 — Eventos KPI, `gNMI Get` e `gNMI Subscribe`
Envio de eventos para `UDP/9999` (início/fim de conferência, falha de servidor, falha de rede e rejeição) seguido de consulta `Get` e `Subscribe` (`ONCE`):
```powershell
docker exec gnmi_server python gnmi_client.py emit conference_started
docker exec gnmi_server python gnmi_client.py emit conference_failed_server
docker exec gnmi_server python gnmi_client.py emit conference_failed_network
docker exec gnmi_server python gnmi_client.py emit conference_rejected
docker exec gnmi_server python gnmi_client.py emit conference_ended
docker exec gnmi_server python gnmi_client.py get /conference-control/kpis
docker exec gnmi_server python gnmi_client.py subscribe /conference-control/kpis --mode once
```

Resultado (`Get`):
```text
Path: /conference-control/kpis
{
  "persistent": {
    "total-conferences": 1,
    "failed-conferences": 2,
    "failed-server-unavailable": 1,
    "failed-network": 1,
    "rejected-conferences": 1,
    "active-conferences": 0,
    "last-updated": "2026-12-20T20:41:50Z"
  },
  "non-persistent": {
    "total-conferences": 1,
    "failed-conferences": 2,
    "failed-server-unavailable": 1,
    "failed-network": 1,
    "rejected-conferences": 1,
    "active-conferences": 0,
    "last-updated": "2026-12-20T20:41:50Z"
  }
}
```

Resultado (`Subscribe --mode once`):
```text
[1] /conference-control/kpis: {"persistent": {"total-conferences": 1, "failed-conferences": 2, "failed-server-unavailable": 1, "failed-network": 1, "rejected-conferences": 1, "active-conferences": 0, "last-updated": "2026-12-20T20:41:50Z"}, "non-persistent": {"total-conferences": 1, "failed-conferences": 2, "failed-server-unavailable": 1, "failed-network": 1, "rejected-conferences": 1, "active-conferences": 0, "last-updated": "2026-12-20T20:41:50Z"}}
[sync_response=true]
```

---

### Teste 4 — Persistência após Reinício do Serviço
```powershell
docker restart gnmi_server
docker exec gnmi_server python gnmi_client.py get /conference-control/kpis
```

Resultado:
```text
Path: /conference-control/kpis
{
  "persistent": {
    "total-conferences": 1,
    "failed-conferences": 2,
    "failed-server-unavailable": 1,
    "failed-network": 1,
    "rejected-conferences": 1,
    "active-conferences": 0,
    "last-updated": "2026-12-20T20:41:50Z"
  },
  "non-persistent": {
    "total-conferences": 0,
    "failed-conferences": 0,
    "failed-server-unavailable": 0,
    "failed-network": 0,
    "rejected-conferences": 0,
    "active-conferences": 0,
    "last-updated": "2026-12-20T20:41:55Z"
  }
}
```
Após o reinício, `persistent` manteve os valores anteriores e `non-persistent` voltou a `0`.

---

## 3. Captura de Tráfego (`gnmi-kpis.pcap`)
O ficheiro `gnmi-kpis.pcap` (87 pacotes) foi capturado no contentor `gnmi_server` logo após o reinício do Teste 4:
1. **`gNMI Capabilities`** (`TCP/50051`).
2. **`gNMI Get` inicial** (`TCP/50051`): `persistent` com os contadores da sessão anterior (`total=1`, `failed=2`, `failed-server-unavailable=1`, `failed-network=1`, `rejected=1`, `active=0`) e `non-persistent` a `0`.
3. **Eventos KPI em `UDP/9999`**: `conference_started`, `conference_failed_server`, `conference_failed_network`, `conference_rejected` e `conference_ended`.
4. **`gNMI Get` final** (`TCP/50051`): `persistent` acumulado (`total=2`, `failed=4`, `failed-server-unavailable=2`, `failed-network=2`, `rejected=2`, `active=0`) e `non-persistent` apenas com a sessão atual (`total=1`, `failed=2`, `failed-server-unavailable=1`, `failed-network=1`, `rejected=1`, `active=0`).
5. **`gNMI Subscribe` (`ONCE`)** (`TCP/50051`): notificação com os mesmos valores e `sync_response=true`.

Filtros Wireshark:
- Eventos KPI: `udp.port == 9999`
- Mensagens gNMI: `tcp.port == 50051` ou `http2`
