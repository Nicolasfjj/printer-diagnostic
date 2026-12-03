# Printer Diagnostic

Sistema web para cadastro de impressoras, registro de diagnósticos técnicos e acompanhamento do histórico de atendimentos.

O **Printer Diagnostic** é um projeto prático de desenvolvimento de software, construído com Python, Flask e MySQL, com interface em HTML, CSS e JavaScript.

## Objetivo

Centralizar informações de impressoras e diagnósticos técnicos em uma aplicação web, permitindo registrar ocorrências, acompanhar seus status e consultar o histórico de atendimentos.

## Funcionalidades

- Cadastro de impressoras com marca, modelo, tipo, patrimônio e setor.
- Registro de diagnósticos vinculados a impressoras e problemas cadastrados.
- Inclusão de observações técnicas.
- Atualização do status dos diagnósticos.
- Consulta do histórico de atendimentos.
- Pesquisa dinâmica no histórico, com tratamento de diferenças entre maiúsculas, minúsculas e acentuação.
- Validação dos dados recebidos pela aplicação.

### Status dos diagnósticos

A aplicação trabalha com os seguintes status:

- `aberto`
- `em_andamento`
- `concluido`
- `cancelado`

## Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python 3 | Linguagem do backend |
| Flask | Framework web |
| MySQL 8 | Banco de dados relacional |
| MySQL Connector/Python | Conexão com o banco de dados |
| Flask-WTF | Proteção CSRF |
| python-dotenv | Gerenciamento de variáveis de ambiente |
| HTML5 | Estrutura da interface |
| CSS3 | Estilização |
| JavaScript | Interatividade e pesquisa dinâmica |
| Jinja2 | Renderização de templates |
| pytest | Testes automatizados |
| pytest-cov | Análise de cobertura de testes |
| Git | Controle de versão |
| GitHub | Hospedagem do código-fonte |

## Estrutura do projeto

```text
printer-diagnostic/
├── app.py
├── api.py
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
├── README.md
├── static/
│   ├── style.css
│   └── script.js
├── templates/
│   └── index.html
└── tests/
    ├── test_api.py
    ├── test_connection.py
    ├── test_database.py
    ├── test_index.py
    ├── test_security.py
    └── test_validation.py
```

> O arquivo `.env` é criado localmente e não deve ser versionado no Git.

## Requisitos

- Python 3.12 ou compatível com as dependências do projeto.
- MySQL Server 8.x.
- Git.
- Docker (opcional, caso queira executar o MySQL em contêiner).
- `pip` e `venv`.

O banco de dados e suas tabelas precisam estar previamente criados. O repositório ainda não inclui scripts de criação ou migração do esquema SQL.

## Instalação

### 1. Clonar o repositório

```bash
git clone https://github.com/Nicolasfjj/printer-diagnostic.git
cd printer-diagnostic
```

### 2. Criar e ativar o ambiente virtual

No Ubuntu:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar as dependências

Para executar a aplicação:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Para executar os testes automatizados:

```bash
pip install -r requirements-dev.txt
```

## Configuração do ambiente

A aplicação utiliza variáveis de ambiente para gerenciar as configurações de conexão com o banco de dados e a chave secreta do Flask.

Crie um arquivo `.env` na raiz do projeto:

```bash
cp .env.example .env
nano .env
```

Configure as variáveis:

```env
DB_HOST=127.0.0.1
DB_PORT=3307
DB_USER=printer_user
DB_PASSWORD="SUA_SENHA_DO_MYSQL"
DB_NAME=printer_diagnostic

FLASK_SECRET_KEY="SUA_CHAVE_SECRETA"
API_KEY="SUA_CHAVE_DA_API"
```

Gere uma chave secreta forte utilizando Python:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Copie o valor gerado para `FLASK_SECRET_KEY`.

Ajuste as configurações de conexão conforme o ambiente MySQL utilizado.

Restrinja as permissões do arquivo:

```bash
chmod 600 .env
```

**Importante:** nunca publique senhas, tokens ou chaves secretas no código-fonte ou no repositório. O arquivo `.env` está protegido pelo `.gitignore`.

## Banco de dados

A aplicação utiliza três tabelas principais:

| Tabela | Finalidade |
|---|---|
| `impressoras` | Armazenamento dos dados das impressoras |
| `problemas` | Cadastro dos tipos de problemas |
| `diagnosticos` | Registro dos atendimentos e diagnósticos |

A tabela `diagnosticos` utiliza relacionamentos com `impressoras` e `problemas`, além de armazenar observações, status e data de criação.

O esquema SQL precisa corresponder às consultas implementadas em `app.py`.

O usuário MySQL da aplicação deve possuir somente as permissões necessárias para executar suas operações.

## Execução

