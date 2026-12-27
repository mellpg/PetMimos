# PetMimos 🐾
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-ff1709?style=for-the-badge&logo=django&logoColor=white)
![JWT](https://img.shields.io/badge/JWT-000000?style=for-the-badge&logo=jsonwebtokens&logoColor=white)

Aplicação web full-stack de petshop construída com **Django**, integrando páginas HTML autenticadas por sessão e uma API REST protegida via **Django REST Framework + SimpleJWT**.

<!-- Opcional: Descomente a linha abaixo quando tiver um GIF ou screenshot na pasta docs/ -->
<!-- ![Demonstração do PetMimos](docs/demo.gif) -->

## Principais recursos

- **Frontend HTML com sessão:** Telas completas para `home`, `produtos`, `serviços`, `chat` e `perfil`.
- **Autenticação híbrida (Sessão + JWT):** API REST protegida por Bearer Token (`Authorization: Bearer <access>`), com renovação automática via `/api/token/refresh/` e redirecionamento para login em respostas `401`.
- **Segurança e controle de acesso:** Proteção anti-IDOR (`IsOwnerOrAdmin`) nos recursos de `Pet` e `Booking` (retornando `403 Forbidden` para terceiros) e segregação de rotas administrativas (`IsAdminUser`).
- **Integridade transacional e financeira:** Cálculo de valores no backend com `Decimal` e controle de estoque protegido contra concorrência usando `transaction.atomic()` e `select_for_update()`.
- **Proteção contra força bruta:** Bloqueio de tentativas de login baseado no cache do Django (compatível com ambientes multi-instância).
- **Assistente virtual resiliente:** Chatbot integrado à API da Groq com fallback local estruturado e monitoramento via `logging` padrão (sem `print()`).
- **Catálogo gerenciado pelo Django Admin:** Produtos ativos são exibidos automaticamente no frontend, com paginação de 6 itens por página.
- **Confirmação de cadastro por e-mail:** Novos usuários ficam inativos até confirmar o link enviado por SMTP ou pelo backend de e-mail configurado.

## Decisões técnicas

- **Controle de concorrência no estoque:** O uso combinado de `transaction.atomic()` com `select_for_update()` bloqueia o registro do produto no banco durante o checkout, impedindo condições de corrida (*race conditions*) e estoque negativo em compras simultâneas.
- **Ponte entre Sessão HTML e API Stateless:** O endpoint `/api/auth/session-token/` valida a sessão ativa e o token CSRF do navegador para emitir um par de tokens JWT, permitindo que o frontend tradicional consuma a API REST com segurança.

## Estrutura do projeto

```text
petmimos/
├── core/               # Models, views, serializers, permissões customizadas e testes
├── petmimos_config/    # Configurações do Django, roteamento principal e SimpleJWT
├── templates/          # Páginas HTML da interface web
├── .env.example        # Modelo de variáveis de ambiente
├── manage.py
└── requirements.txt
```

## Subida local

1. **Crie e ative o ambiente virtual, depois instale as dependências:**

   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Linux / macOS
   python3 -m venv venv
   source venv/bin/activate

   # Instalar dependências
   pip install -r requirements.txt
   ```

2. **Configure as variáveis de ambiente:**

   ```bash
   # Windows
   copy .env.example .env

   # Linux / macOS
   cp .env.example .env
   ```

   Abra o arquivo `.env`, defina uma `SECRET_KEY` segura e, caso queira habilitar a IA no chatbot, preencha a `GROQ_API_KEY`.

3. **Execute as migrações e crie a tabela de cache (para o rate limit de login):**

   ```bash
   python manage.py migrate
   python manage.py createcachetable
   ```

4. **(Opcional) Crie um usuário administrador:**

   ```bash
   python manage.py createsuperuser
   ```

5. **Inicie o servidor de desenvolvimento:**

   ```bash
   python manage.py runserver
   ```

## Publicação no GitHub

Antes de enviar o projeto ao GitHub:

- Não envie `.env`, `db.sqlite3`, `media/` ou `staticfiles/`; o `.gitignore` já protege esses caminhos.
- Revise `git status` e `git ls-files` antes do primeiro commit.
- Nunca coloque a `SECRET_KEY`, senhas de SMTP ou chaves de IA diretamente no código.
- Use `.env.example` como modelo e mantenha valores reais somente no ambiente local ou no provedor de hospedagem.
- Em produção, defina `DEBUG=False`, uma `SECRET_KEY` forte, `ALLOWED_HOSTS` com o domínio real e HTTPS.

O repositório pode ser publicado com o código atual desde que os arquivos sensíveis estejam ignorados. Para produção, ainda é necessário configurar corretamente as variáveis de ambiente e revisar o `check --deploy`.

## Configuração de e-mail

O cadastro envia um link de confirmação usando o backend definido por `EMAIL_BACKEND`.

- Em desenvolvimento, o `.env.example` usa `console.EmailBackend`, que mostra o e-mail no terminal.
- Em produção, use `smtp.EmailBackend` e configure host, porta, TLS/SSL, usuário e senha no ambiente da hospedagem.
- A duração de um plano gratuito ou pago do provedor não é controlada pelo Django. Se o plano ou a credencial expirar, o envio para e o usuário não recebe o link.
- Antes do vencimento, renove o plano ou gere uma nova credencial e atualize o ambiente de produção. Não coloque essa credencial no repositório.
- O código usa `fail_silently=False`: uma falha no SMTP impede a conclusão do cadastro e faz o Django registrar o erro, evitando confirmar uma conta sem enviar o link.

## Principais endpoints da API (DRF + SimpleJWT)

| Método | Rota | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/token/` | Público | Obtém o par de tokens `access` e `refresh` JWT |
| `POST` | `/api/token/refresh/` | Público | Renova o token `access` expirado |
| `POST` | `/api/auth/session-token/` | Sessão + CSRF | Emite par JWT para usuário já autenticado via HTML |
| `GET` | `/api/products/` | Público | Lista produtos (`POST` restrito a admin) |
| `GET` | `/api/products/<id>/` | Público | Detalhe do produto (`PUT/PATCH/DELETE` restrito a admin) |
| `POST` | `/api/products/buy/` | JWT | Realiza compra com trava transacional de estoque |
| `GET` | `/api/services/` | Público | Lista serviços disponíveis |
| `GET/POST` | `/api/pets/` | JWT | Lista ou cadastra pets do usuário autenticado |
| `GET/PUT/PATCH/DELETE` | `/api/pets/<id>/` | Dono ou Admin | Gestão individual de pet (proteção anti-IDOR `403`) |
| `GET/POST` | `/api/bookings/` | JWT | Consulta ou cria reservas de serviços e compras |
| `GET/PUT/PATCH/DELETE` | `/api/bookings/<id>/` | Dono ou Admin | Detalhe, edição ou cancelamento (restaura estoque) |
| `GET` | `/api/admin/bookings/` | Admin | Consulta global de reservas e pedidos |
| `GET/POST` | `/api/admin/products/` | Admin | Gestão administrativa do catálogo de produtos |

## Testes e verificação

Execute a suíte de testes automatizados e a checagem de integridade do Django:

```bash
python manage.py check
python manage.py test
```

Para validar parâmetros de segurança voltados à produção (com `DEBUG=False`, `SECRET_KEY` e `ALLOWED_HOSTS` configurados no `.env`):

```bash
python manage.py check --deploy
```
