# Segurança: nota para o elemento 4 (Logging and Auditing)

O que foi implementado na segurança e o que isso implica para o logging e a auditoria. O detalhe completo está em `docs/iteration2/03_security_and_access_management.md`.

## 1. Contas

| Conta | PostgreSQL | MongoDB | Para que serve |
|---|---|---|---|
| `tvde_admin` | superuser | `root` (authSource `admin`) | instalação, DDL, seeding, gestão de utilizadores, restauros |
| `tvde_app` | DML sem `DELETE`/`TRUNCATE` | role `tvdeAppRole` (authSource `tvde_operations`) | aplicação |
| `tvde_support` | só leitura | `read` em `tvde_operations` | suporte e consultas |
| `tvde_backup` | `pg_read_all_data`, só leitura | `backup` (authSource `admin`) | `pg_dump` e `mongodump` |

As passwords estão no `.env` de cada um (`TVDE_*_PASSWORD`, ver `.env.example`) e são criadas com `python scripts/security_setup.py`.

Depois de fazerem pull, todos têm de correr `docker compose up -d` uma vez. A partir daí, o PostgreSQL pede password a todas as contas, exceto ao `tvde_admin` por `docker exec`.

## 2. Os testes de segurança geram os eventos que tens de demonstrar

O enunciado pede, para cada DBMS, um login com sucesso, um login falhado, uma operação negada, uma mudança de privilégios e uma modificação de dados. O script `python scripts/security_tests.py` já gera os quatro primeiros nos dois DBMS:

| Evento pedido | Teste PostgreSQL | Teste MongoDB |
|---|---|---|
| Login com sucesso | PG-AUTH-01 (`tvde_app`) | MG-AUTH-01 (`tvde_app`) |
| Login falhado | PG-AUTH-02 (password errada) | MG-AUTH-02 (password errada) |
| Operação negada | PG-APP-D1 (`DELETE FROM payment`) e outros | MG-APP-D1 (`deleteMany` em `trip_events`) e outros |
| Mudança de privilégios | PG-ADM-01 (`CREATE ROLE`, `GRANT`, `REVOKE`, `DROP ROLE`) | MG-ADM-01 (`createUser`, `grantRolesToUser`, `revokeRolesFromUser`, `dropUser`) |
| Modificação de dados | não fica gravada (os testes fazem rollback) | MG-APP-02 (insert em `trip_events`, depois removido pelo admin) |

**O que isto significa na prática:**

1. Primeiro ativas o logging e a auditoria (por exemplo `log_connections`, `log_statement` ou pgaudit no PostgreSQL, e o nível de log ou o profiler no MongoDB).
2. Depois corres `python scripts/security_tests.py --no-evidence`. O `--no-evidence` evita reescrever as evidências do ponto 3.
3. Procuras nos logs as entradas desses testes. Para as encontrar:
   - **PostgreSQL:** todas as ligações usam `application_name = tvde_security_tests`. Se incluíres `%a` no `log_line_prefix`, aparece em cada linha.
   - **MongoDB:** todas as ligações usam `appName = tvde_security_tests`, que aparece no log do `mongod` nas linhas de ligação e autenticação.
   - **Hora:** cada teste tem a hora UTC em `evidence/security/access_tests.json`, o que serve para a tabela de evidências e para a reconstrução da timeline do incidente.

A modificação de dados no PostgreSQL tem de ser gerada por ti, com uma operação que fique committed. Por exemplo, um `UPDATE` em `payment.status` feito com `tvde_app`, que é permitido.

## 3. A conta da aplicação não pode mexer nos registos de auditoria

O enunciado pede que demonstres que a conta normal da aplicação não consegue alterar nem apagar os registos de auditoria. A forma como as permissões estão feitas já ajuda:

- **PostgreSQL:** o `tvde_app` só tem permissões nas 7 tabelas do negócio. Se criares uma tabela de auditoria (por exemplo com triggers), ela não recebe permissões para `tvde_app`, a não ser que as dês explicitamente. Não dês. Nota que o `tvde_support` recebe `SELECT` automaticamente em tabelas novas, por causa dos default privileges. Se não quiseres isso, faz `REVOKE`.
- **Os triggers de auditoria funcionam na mesma:** se o trigger tiver de inserir na tabela de auditoria quando o `tvde_app` altera dados, cria a função com `SECURITY DEFINER` e dono `tvde_owner` ou `tvde_admin`. Assim, o `tvde_app` escreve na auditoria só através do trigger e nunca diretamente.
- **MongoDB:** o `tvde_app` só pode usar `driver_locations`, `trip_events` e `notifications`. O teste MG-APP-D5 já prova que não consegue escrever numa coleção chamada `audit_records`. Se usares uma coleção de auditoria, fica protegida automaticamente.
- **Logs do servidor:** o `tvde_app` não consegue desligar o logging (PG-APP-D9: `SET log_statement` é negado) nem ler o log do MongoDB (MG-APP-D7: `getLog` é negado). Podes citar estes testes.
- **Risco que fica:** o `tvde_admin` é superuser/root e consegue apagar ou desligar tudo. Tens de o referir como limitação ("administrator-level tampering risk").

## 4. Passwords nos logs

O `security_setup.py` define as passwords com `SET LOCAL log_statement = 'none'`, por isso o `ALTER ROLE ... PASSWORD` não aparece no log do PostgreSQL mesmo com `log_statement = 'all'`. Se usares pgaudit, confirma que a classe `ROLE` não regista a password. O pgaudit costuma registar o comando, por isso testa-o e documenta-o.

## 5. O que precisamos de combinar

1. A ordem: primeiro ativar o logging, depois correr `security_tests.py --no-evidence` e depois recolher as evidências.
2. Se houver tabelas ou coleções de auditoria, diz-me os nomes, para eu confirmar que o `tvde_app` não tem acesso. Se for preciso, acrescento um teste.
