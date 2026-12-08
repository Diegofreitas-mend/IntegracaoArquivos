# Técnicas de Integração de Sistemas
## Integração entre Sistema de Vendas e Sistema de Estoque via Transferência de Arquivos — Arvendro Gestão

### Controle de versões

| Versão | Data | Autor | Notas da revisão |
|---|---|---|---|
| 1.0 | 15/09/2026 | Cauã Dacca, Italo Mota e Diego Mendonça | Versão inicial do documento acadêmico |
| 1.1 | 08/12/2026 | Equipe do projeto | Adequação à implementação, transferência e validação automatizada |

## 1. Entendimento dos Objetivos e Requisitos

O objetivo é atualizar o estoque de forma assíncrona a partir de vendas, utilizando arquivos JSON como meio de comunicação, sem depender de chamadas diretas entre os três componentes independentes.

| Código | Título | Implementação |
|---|---|---|
| RF01 | Registro de venda e geração de arquivo | `vendas.py` registra pedidos no terminal e publica JSON em `integracao/saida`. |
| RF02 | Transferência automática de arquivos | `transferencia.py` verifica a saída a cada 2 segundos e move os JSONs para a entrada. |
| RF03 | Validação dos dados recebidos | `validador.py` confere estrutura, identificadores, data, produto, quantidade e saldo. |
| RF04 | Atualização de estoque e organização dos arquivos | `processador.py` baixa o saldo em transação, arquiva sucessos e erros e registra o motivo em log. |
| RF05 | Prevenção de processamento duplicado | `estoque_processados` mantém identificadores de venda e hashes SHA-256 únicos, persistidos na mesma transação da baixa. |

**Requisitos não funcionais:** processamento em poucos segundos para volumes pequenos (meta, não benchmark); acesso local às pastas; componentes executáveis separadamente; arquivos inválidos não interrompem os demais.

## 2. Mapeamento dos Sistemas Envolvidos

- Sistema de Vendas: Python, terminal e persistência do histórico e preços; exporta vendas.
- Componente de Transferência: Python, sem dependência do banco; monitora a saída e move arquivos.
- Sistema de Estoque: Python, terminal e persistência de saldo e duplicidades; consome a entrada.
- Interface web adicional: `app.py` oferece catálogo, vendas, estoque e sincronização manual em uma aplicação local. A interface possui rotas HTTP próprias e agrega dados dos serviços; o fluxo de baixa entre produtor e consumidor continua baseado em JSON.

## 3. Análise de Dados

O contrato mínimo é um objeto JSON UTF-8:

```json
{
  "venda_id": 1001,
  "data_hora": "2026-12-08T15:00:00-03:00",
  "itens": [
    {"produto_id": 1, "quantidade": 2},
    {"produto_id": 2, "quantidade": 1}
  ]
}
```

A implementação de vendas também exporta nome, preço, subtotal e total para fins de histórico. O consumidor utiliza os identificadores, a data e as quantidades. Quantidades são inteiros positivos, os produtos devem existir e o saldo deve ser suficiente para todos os itens. Não há conversão entre formatos; o JSON é lido como objetos Python.

## 4. Segurança e Conformidade

Os arquivos não contêm dados pessoais de clientes. A aplicação adicional possui autenticação; as senhas são armazenadas com salt e hash. A configuração do banco fica no arquivo local `.env`, ignorado pelo Git. Os diretórios de integração devem ser protegidos por permissões do sistema operacional; não há configuração automática dessas permissões. A transferência não interpreta o conteúdo, e o estoque valida antes da baixa.

## 5. Arquitetura da Solução

```text
Sistema de Vendas
       |
       v
integracao/saida/
       |
       v
Componente de Transferência
       |
       v
integracao/entrada/
       |
       v
Sistema de Estoque -- validação e transação no banco
       |                         |
       v                         v
integracao/processados/    integracao/erros/
```

Python 3.11+, json, pathlib, shutil, logging, hashlib, SQLite local ou PostgreSQL/Supabase configurado opcionalmente, pytest, Git e GitHub. Os sistemas usam suas próprias tabelas; não há ESB. O produtor publica arquivos completos por renomeação de um temporário. A transferência usa renomeação no mesmo sistema de arquivos. O estoque persiste baixa e identificadores juntos.

## 6. Plano de Implementação

