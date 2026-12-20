# Definition of Ready e Definition of Done — Grupo 18

## Definition of Ready (uma user story pode entrar num sprint se...)
- Tem responsável atribuído no Trello.
- Tem critério de aceitação testável (pedido SIP e resposta esperada, ex.: `INVITE` de externo → `403`).
- Tem estimativa em story points.
- O diagrama de estados ou de sequência correspondente existe ou será feito no mesmo sprint.
- Não depende de uma story ainda por fazer (ou a dependência está identificada).

## Definition of Done (uma user story está concluída quando...)
- O código está no GitHub (`main`) com commit identificado no cartão do Trello.
- Funciona com `docker compose -f compose-proxy-tm.yaml up -d --build` num clone limpo.
- Foi testada com os terminais Twinkle e há captura (`.pcapng`) e/ou prints em `tests/sprint2/`.
- Os resultados esperados vs obtidos estão documentados (ficheiro de testes).
- O diagrama e o README refletem o comportamento real (diferenças documentadas).
- O cartão está em Done com comentário a referir commits e evidências.
