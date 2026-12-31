# Plano de validação

Execute os comandos a partir da raiz em um ambiente virtual com Python 3.11+.

```bash
python -m pip install .
python -m unittest discover -s tests -v
python -m pip wheel . --no-deps -w dist
python scripts/smoke.py dist
python scripts/timeline.py
git diff --exit-code -- docs/images/timeline.svg
```

Use uma pasta dist vazia. O teste de instalação remove PYTHONPATH e executa os exemplos fora da árvore de código. Ele exige status 0 para approved, 1 para candidate e 2 para um arquivo inexistente. Compara ainda o JSON completo com a referência versionada.

| Suíte | Verificação |
|---|---|
| test_model | Campos desconhecidos, chaves repetidas, limites, fusos, IDs e filtros |
| test_engine | Aprovação parcial, sobreposição, troca simultânea, comparação e quórum |
| test_cli | Saída de terminal, privacidade de metadados e relatório de referência |
| test_release | Consistência da versão, exemplos, documentos e gráfico |

O teste diferencial usa semente 5683 e 2000 cenários. Para cada um, expande quatro conjuntos de intervalos em 24 instantes discretos. Compara o conjunto de instantes adicionados e as contagens de cada déficit com a solução por eventos. Os testes de precisão verificam também diferenças de um microssegundo.

A [matriz remota](https://github.com/felipewatter/silencescope/actions/workflows/ci.yml) cobre Python 3.11, 3.13 e 3.14 em Ubuntu, Windows e macOS. A evidência de execução é o histórico do Actions. Os cenários são sintéticos e não contatam um servidor real.