| Período | Atividade | Responsável planejado |
|---|---|---|
| Semana 1 | Planejamento, arquitetura e contrato JSON | Toda a equipe |
| Semana 2 | Vendas e geração de JSON | Integrante A |
| Semana 3 | Transferência de arquivos | Integrante B |
| Semana 4 | Estoque e validação | Integrante C |
| Semana 5 | Tratamento de erros e logs | Toda a equipe |
| Semana 6 | Duplicidade persistente | Toda a equipe |
| Semana 7 | Integração e testes | Toda a equipe |
| Semana 8 | Documentação e apresentação | Toda a equipe |

O cronograma é o planejado no documento original, não um registro de datas de conclusão. Recursos: Python 3.11+, terminal, Git, editor e três integrantes. Não é necessário servidor externo no modo SQLite.

### Plano de testes

| Cenário | Resultado esperado |
|---|---|
| Venda válida com 2 mouses | Geração, transferência, processamento e saldo de 50 para 48 em base nova |
| Arquivo temporário | Não é transferido |
| Dois arquivos com mesmo nome | Preservação do arquivo na entrada; outro aguarda |
| JSON malformado | Pasta de erros e motivo no log |
| Produto inexistente ou quantidade inválida | Rejeição sem baixa |
| Venda repetida após reinício | Rejeição sem nova baixa |
| Banco indisponível | Arquivo permanece na entrada para nova tentativa |

As suítes existentes e os testes de transferência podem ser executados conforme o README principal. Em 08/12/2026, a execução [GitHub Actions nº 1](https://github.com/Diegofreitas-mend/IntegracaoArquivos/actions/runs/48143675381) aprovou 99 testes sem falhas: 47 na suíte principal, 3 de transferência, 7 de vendas e 42 de estoque. O teste de integração entre processos confirmou a venda de dois mouses, a movimentação do JSON e a baixa de 50 para 48 unidades. A validação utilizou SQLite local; não constitui teste do Supabase real nem medição de desempenho. O Pull Request #15 foi incorporado à branch main após a aprovação dos testes.

## 7. Gestão de Riscos

| Risco | Mitigação |
|---|---|
| Arquivo incompleto ou perdido | Publicação de JSON completo; renomeação no mesmo volume; erros de transferência são registrados |
| Concorrência e colisões | Um executor de transferência por raiz; nomes preservados e restrições únicas no banco |
| Duplicidade | Hash e ID persistentes com transação da baixa |
| Dados inválidos | Validação integral antes de alterar estoque |
| Banco indisponível | Arquivo mantido na entrada para nova tentativa |
| Falha de exportação | Histórico persistente; sincronização web pode repetir a exportação com o mesmo ID |

## 8. Documentação

### Guia rápido de demonstração

Na raiz, instale as dependências com `python -m pip install -r requirements.txt`. Sem .env, o projeto utiliza SQLite local. Para uma demonstração isolada, use a mesma opção `--dados .demo` nos três terminais.

1. Terminal 1: `python transferencia.py --dados .demo` (monitor de saída).
2. Terminal 2: `python estoque.py --dados .demo`; escolha a opção 3 (monitor da entrada).
3. Terminal 3: `python vendas.py --dados .demo`; escolha opção 1, produto 1, quantidade 2, Enter e confirmação s.
4. Observe a transferência e o processamento nos terminais. No estoque, pressione Ctrl+C para sair do monitor e selecione 1 para consultar o saldo.
5. Confira `.demo/integracao/processados/` e os logs. Para testar duplicidade, copie um arquivo já processado de volta à entrada e processe novamente; o saldo não deve diminuir.

Alternativamente, execute `python app.py --dados .demo` e abra http://127.0.0.1:8000. Registre uma venda e use Sincronizar vendas. Não execute o monitor independente junto com a transferência manual para a mesma raiz.

## 9. Monitoramento e Manutenção

O arquivo `integracao/transferencia.log` registra data, arquivo e resultado da transferência; `sistema-estoque/logs/estoque.log` registra processamento, duplicidade e rejeição. O produtor mantém histórico de vendas no banco e apresenta os resultados da exportação no terminal. O monitor usa intervalos fixos de 2 e 3 segundos, respectivamente. A equipe pode registrar problemas em issues e revisar alterações por pull requests. O GitHub Actions executa as suítes automaticamente a cada push e pull request.
