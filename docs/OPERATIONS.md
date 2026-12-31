# Procedimento de revisão

1. Defina o serviço e um conjunto mínimo de sinais independentes. Inclua os alertas de segurança raros. Compare os rótulos com os que chegam ao Alertmanager.
2. Reserve uma pasta privada para cada análise. Registre horário UTC, origem, revisão do inventário e hash dos arquivos no processo interno de mudança. Guarde o conteúdo fora do Git público.
3. Obtenha uma exportação completa por um processo de leitura autorizado. Confirme que a resposta inclui janelas futuras. Verifique se a quantidade é plausível, especialmente quando o retorno é vazio.
4. Modele a proposta numa cópia. Para novos silêncios, use IDs provisórios exclusivos na proposta e na autorização. O Alertmanager pode criar outros IDs. Após a implantação, revise esses vínculos com os valores reais.
5. Execute a CLI com a referência. Um relatório com SS01 exige revisão do vínculo e do intervalo. Em SS02 ou SS03 reduza a duração. Em SS04 reconstrua a sobreposição a partir de worstAt e mutedBy. Em SS05 examine os novos trechos, inclusive mudanças de horário.
6. Diante de código 2, preserve a entrada original e investigue versão, formato ou limites. Não transforme um erro em uma lista vazia. Um estado desconhecido interrompe a aprovação.
7. Repita com a escala corrigida, confirme com o responsável e use o procedimento de mudança da equipe. Teste separadamente o receptor e a rota. Se a situação real divergir, interrompa a manutenção e peça a revisão dos silenciamentos pelo operador autorizado.

## Publicação

Mantenha a versão em pyproject.toml, no pacote e nas notas de release. O workflow só publica após sucesso da matriz em push para main no repositório oficial. O job de empacotamento produz wheel a partir do sdist e testa a instalação. O job final baixa o artefato da mesma execução, confere as somas e verifica o commit atual da main. Uma release existente é preservada. Uma tag avulsa interrompe o processo. Revise manualmente qualquer publicação incompleta antes de retomar.

Para conferir os downloads em Linux, coloque os dois pacotes e SHA256SUMS em pasta limpa e execute `sha256sum -c SHA256SUMS`. A soma detecta corrupção. Confirme a origem dos arquivos separadamente.
