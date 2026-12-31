# Arquitetura e invariantes

O processo lê a política e até dois inventários de silenciamentos. A interface de terminal delega a validação a model.py e a decisão a engine.py. A biblioteca trabalha em memória. Não há scheduler, rede, acesso ao Alertmanager ou alteração dos arquivos de entrada.

## Cálculo

1. Recortar cada silêncio no horizonte. Avaliar a conjunção de seletores sobre cada conjunto de rótulos. Conservar o ID do silêncio para permitir explicação posterior.
2. Para SS01, subtrair do intervalo de cada par alerta/silêncio a união das aprovações daquele par. Autorizar uma regra não autoriza outra regra simultânea.
3. Para SS02 e SS03, ordenar e unir os intervalos do mesmo alerta. Se o início seguinte coincide com o fim anterior, não há recuperação entre eles. Somar os comprimentos e extrair o máximo.
4. Para SS04, emitir +1 no início e −1 no fim de cada intervalo unido de cada membro. Agregar os eventos do mesmo instante antes de contar os membros disponíveis até o próximo instante. Dessa forma um alerta atingido por duas regras é contado uma única vez.
5. Para SS05, calcular proposta menos referência por subtração de intervalos. A operação inversa mede o tempo recuperado. Mudar uma janela de 10h–11h para 11h–12h adiciona uma hora, mesmo com duração total constante.

O relatório identifica as regras ativas no primeiro instante de déficit máximo. Essa evidência é pontual. Para recuperar a cobertura durante todo o intervalo, simule novamente a proposta completa.

## Custo

Com A alertas, S silêncios e M alternativas por silêncio, a etapa de filtros faz no máximo A × S × M comparações de strings limitadas. Para K intervalos de um alerta, a ordenação custa O(K log K). Cada grupo ordena os seus instantes de transição. O tempo de execução não cresce com o número de segundos do horizonte. O contrato limita o trabalho e a memória em entradas muito amplas.
