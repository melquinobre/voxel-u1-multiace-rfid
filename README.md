# Voxel U1 · MultiACE + Bambu RFID

Projeto experimental da **Voxel Forma 3D**, mantido por Melquisedec Nobre de Melo, para integrar o alimentador Anycubic ACE 2 Pro à Snapmaker U1 e reconhecer carretéis Bambu Lab nos leitores RFID nativos da U1.

**Marco inicial (v0.1.0 — 01/01/2027):** leitura RFID no ACE e nos alimentadores nativos T2–T4, interface MultiACE operacional e impressão de sete cores concluída com sucesso pelo proprietário. O foco é manter a compatibilidade da U1 com o MultiACE e documentar um caminho reproduzível para aprimorar a integração.

> Projeto não oficial, experimental e específico à configuração testada. Não é um firmware completo nem substitui as instruções dos fabricantes. Não instale em uma máquina com versões diferentes sem uma nova análise. Não execute alterações durante uma impressão.

## Configuração validada

| Componente | Configuração |
|---|---|
| Impressora | Snapmaker U1, quatro cabeçotes de 0,4 mm |
| Alimentador externo | Anycubic ACE 2 Pro, MMU 1, firmware ace2k 0.17.1 |
| MultiACE | 2.02+27d185e4, modo Head, MMU associado ao T1 |
| Alimentadores nativos | T2, T3 e T4; leitura Bambu RFID integrada |
| Fatiador do teste bem-sucedido | Snapmaker Orca 2.4.3, perfil MultiACE de oito filamentos lógicos |
| Teste | Sete cores, duas passagens pelas cores, 14 faixas e 13 transições entre faixas |

O Orca Slicer convencional apresentou erro de compatibilidade do bico com PLA nos ensaios anteriores; a impressão validada foi gerada pelo **Snapmaker Orca 2.4.3**. Não declare o Orca convencional validado apenas com base neste repositório.

## Como funciona

- O MultiACE e o ace2k tratam os quatro slots do ACE externo. Este projeto não substitui esses componentes.
- Os filamentos lógicos F1–F4 representam os quatro cabeçotes; F5–F8 representam os slots S1–S4 do ACE. O firmware/host MultiACE resolve as ferramentas virtuais durante a impressão.
- O instalador local adiciona uma leitura alternativa para tags Bambu reconhecidas no leitor original da U1. A etiqueta é somente lida; o código não grava no RFID.
- A integração publica tipo, subtipo e cor dos materiais reconhecidos apenas nos alimentadores nativos T2/T3/T4, com proteção contra alterações durante impressão ou pausa e contra troca de mapeamento. Não altera a configuração do ACE.
- O instalador exige hashes SHA-256 específicos dos arquivos originais, mantém backups e oferece rollback. Não faz flash de firmware nem reinicia automaticamente a impressora.

## Arquivos

| Arquivo | Finalidade |
|---|---|
| [scripts/u1_rfid_bambu_probe.py](scripts/u1_rfid_bambu_probe.py) | Sonda diagnóstica original, somente leitura no T3; não é necessária se usar a integração final. |
| [scripts/u1_rfid_bambu_integracao.py](scripts/u1_rfid_bambu_integracao.py) | Integração testada dos leitores nativos. |
| [tests/test_u1_rfid_integracao.py](tests/test_u1_rfid_integracao.py) | Regressão offline com originais do próprio equipamento. |
| [profiles/Snapmaker_U1_multiACE_0.4.json](profiles/Snapmaker_U1_multiACE_0.4.json) | Perfil de ferramentas virtuais exportado do MultiACE (1 MMU). |
| [models/Voxel_U1_7_Cores_VALIDADO.3mf](models/Voxel_U1_7_Cores_VALIDADO.3mf) | Projeto completo do ensaio validado no Snapmaker Orca. |
| [models/Voxel_Teste_7_Cores_U1.stl](models/Voxel_Teste_7_Cores_U1.stl) | Geometria original do ensaio (STL não guarda cores). |
| [models/Voxel_U1_7_Cores_GCODE_REFERENCIA.zip](models/Voxel_U1_7_Cores_GCODE_REFERENCIA.zip) | G-code original do teste, compactado para referência técnica; não imprima sem conferir a configuração. |
| [docs/INSTALACAO.md](docs/INSTALACAO.md) | Pré-requisitos, verificação, instalação e recuperação. |
| [docs/VALIDACAO.md](docs/VALIDACAO.md) | Mapeamento, parâmetros, sequência e limites da validação. |
| [CHANGELOG.md](CHANGELOG.md) | Histórico de melhorias. |

## Próximos passos

- Validar outras versões do firmware U1 com amostras fornecidas pelo proprietário e novos testes offline.
- Ampliar a matriz de filamentos e tags sem comprometer os leitores originais.
- Validar o Orca Slicer convencional com um perfil compatível com sua arquitetura de ferramentas atual.
- Adicionar ensaios de mudanças de mapeamento, recuperação após reinício, perda de RFID e troca de material.
- Documentar instalação do ACE, adaptador e calibração separadamente, com versões e procedimentos confirmados.

## Créditos e distribuição

- [multiACE](https://github.com/decay71/multiACE): integração do alimentador externo e ferramentas virtuais.
- [Bambu-Research-Group/RFID-Tag-Guide](https://github.com/Bambu-Research-Group/RFID-Tag-Guide): referência pública de formato do RFID Bambu Lab.
- Snapmaker, Anycubic, Bambu Lab e Orca Slicer são projetos/marcas de seus respectivos titulares. Sem associação ou endosso oficial.

Não são distribuídos os arquivos originais do firmware, dumps de tags reais, endereços de rede ou credenciais. Esta versão contém scripts de patch específicos e arquivos de teste. A licença de distribuição do trabalho Voxel será definida pelo mantenedor após revisão das dependências; as licenças de terceiros continuam aplicáveis.
