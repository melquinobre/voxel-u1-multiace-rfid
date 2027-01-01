# Validação de sete cores

A impressão física foi relatada como bem-sucedida pelo proprietário. A validação abaixo também foi conferida nos arquivos originais do projeto e G-code gerado em 31/12/2026.

| Filamento no fatiador (1-based) | Código de ferramenta (0-based) | Origem | Cor de referência |
|---|---|---|---|
| F1 | T0 | T1 / ACE, reservado | Não usado na torre |
| F2 | T1 | Cabeçote nativo T2 | Rosa PLA Glow |
| F3 | T2 | Cabeçote nativo T3 | Cinza PLA Lite |
| F4 | T3 | Cabeçote nativo T4 | Preto PLA Lite |
| F5 | T4 | ACE MMU1 / S1 | Cinza claro |
| F6 | T5 | ACE MMU1 / S2 | Vermelho |
| F7 | T6 | ACE MMU1 / S3 | Laranja PLA Lite |
| F8 | T7 | ACE MMU1 / S4 | Verde PLA Lite |

Os códigos T0–T7 do G-code representam ferramentas **lógicas**, e não oito cabeçotes físicos. Não execute esse G-code no firmware comum sem MultiACE.

Ordem da torre (baixo para cima): F5 → F2 → F6 → F3 → F7 → F4 → F8, repetida duas vezes. São 14 faixas de 1,2 mm no modelo (30 × 30 × 16,8 mm) e 13 transições de cor entre faixas. Os comandos iniciais repetidos do G-code são da preparação, não faixas adicionais.

## Fatiamento confirmado no arquivo

- Snapmaker Orca 2.4.3; perfil MultiACE de oito filamentos lógicos com base na U1 0,4 mm.
- PLA em todos os filamentos; bico 220 °C e placa texturizada 65 °C.
- Altura de camada 0,20 mm; primeira camada 0,25 mm; 84 camadas.
- Duas paredes; torre de purga habilitada.

Importe o perfil de ferramentas virtuais pelo fatiador compatível e abra o **3MF como projeto**, não como mero modelo. Confira os materiais reais e suas temperaturas conforme os fabricantes, o mapeamento em MultiACE, a posição da torre de purga, a prévia por cor e as ferramentas lógicas antes de enviar. Use o fluxo de envio/preflight indicado pela versão instalada do MultiACE. Observe de perto a primeira impressão de uma configuração nova.

O G-code preservado no ZIP serve para auditoria/estudo; é específico da máquina e dos materiais daquele teste. Não é uma indicação de que outros equipamentos têm o mesmo mapeamento ou calibração. Gere um novo G-code a partir do projeto para outra configuração.

## Verificação dos arquivos

Hashes SHA-256 publicados em `SHA256SUMS` na raiz do repositório. Os testes de regressão offline dos scripts passaram com os módulos originais do equipamento e hardware simulado. Não foram feitos novos testes físicos na publicação. Nenhuma alegação de compatibilidade é feita para outros firmwares, modelos de ACE ou versões do slicer.
