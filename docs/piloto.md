# Piloto com seu agente de agenda

Use a suíte para verificar como seu agente conduz um agendamento e lida com imprevistos. A versão padrão usa uma agenda em memória e cinco conversas fictícias. Um resultado obtido com o exemplo padrão valida a instalação. Para avaliar seu fluxo, conecte um adaptador do seu próprio agente.

## Como participar

1. Instale e rode a suíte pelo [guia inicial](../README.md#instalar-e-testar).
2. Conecte seu agente a uma agenda de teste pelo [guia de integração](livekit.md). Use dados fictícios em todo o fluxo.
3. Rode o comando abaixo e guarde o código de saída e os IDs dos cenários que passaram ou falharam.

```sh
python -m agenda_voz_ptbr --agent meu_adaptador:create_session --json
```

4. Publique um [relato de piloto](https://github.com/monkeycriative/agenda-voz-ptbr/issues/new?template=relato-piloto.yml). Indique versão do kit, seu resultado e o que ele permitiu verificar. Se a integração for pública, um link para o código ou para a execução de testes ajuda a reproduzir a experiência.

O projeto recebe tanto correções quanto pedidos de novos cenários. Uma pequena falha reproduzível tem mais valor para o piloto do que um número de passes sem contexto. Compartilhe somente dados fictícios, sem transcrições reais, números de telefone, chaves de API ou informações de clientes.

## Participating in English

Run the [offline suite](../README.en.md#install-and-run), connect your agent through the [adapter guide](livekit.md), and open a [pilot report](https://github.com/monkeycriative/agenda-voz-ptbr/issues/new?template=relato-piloto.yml). Reports in English are welcome. Include the kit version, your result, and a minimal example with synthetic data. A public link to your integration or CI run is useful when available.
