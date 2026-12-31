# Modelo de ameaças

A decisão protege a revisão de mudanças contra silenciamentos excessivos, sobreposição entre equipes, extensão de janelas e autorizações associadas ao alerta errado. A saída é uma previsão condicional.

| Risco | Controle | Risco residual |
|---|---|---|
| Alteração simultânea do plano e do limite | Revisão independente do inventário, baseline e política | O programa não autentica os autores |
| Exportação incompleta, antiga ou filtrada | Conferir origem, horário, quantidade e ambiente | Uma lista vazia válida passa |
| Rótulos divergentes ou dependência comum | Validar o inventário na fronteira do Alertmanager e testar falhas correlacionadas | Dois IDs podem depender da mesma infraestrutura |
| JSON ambíguo ou entrada muito cara | Tipos estritos, chaves únicas, limites de tamanho e de trabalho | Ainda se recomenda isolamento por processo |
| Divulgação em relatórios | Não reproduzir comentários, criadores ou valores de rótulos | IDs e horários revelam informações operacionais |
| Publicação prematura | Testes obrigatórios, pacote instalado em isolamento e conferência do SHA da main | Revisores ainda precisam proteger workflow e branch |

Fora do escopo estão regras de inibição, roteamento, agrupamento, mute_time_intervals, horários de disparo, estado de receptores, replicação entre instâncias e entrega real. Modelar um período passado com uma exportação atual pode omitir silenciamentos já removidos. O modelo não equivale a perícia de incidentes. Não há autenticação de tickets ou consumo de credenciais.

Use arquivos regulares em diretório privado, controlado pelo operador, sem escritores simultâneos. Execute com conta sem privilégios. O projeto não tenta isolar um host comprometido, alterações concorrentes em arquivos ou código de terceiros executado durante instalação.
