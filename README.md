# PetMimos

Aplicação web de petshop construída com **Django**, páginas HTML com sessão e API REST autenticada via **Django REST Framework + SimpleJWT**.

## Principais recursos

- Frontend HTML com autenticação por sessão (`home`, `produtos`, `serviços`, `chat`, `perfil`).
- API REST com JWT (`Authorization: Bearer <access>`), renovação automática (`/api/token/refresh/`) e fallback para login em `401`.
- Proteção anti-IDOR (`IsOwnerOrAdmin`) em recursos de `Pet` e `Booking` (retorna `403` para terceiros).
- Rotas administrativas separadas (`IsAdminUser`).
- Controle de estoque e valor total calculados no backend com `Decimal`, `transaction.atomic()` e `select_for_update()`.
- Proteção de login baseada no cache do Django (compatível com múltiplas instâncias).
- Chatbot com Groq e fallback local estruturado, usando `logging` em vez de `print()`.

## Subida local

1. Ative o ambiente virtual e instale as dependências:

   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Configure o ambiente a partir do modelo:

   ```bash
   copy .env.example .env
   ```

   Edite o `.env` com uma `SECRET_KEY` forte e, se quiser usar IA no chatbot, preencha `GROQ_API_KEY`.

3. Execute migrações e crie a tabela de cache (para bloqueio de tentativas de login):

   ```bash
   python manage.py migrate
   python manage.py createcachetable
   ```

4. (Opcional) Crie um administrador:

   ```bash
   python manage.py createsuperuser
   ```

5. Suba o servidor:

   ```bash
   python manage.py runserver
   ```

## Principais endpoints da API (DRF + SimpleJWT)

| Método | Rota | Acesso | Descrição |
| --- | --- | --- | --- |
| `POST` | `/api/token/` | Público | Obtém `access` e `refresh` JWT |
| `POST` | `/api/token/refresh/` | Público | Renova o token `access` |
| `POST` | `/api/auth/session-token/` | Sessão + CSRF | Emite par JWT para usuário logado via HTML |
| `GET` | `/api/products/` | Público | Lista produtos (`POST` restrito a admin) |
| `GET` | `/api/products/<id>/` | Público | Detalhe do produto (`PUT/PATCH/DELETE` admin) |
| `POST` | `/api/products/buy/` | JWT | Compra produto com trava de estoque |
| `GET` | `/api/services/` | Público | Lista serviços |
| `GET/POST` | `/api/pets/` | JWT | Lista/cadastra pets do usuário |
| `GET/PUT/PATCH/DELETE` | `/api/pets/<id>/` | Dono ou Admin | Gestão de pet (anti-IDOR `403`) |
| `GET/POST` | `/api/bookings/` | JWT | Consulta/criação de reservas e compras |
| `GET/PUT/PATCH/DELETE` | `/api/bookings/<id>/` | Dono ou Admin | Detalhe/edição/cancelamento (restaura estoque) |
| `GET` | `/api/admin/bookings/` | Admin | Consulta global administrativa |
| `GET/POST` | `/api/admin/products/` | Admin | Gestão administrativa de produtos |

## Testes e verificação

```bash
python manage.py check
python manage.py test
```

Para validar configurações de produção (defina `DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS` no ambiente):

```bash
python manage.py check --deploy
```
