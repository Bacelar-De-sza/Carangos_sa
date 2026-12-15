# Guia rápido de Git e GitHub

## Líder: publicar a estrutura inicial

1. Extraia o ZIP e abra a pasta `carangos_sa` no editor/terminal. Não envie o ZIP como se fosse o projeto.
2. Crie um repositório vazio chamado `carangos_sa` no GitHub (sem gerar README, licença ou gitignore). Sugestão: privado durante o desenvolvimento, com acesso do professor garantido antes da entrega.
3. Execute dentro da pasta local:

```bash
git init
git add .
git commit -m "Cria estrutura inicial do projeto"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/carangos_sa.git
git push -u origin main
```

Substitua `SEU_USUARIO` pelo usuário real. Se o Git solicitar identificação, configure seu nome e e-mail conforme sua própria conta GitHub:

```bash
git config user.name "Seu nome"
git config user.email "Seu e-mail cadastrado no GitHub"
```

Pode ser usado o e-mail noreply disponibilizado nas configurações da conta. Não compartilhe senhas. Em Settings → Collaborators → Add people, convide os três colegas. Eles precisam aceitar o convite.

## Cada integrante: trabalhar na própria máquina

```bash
git clone https://github.com/SEU_USUARIO/carangos_sa.git
cd carangos_sa
```

Cada pessoa cria apenas a branch correspondente ao seu setor:

| Setor | Comando |
|---|---|
| Operacional | `git switch -c operacional` |
| Estoque | `git switch -c estoque` |
| Financeiro | `git switch -c financeiro` |
| RH | `git switch -c rh` |

O líder, que já tem a pasta conectada, não precisa cloná-la novamente; basta criar a branch.

Exemplo de commit para o integrante do Estoque:

```bash
git status
git add estoque.py
git commit -m "Implementa cadastro de insumos"
git push -u origin estoque
```

Nas próximas alterações, `git push` basta após o commit. Cada pessoa deve fazer seus próprios commits, com sua própria identificação Git.

## Integrar na main

No GitHub, abrir um Pull Request da branch do setor para `main`. Revisar e selecionar **Create a merge commit** (evitar squash para preservar o histórico individual). Os outros integrantes, com alterações locais já commitadas, atualizam sua branch com:

```bash
git fetch origin
git merge origin/main
```

Conversem antes de editar arquivos compartilhados. Em caso de conflito, revisar as linhas conflitantes em conjunto; não sobrescrever a contribuição do colega.

Para testar a versão integrada localmente, com alterações locais já salvas:

```bash
git switch main
git pull origin main
python main.py
```

Antes da entrega, verificar no GitHub os commits dos quatro integrantes, os relatórios e PDFs dos fluxogramas, e garantir que o professor consiga abrir o repositório.
