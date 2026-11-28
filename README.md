# Printer Diagnostic

Sistema web para cadastro de impressoras, registro de diagnósticos técnicos e acompanhamento do histórico de atendimentos.

O **Printer Diagnostic** foi desenvolvido como projeto prático de desenvolvimento de software, utilizando Python, Flask e MySQL no backend, com HTML, CSS e JavaScript na interface.

## Objetivo

Centralizar informações de impressoras e diagnósticos técnicos em uma aplicação web, permitindo registrar ocorrências, acompanhar seus status e consultar o histórico.

## Funcionalidades implementadas

- Cadastro de impressoras com marca, modelo, tipo, patrimônio e setor.
- Registro de diagnósticos vinculados a uma impressora e a um problema cadastrado.
- Inclusão de observações no diagnóstico.
- Atualização do status de um diagnóstico.
- Consulta do histórico de diagnósticos, incluindo impressora, problema, observações, status e data.
- Pesquisa instantânea no histórico, com tratamento de diferenças entre letras maiúsculas/minúsculas e acentuação.

### Status dos diagnósticos

A aplicação aceita os seguintes status:

- `aberto`
- `em_andamento`
- `concluido`
- `cancelado`

## Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python | Linguagem do backend |
| Flask | Framework web |
| MySQL | Banco de dados relacional |
| MySQL Connector/Python | Conexão entre Python e MySQL |
| HTML5 | Estrutura da interface |
| CSS3 | Estilização da interface |
| JavaScript | Pesquisa dinâmica no histórico |
| Jinja2 | Renderização de templates no Flask |
| Git | Controle de versão |
| GitHub | Hospedagem do repositório |

## Estrutura do projeto

```text
printer-diagnostic/
├── app.py
├── requirements.txt
├── .gitignore
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

## Requisitos

- Python 3.12 ou compatível com as dependências do projeto.
- MySQL Server 8.x.
- Git.
- `pip` e `venv` (módulos de gerenciamento de pacotes e ambientes virtuais do Python).

> O banco de dados e suas tabelas precisam estar previamente criados. Este repositório ainda não inclui um script de criação ou migração do esquema SQL.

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

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configurar as variáveis de ambiente

A aplicação utiliza variáveis de ambiente para configurar a conexão com o MySQL:

| Variável | Descrição | Valor padrão no código |
|---|---|---|
| `DB_HOST` | Endereço do servidor MySQL | `127.0.0.1` |
| `DB_PORT` | Porta do MySQL | `3307` |
| `DB_USER` | Usuário do banco | `printer_user` |
| `DB_PASSWORD` | Senha do usuário do banco | Obrigatória |
| `DB_NAME` | Nome do banco de dados | `printer_diagnostic` |
| `FLASK_SECRET_KEY` | Chave secreta da aplicação Flask | O código atual possui um fallback local inseguro; configure uma chave própria |

Exemplo para uma sessão de terminal no Ubuntu:

```bash
export DB_HOST="127.0.0.1"
export DB_PORT="3307"
export DB_USER="printer_user"
export DB_PASSWORD="SUA_SENHA_DO_MYSQL"
export DB_NAME="printer_diagnostic"
export FLASK_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

Substitua `SUA_SENHA_DO_MYSQL` pela senha configurada no seu ambiente. Não coloque senhas, tokens ou chaves reais no código-fonte ou no repositório.

> Essas variáveis exportadas ficam disponíveis somente na sessão atual do terminal. Para uso contínuo, configure-as por um mecanismo local e seguro de gerenciamento de ambiente, mantendo os arquivos com credenciais fora do Git.

### 5. Preparar o banco de dados

Crie o banco `printer_diagnostic` e configure as tabelas utilizadas pela aplicação antes de iniciá-la.

Pelo código atual, a aplicação consulta ou grava as tabelas:

- `impressoras`
- `problemas`
- `diagnosticos`

As operações dependem, entre outros, dos campos `impressora_id`, `problema_id`, `observacoes`, `status` e `created_at` na tabela de diagnósticos. O esquema completo deve corresponder às consultas SQL implementadas em `app.py`.

## Execução

Com o ambiente virtual ativado, as variáveis de ambiente configuradas e o banco disponível, execute:

```bash
flask --app app run --host 127.0.0.1 --port 5001
```

Acesse a aplicação no navegador:

```text
http://127.0.0.1:5001
```

> O código atual contém uma chave secreta padrão de desenvolvimento. Antes de qualquer implantação ou publicação em ambiente compartilhado, altere `app.py` para não aceitar esse fallback e exigir `FLASK_SECRET_KEY`. O servidor integrado do Flask é destinado ao desenvolvimento e testes. Para produção, utilize um servidor WSGI apropriado e configure HTTPS, gestão segura de segredos, permissões do banco e demais controles de segurança.

## Banco de dados e integridade

A aplicação utiliza consultas parametrizadas do MySQL Connector/Python. Nas operações de cadastro e atualização, confirma transações com `commit()` e executa `rollback()` quando ocorre erro de banco de dados.

O usuário MySQL utilizado pela aplicação deve possuir somente as permissões necessárias para as operações executadas.

## Segurança

- Mantenha senhas e chaves secretas fora do controle de versão.
- Não publique dumps do banco de dados ou dados reais de atendimento.
- Utilize credenciais específicas para a aplicação, com privilégios mínimos.
- Defina uma `FLASK_SECRET_KEY` forte e exclusiva para cada ambiente.
- Não utilize o servidor de desenvolvimento do Flask para exposição pública.

## Estado do projeto

Este repositório documenta as funcionalidades identificadas na implementação atual. Recursos adicionais, testes automatizados, migrações de banco de dados, autenticação e implantação em produção devem ser documentados quando forem efetivamente implementados.

## Autor

**Nicolas Samuel Corrêa Nascimento**
Técnico em Informática | Graduando em Análise e Desenvolvimento de Sistemas

GitHub: [@Nicolasfjj](https://github.com/Nicolasfjj)
