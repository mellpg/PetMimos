# PetMimos

Aplicação web de petshop construída com Django. O projeto combina páginas HTML com autenticação por sessão e uma API REST protegida por Django REST Framework e SimpleJWT.

## Recursos

- Cadastro com confirmação por e-mail.
- Login, logout e recuperação de sessão.
- API REST com tokens JWT e renovação de access token.
- Controle de acesso por proprietário e administrador.
- Cadastro e gestão de pets.
- Agendamento de serviços e compra de produtos.
- Controle de estoque com transações e bloqueio de registros.
- Chatbot com integração à Groq e fallback local.
- Upload de foto de perfil com validação e recodificação da imagem.
- Proteções contra CSRF, IDOR, força bruta e upload de arquivos ativos.

## Tecnologias

- Python 3.13
- Django 6
- Django REST Framework
- SimpleJWT
- SQLite em desenvolvimento
- PostgreSQL ou outro banco via `DATABASE_URL` em produção
- Pillow para processamento de imagens
- Brevo/SMTP ou backend de console para e-mail

## Estrutura

```text
PetMimos/
├── core/                 # API, modelos, views, serializers e testes
├── members/              # Cadastro, login, perfil e confirmação de e-mail
├── petmimos_config/      # Configurações, URLs e middleware do Django
├── core/templates/       # Páginas HTML
├── core/static/          # JavaScript e arquivos estáticos
├── .env.example          # Modelo das variáveis de ambiente
├── manage.py
└── requirements.txt
```

## Configuração local

### 1. Crie o ambiente virtual

Windows:

```powershell
python -m venv venv
venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Instale as dependências

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

### 3. Configure o ambiente

Copie o arquivo de exemplo:

```powershell
Copy-Item .env.example .env
```

Preencha pelo menos:

```env
SECRET_KEY=gere-uma-chave-longa-e-aleatoria
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
```

Para desenvolvimento, o backend de e-mail padrão exibe a confirmação no terminal. Para envio real, configure o SMTP no `.env`.

### 4. Prepare o banco

```powershell
python manage.py migrate
python manage.py createcachetable
```

### 5. Inicie o servidor

```powershell
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`.

## Variáveis de ambiente

| Variável | Descrição |
| --- | --- |
| `SECRET_KEY` | Chave criptográfica obrigatória do Django |
| `DEBUG` | `True` apenas em desenvolvimento |
| `ALLOWED_HOSTS` | Hosts permitidos, separados por vírgula |
| `DATABASE_URL` | URL do banco de produção; sem ela, usa SQLite |
| `CACHE_BACKEND` | Backend de cache do Django |
| `CACHE_LOCATION` | Nome da tabela ou localização do cache |
| `TRUSTED_PROXY_IPS` | IPs de proxies autorizados a enviar `X-Forwarded-For` |
| `JWT_ACCESS_MINUTES` | Validade do access token |
| `JWT_REFRESH_DAYS` | Validade do refresh token |
| `EMAIL_BACKEND` | Backend usado para envio de e-mail |
| `EMAIL_HOST_USER` | Usuário SMTP |
| `EMAIL_HOST_PASSWORD` | Senha ou chave SMTP |
| `GROQ_API_KEY` | Chave opcional da API da Groq |
| `OPENAI_API_KEY` | Chave opcional da API da OpenAI |
| `GEMINI_API_KEY` | Chave opcional da API da Gemini |

Não envie o arquivo `.env` para o GitHub.

## Segurança

Antes de publicar ou usar em produção:

- Defina `DEBUG=False`.
- Configure `ALLOWED_HOSTS` com o domínio real.
- Gere uma `SECRET_KEY` forte e exclusiva.
- Use HTTPS.
- Configure `TRUSTED_PROXY_IPS` somente com os IPs reais dos proxies.
- Use cookies seguros e HSTS.
- Configure `DATABASE_URL` para o banco de produção.
- Não versionar `.env`, `db.sqlite3`, `media/` ou `staticfiles/`.
- Nunca coloque credenciais reais no código ou no `.env.example`.

O projeto ativa cookies `HttpOnly`, `SameSite=Lax`, proteção contra MIME sniffing e cabeçalho `X-Frame-Options: DENY`. Em produção, o Django também ativa cookies seguros, redirecionamento HTTPS e HSTS.

## Testes

Execute:

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python -m pip check
git diff --check
```

Para validar configurações de produção:

```powershell
$env:DEBUG="False"
$env:ALLOWED_HOSTS="localhost,127.0.0.1"
$env:SECRET_KEY="chave-temporaria-apenas-para-o-check"
python manage.py check --deploy
```

Os testes cobrem autenticação, confirmação de e-mail, bloqueio de login, revogação de JWT, upload de imagem, autorização por proprietário e segurança das APIs.

## Principais endpoints

| Método | Rota | Acesso |
| --- | --- | --- |
| `POST` | `/register/` | Público |
| `POST` | `/login/` | Público |
| `POST` | `/logout/` | Sessão |
| `POST` | `/api/auth/session-token/` | Sessão + CSRF |
| `POST` | `/api/token/` | Público |
| `POST` | `/api/token/refresh/` | Público |
| `GET/POST` | `/api/pets/` | JWT |
| `GET/PUT/PATCH/DELETE` | `/api/pets/<id>/` | Proprietário ou administrador |
| `GET/POST` | `/api/bookings/` | JWT |
| `GET/PUT/PATCH/DELETE` | `/api/bookings/<id>/` | Proprietário ou administrador |
| `GET` | `/api/admin/bookings/` | Administrador |
| `GET/POST` | `/api/admin/products/` | Administrador |

## Publicação no GitHub

Antes do primeiro commit:

```powershell
git status --short
git diff --name-only
git ls-files .env db.sqlite3 media staticfiles
git grep -n -I -E "SECRET_KEY|GROQ_API_KEY|OPENAI_API_KEY|GEMINI_API_KEY"
```

Confirme que nenhum arquivo sensível está versionado e que o `git grep` não mostra valores reais de credenciais.
