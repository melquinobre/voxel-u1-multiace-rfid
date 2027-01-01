# Voxel U1 — Bambu RFID nos leitores nativos da Snapmaker U1

**Complemento experimental e independente para [multiACE+](https://github.com/decay71/multiACE)**, idealizado e testado pela Voxel Forma 3D ([@melquinobre](https://github.com/melquinobre)).

[English summary](#english-summary) · [Instalação e rollback](docs/INSTALACAO.md) · [Teste de sete cores](docs/VALIDACAO.md)

## Créditos e inspiração

**Todo o crédito pelo projeto principal multiACE+ é de [@decay71](https://github.com/decay71), seu autor e mantenedor principal, e de seus colaboradores.** O suporte a alimentadores externos, o gerenciamento de múltiplos MMUs, a interface web, as ferramentas virtuais e as trocas de filamento são funcionalidades do projeto original — não foram desenvolvidas pela Voxel.

- **[multiACE+](https://github.com/decay71/multiACE)** — @decay71 e colaboradores. [Documentação e instalação oficial do projeto](https://github.com/decay71/multiACE/wiki).
- **[ace2k](https://github.com/tobecwb/ace2k)** — [@tobecwb](https://github.com/tobecwb), autor do firmware alternativo para o Anycubic ACE 2 Pro. O suporte à leitura de tags Bambu Lab dentro do ACE já existe no ace2k; apenas instalamos e validamos essa funcionalidade.
- **[Bambu Lab RFID Tag Guide](https://github.com/Bambu-Research-Group/RFID-Tag-Guide)** — Bambu Research Group e colaboradores, referência pública para o formato das etiquetas RFID.
- **[Snapmaker Orca](https://github.com/Snapmaker/OrcaSlicer)** e [OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer) — projetos de fatiamento usados nos ensaios.

Obrigado à comunidade que desenvolveu e mantém esses projetos. Este repositório é um complemento experimental, não um fork oficial do multiACE+, nem um firmware completo.

## O que a Voxel corrigiu

Em nosso equipamento, a leitura RFID dos carretéis originais Bambu Lab passou a funcionar no ACE 2 Pro com o ace2k. Entretanto, os leitores dos alimentadores **nativos da Snapmaker U1** continuavam retornando erros de autenticação ao tentar reconhecer os mesmos carretéis.

Nossa contribuição limita-se a essa lacuna:

1. **Leitura alternativa nos leitores nativos T2, T3 e T4:** o script tenta identificar tags Bambu Lab reconhecidas quando a leitura original falha. Não grava nem clona etiquetas.
2. **Integração dos dados de filamento:** aproveita o fluxo de metadados da U1 para preencher material, subtipo e cor reconhecidos, sem apresentar o carretel como filamento oficial Snapmaker. A leitura alternativa não verifica assinatura criptográfica Bambu; não é uma certificação de autenticidade.
3. **Preservação do MultiACE:** a atualização fica restrita a cabeçotes configurados como alimentadores nativos; T1, associado ao ACE neste teste, fica fora da alteração. O patch rejeita atualizações durante impressão ou pausa e mantém o caminho de leitura original.
4. **Instalação reversível:** verificação de versões por SHA-256, backups dos arquivos modificados, verificação de escrita e rollback. Não grava firmware binário nem reinicia a U1 automaticamente.

**Não reescrevemos o MultiACE nem o ace2k, não implementamos o suporte RFID do ACE e não modificamos o firmware do ACE com nossos scripts.** A atualização do ACE para ace2k 0.17.1 foi um procedimento do projeto original.

## Resultado na nossa configuração

**31/12/2026:** reconhecimento de tags Bambu Lab nos alimentadores nativos e no ACE, interface MultiACE e tela da U1 atualizadas, e impressão de teste de sete cores concluída com sucesso pelo mantenedor.

| Componente | Ambiente testado |
|---|---|
| Impressora | Snapmaker U1, quatro cabeçotes de 0,4 mm |
| Alimentador externo | Anycubic ACE 2 Pro, ace2k 0.17.1 |
| MultiACE+ | 2.02+27d185e4, conforme a interface; modo Head, MMU 1 associado a T1 |
| Leitores nativos | T2, T3 e T4 (PLA Lite e PLA Glow observados) |
| Fatiador confirmado | Snapmaker Orca 2.4.3, perfil de 8 filamentos lógicos do MultiACE |
| Ensaio de impressão | Sete cores, duas sequências, 14 faixas e 13 transições entre faixas |

A leitura de RFID de outros materiais, outras versões de firmware e combinações de equipamentos não foi validada. O Orca Slicer convencional apresentou incompatibilidade durante os ensaios; o projeto fatiado com sucesso foi gerado no **Snapmaker Orca 2.4.3**. O teste físico foi confirmado pelo proprietário; os testes de regressão também passaram em hardware simulado com os módulos originais fornecidos por ele.

## Arquivos e documentação

| Arquivo | Finalidade |
|---|---|
| [Integração RFID](scripts/u1_rfid_bambu_integracao.py) | Patch experimental dos leitores nativos T2–T4. |
| [Sonda T3](scripts/u1_rfid_bambu_probe.py) | Diagnóstico anterior à integração final; não precisa ser instalado separadamente. |
| [Instalação e rollback](docs/INSTALACAO.md) | Pré-requisitos, verificação de versão, instalação e recuperação. |
| [Regressão offline](tests/test_u1_rfid_integracao.py) | Testes com os módulos originais do equipamento e hardware simulado. |
| [Perfil de ferramentas virtuais](profiles/Snapmaker_U1_multiACE_0.4.json) | Perfil exportado do multiACE+ para 1 MMU, adaptado ao cenário de teste. |
| [Projeto 3MF validado](models/Voxel_U1_7_Cores_VALIDADO.3mf) | Ensaio de sete cores com o perfil utilizado no Snapmaker Orca. |
| [Modelo STL](models/Voxel_Teste_7_Cores_U1.stl) | Geometria da torre de teste; STL não guarda cores. |
| [G-code de referência (ZIP)](models/Voxel_U1_7_Cores_GCODE_REFERENCIA.zip) | Exportação original do ensaio, para auditoria; não execute em outra configuração sem revalidar. |
| [Validação](docs/VALIDACAO.md) | Dados do teste, mapeamento, sequência e limites. |
| [Changelog](CHANGELOG.md) | Histórico exclusivamente das contribuições e testes da Voxel. |

## Antes de testar

Instale e configure o MultiACE e o ace2k seguindo a documentação de seus respectivos autores. A integração Voxel exige a configuração exata descrita acima e arquivos originais com hashes conhecidos. **Não force a instalação em versões desconhecidas, não altere a máquina durante uma impressão e faça backup antes de começar.** Veja o [guia de instalação e recuperação](docs/INSTALACAO.md).

Contribuições, relatos de compatibilidade e sugestões são bem-vindos nas [Issues deste repositório](https://github.com/melquinobre/voxel-u1-multiace-rfid/issues) quando dizem respeito às nossas alterações. Para problemas no projeto principal, consulte primeiro a documentação e as orientações de suporte do multiACE+ ou do ace2k.

## Licenças e responsabilidade

MultiACE+ e ace2k são projetos sob GNU GPLv3; seus códigos e licenças pertencem aos respectivos autores. A licença GPLv3 também consta do módulo original `print_task_config.py` da U1. Consulte [CREDITS.md](CREDITS.md) para atribuição, escopo e termos de terceiros. Não foi atribuído um licenciamento geral novo aos demais materiais Voxel sem decisão específica do mantenedor.

Este projeto não é afiliado, endossado ou mantido por Snapmaker, Anycubic ou Bambu Lab. Não inclui os módulos originais completos da impressora, firmware binário, dumps de etiquetas reais, IPs da rede privada ou credenciais.

## English summary

This is an independent, experimental companion to **[multiACE+ by @decay71](https://github.com/decay71/multiACE)**. Full credit for multiACE+ and its external-MMU and virtual-tool functionality goes to its original author and contributors. **[ace2k by @tobecwb](https://github.com/tobecwb/ace2k)** already provides Bambu spool RFID reading inside the Anycubic ACE 2 Pro. We did not develop those systems.

Our specific contribution is an alternate read-only RFID path for known Bambu Lab spool tags on the **native Snapmaker U1 feeders T2–T4**, with material and color metadata integration, runtime guards, strict version checks, backup and rollback. It relies on the public [Bambu Research Group RFID documentation](https://github.com/Bambu-Research-Group/RFID-Tag-Guide). It does not write tags, flash the ACE, or change the MultiACE configuration. The seven-color test succeeded on our U1 with multiACE+ and ace2k 0.17.1, using Snapmaker Orca 2.4.3. Other versions are not validated. See the Portuguese installation and validation documentation before attempting any change.
