# Instalação e recuperação

O ambiente abaixo presume uma U1 já equipada com MultiACE funcional (Head mode, MMU 1 no T1) e ACE 2 Pro com ace2k. Para instalar esses componentes, consulte a documentação de suas versões. A integração Voxel não realiza flash do ACE nem instala o MultiACE.

## Antes de instalar

1. Confira o funcionamento dos quatro cabeçotes e do ACE, o mapeamento dos slots e a calibração do alimentador.
2. Confirme que a U1 está ociosa, fria e sem impressão ou pausa. Mantenha acesso local ao equipamento.
3. Tenha acesso SSH autorizado à sua própria impressora, com endereço e credenciais próprios; não compartilhe senhas.
4. Guarde os arquivos originais do sistema em local privado. Em particular, os cinco módulos de `/home/lava/klipper/klippy/extras/`: `fm175xx_reader.py`, `filament_detect.py`, `filament_protocol.py`, `print_task_config.py` e `filament_parameters.py`.
5. O script só aceita a versão exata verificada por SHA-256. Se o comando de verificação falhar, pare. Não remova o controle de hashes nem force a instalação.

## Verificar e instalar

No terminal do computador, a partir da raiz deste repositório (substitua `IP_DA_U1` pelo endereço da sua própria U1):

```sh
ssh root@IP_DA_U1 "python3 - check" < scripts/u1_rfid_bambu_integracao.py
```

Somente se retornar `CHECK OK`, se as condições acima forem atendidas e com a impressora ociosa:

```sh
ssh root@IP_DA_U1 "python3 - install" < scripts/u1_rfid_bambu_integracao.py
```

O instalador verifica e guarda os originais em `/oem/voxel_rfid_backup/` antes de modificar os três módulos. Não execute a sonda T3 separadamente depois de integrar; ela foi a etapa de diagnóstico anterior.

Apenas quando o equipamento estiver ocioso e o comando finalizar com sucesso, reinicie a U1 normalmente para carregar a integração. Em seguida, coloque os carretéis nos alimentadores nativos; confirme o reconhecimento no MultiACE e na tela da impressora. Consulte, se necessário:

```sh
ssh root@IP_DA_U1 "grep 'BAMBU_RFID_' /oem/klippylogs/klippy.log | tail -n 20"
```

Se a integração não funcionar, houver erros ou mudar o mapeamento, não insista na impressão. Verifique o log e a correspondência dos filamentos.

## Rollback

Com a impressora ociosa, use o mesmo script:

```sh
ssh root@IP_DA_U1 "python3 - check" < scripts/u1_rfid_bambu_integracao.py
ssh root@IP_DA_U1 "python3 - rollback" < scripts/u1_rfid_bambu_integracao.py
```

Confira `ORIGINAL RFID MODULES RESTORED` e reinicie apenas em estado ocioso. O rollback restaura os módulos originais verificados; não muda a versão do ace2k ou o MultiACE. Se a verificação falhar, preserve os backups e procure assistência. Não substitua arquivos à força.

## Teste de regressão offline

Em um computador, reúna seus cinco módulos **originais** em uma pasta privada fora do Git. Não use arquivos já modificados.

```sh
python3 tests/test_u1_rfid_integracao.py --fixtures-dir /caminho/para/originais
```

O script usa simuladores de hardware e diretórios temporários. Confere o processamento RFID simulado, proteção dos cabeçotes, tags desconhecidas, impressão/pausa, caminhos originais, instalação, idempotência, rejeição de versão desconhecida e rollback byte a byte. Não é substituto de teste físico.

**Atenção:** modificações no sistema podem afetar suporte/garantia e atualizações futuras. Revalide a compatibilidade após qualquer atualização; não aplique novamente antes de verificar os hashes.