Com o ambiente virtual ativado, o arquivo `.env` configurado e o banco de dados disponível, execute:

```bash
flask --app app run --host 127.0.0.1 --port 5001
```

Acesse pelo navegador:

```text
http://127.0.0.1:5001
```

O comando utiliza o servidor de desenvolvimento do Flask, destinado a testes e desenvolvimento local.

## Testes automatizados

O projeto possui testes automatizados implementados com `pytest`.

Para executar todos os testes:

```bash
python -m pytest -v
```

Para executar os testes com análise de cobertura:

```bash
python -m pytest --cov=app --cov=api --cov-report=term-missing
```

### Cobertura atual

Na última execução registrada:

| Indicador | Resultado |
|---|---:|
| Testes automatizados | 77 |
| Testes aprovados | 77 |
| Testes reprovados | 0 |
| Cobertura do `app.py` | 99% |
| Cobertura do `api.py` | 98% |
| Cobertura global | 99% |

Os testes contemplam validações, operações de banco de dados, tratamento de erros, conexão e proteção CSRF.

Os resultados podem variar conforme alterações futuras no código.

## Segurança da aplicação

Foram implementados mecanismos de segurança e validação, incluindo:

- Proteção CSRF nas operações POST, utilizando Flask-WTF.
- Consultas SQL parametrizadas para reduzir riscos de SQL Injection.
- Validação de campos obrigatórios, identificadores e limites de caracteres.
- Uso de variáveis de ambiente para credenciais e chaves secretas.
- Ausência de fallback inseguro para `FLASK_SECRET_KEY`.
- Tratamento de exceções e rollback em operações de banco de dados.
- Configurações de cookies de sessão com `HTTPOnly` e `SameSite`.
- Princípio do menor privilégio nas permissões do usuário MySQL.

### Limitações de segurança

A aplicação ainda não possui autenticação nem autorização de usuários.

A proteção CSRF não substitui esses mecanismos. Portanto, a implementação atual não deve ser considerada pronta para disponibilização pública como serviço.

Para um ambiente de produção, são necessários, entre outros controles:

- Autenticação e autorização.
- HTTPS e configuração adequada dos cookies de sessão.
- Servidor WSGI apropriado.
- Gerenciamento seguro de segredos.
- Revisão das permissões do banco de dados.
- Monitoramento, logs e procedimentos de backup.

## API REST

O projeto disponibiliza uma API REST desenvolvida com Flask, permitindo que aplicações externas consultem e manipulem dados de impressoras, diagnósticos e problemas.

### Endereço base

`http://127.0.0.1:5001/api/v1`

### Autenticação

Todas as rotas da API exigem autenticação por chave de API utilizando o cabeçalho HTTP `Authorization: Bearer <API_KEY>`, em que `<API_KEY>` representa a chave configurada no arquivo `.env`.

Configure a variável `API_KEY` no arquivo `.env`. Não compartilhe nem publique sua chave real.

### Endpoints disponíveis

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/impressoras` | Lista as impressoras |
| GET | `/impressoras/<id>` | Consulta uma impressora |
| POST | `/impressoras` | Cadastra uma impressora |
| GET | `/diagnosticos` | Lista os diagnósticos |
| GET | `/diagnosticos/<id>` | Consulta um diagnóstico |
| POST | `/diagnosticos` | Cadastra um diagnóstico |
| PATCH | `/diagnosticos/<id>/status` | Atualiza o status de um diagnóstico |
| GET | `/problemas` | Lista os problemas disponíveis |

### Validações

- Cadastro de impressoras exige marca, modelo, tipo, patrimônio e setor.
- Cadastro de diagnósticos exige identificadores válidos de impressora e problema.
- O campo `observacoes` é opcional.
- Novos diagnósticos recebem automaticamente o status `aberto`.
- Os status permitidos são `aberto`, `em_andamento`, `concluido` e `cancelado`.

### Formato das respostas

Respostas de sucesso utilizam o campo `data`. Nas consultas de listagem, também é retornado o campo `count`.

Respostas de erro utilizam a estrutura `error`, contendo `code` e `message`.

Principais códigos HTTP utilizados: `200`, `201`, `400`, `401`, `404`, `405`, `422`, `500` e `503`.

## Estado do projeto

O projeto possui funcionalidades de cadastro, diagnóstico, acompanhamento de atendimentos, validações e testes automatizados.

O desenvolvimento pode evoluir com a implementação de autenticação, autorização, migrações de banco de dados, melhorias de arquitetura e preparação para implantação em produção.

## Autor

**Nicolas Samuel Corrêa Nascimento**

Técnico em Informática | Graduando em Análise e Desenvolvimento de Sistemas

GitHub: [@Nicolasfjj](https://github.com/Nicolasfjj)
