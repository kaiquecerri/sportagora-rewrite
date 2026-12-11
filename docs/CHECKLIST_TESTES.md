# Checklist de testes manuais

Pré-requisitos: Docker Desktop aberto, `docker compose up -d --build` na raiz, `npm run dev` em `web/`, abrir http://localhost:5173.
Use 2 contas: **A** (organizador) e **B** (comum). Mailpit (e-mails): http://localhost:8025.
Sempre que o backend mudar: `docker compose up -d --build api`.

## 1. Cupom (valor fixo + limite por usuário)
- [ ] Em um evento seu > Gerenciar > Cupons: criar cupom em R$ e outro em %.
- [ ] Definir "limite por usuário = 1"; usar o cupom 2x com a conta B: a 2ª deve ser recusada.
- [ ] Cupom em R$ maior que o ingresso não gera valor negativo (fica grátis/0).

## 2. Fila de espera com prazo
- [ ] Ingresso grátis com 1 vaga: B1 pega, B2 entra na fila.
- [ ] B1 cancela: B2 recebe notificação com prazo para resgatar.
- [ ] B2 deixa o prazo vencer: a vaga passa para o próximo (ou volta ao estoque).

## 3. Compra em grupo
- [ ] "Comprar para o grupo": colar e-mails (vírgula/linha). Ver ✓/motivo por e-mail.
- [ ] E-mail sem conta, já inscrito e vaga esgotada aparecem com motivo.
- [ ] Cada amigo recebe notificação; em ingresso pago, cada um paga o seu.

## 4. Transferir ingresso pago
- [ ] Meus ingressos > Transferir (ingresso pago) para e-mail de outra conta: some de B, aparece no destino, mesmo QR.
- [ ] Não deixa transferir: grátis, já usado, evento já iniciado, para si mesmo, para quem já está inscrito.

## 5. Clonar evento
- [ ] "Clonar evento": novo evento ~7 dias à frente, mesmas horas, ingressos copiados sem vendas, sem banner.
- [ ] Respeita limite do plano (conta grátis no limite recebe erro).

## 6. Preço por lote
- [ ] Ingresso sem vendas > "Preço por lote": 2 lotes (soma = quantidade). Salvar.
- [ ] Soma errada é recusada; após 1ª venda o botão some.
- [ ] Comprar até virar o lote: preço sobe e selo do lote muda.
- [ ] Quem reservou no lote 1 e paga depois do lote 2 começar ainda paga o preço do lote 1.
- [ ] "Remover lotes" volta ao preço fixo.

## 7. Seguir organizador
- [ ] Página do evento mostra "Organizado por X" + "Seguir organizador" (não aparece para o próprio dono).
- [ ] B segue A; A publica evento novo: B recebe notificação. Deixar de seguir: não recebe mais.
- [ ] Sem login, clicar em seguir leva ao login e volta.

## 8. Busca salva com alerta
- [ ] Home: aplicar filtro (esporte/cidade/UF/texto) > "Salvar busca e me avisar"; aparece o chip com ✕.
- [ ] Publicar evento que bate com o filtro: notificação "alerta de busca". Que não bate: nada.
- [ ] Limite de 10 buscas; remover pelo ✕.
- [ ] Organizador não é avisado do próprio evento.

## 9. Indicação com recompensa
- [ ] Perfil > "Indique e ganhe": copiar link (`/register?ref=ID`).
- [ ] Abrir o link em janela anônima: cadastro mostra aviso "Você foi indicado".
- [ ] Novo usuário paga o 1º ingresso: os dois recebem R$ 10 de crédito (perfil mostra saldo + notificação).
- [ ] Próximo ingresso pago sai R$ 10 mais barato. Estorno/expirar a reserva devolve o crédito.
- [ ] Código inválido no link não quebra o cadastro.

## 10. Perguntas e respostas
- [ ] Evento > "Perguntas e respostas": B pergunta; A (dono) é notificado e vê campo "Responder".
- [ ] A responde: resposta aparece para todos; B é notificado. Não dá para responder 2x.
- [ ] Sem login, perguntar leva ao login. Não-dono não vê campo de resposta.

## 11. Selos de participação
- [ ] Perfil > "Selos de participação": todos apagados para conta nova.
- [ ] Após check-in (QR) em 1 evento: "Primeira prova" acende; 5, 10 e 25 eventos acendem os demais.

## 12. Regressão geral
- [ ] Cadastro + confirmar e-mail (Mailpit) + login + logout + esqueci a senha.
- [ ] Criar/editar evento, banner, favoritar, compartilhar, calendário .ics, denunciar.
- [ ] Inscrição grátis, pagamento fake (/pay/fake), estorno, QR, check-in.
- [ ] Notificações (sino), Planos, Pratique (mapa), painel do organizador, Admin (usuários, eventos, repasses, denúncias, locais, esportes).
- [ ] Páginas Termos, Privacidade e 404.

## 12b. Itens grandes (novos)
- [ ] **Exportar CSV**: Portaria do evento > "Exportar CSV" baixa a lista (abre no Excel com acentos corretos).
- [ ] **Auditoria**: Admin > Auditoria lista quem fez o quê (criar/editar/excluir usuário, denúncia, local, repasse).
- [ ] **Ações em lote**: Admin > Denúncias: marcar várias abertas, "Descartar selecionadas" / "Remover eventos" (pede confirmação). Admin > Usuários em lote só pela API (POST /admin/users-batch).
- [ ] **Patrocinadores**: dono do evento vê o formulário (nome, link http/https, logo); logo aparece clicável na página; "javascript:" é recusado; máx. 8; só o dono remove.
- [ ] **Resultado**: dono cola a classificação (um por linha, "Nome | tempo"); aparece como lista numerada; salvar de novo substitui.
- [ ] **Galeria de fotos**: só depois do início do evento e só para quem fez check-in (ou o dono); máx. 20 por pessoa; autor e dono podem remover.
- [ ] **Pratique**: local selecionado > nota 1-5 + comentário (uma por pessoa, reenviar atualiza); envio de fotos (máx. 5 por pessoa); admin pode remover foto pela API.
- [ ] **Check-in offline**: Portaria com a rede desligada (DevTools > Offline): validar um código guarda na fila ("aguardando conexão"); ao voltar a rede a fila é enviada sozinha ou por "Enviar agora"; códigos inválidos aparecem como recusados.
- [ ] **Web push**: precisa de VAPID_PUBLIC_KEY/VAPID_PRIVATE_KEY no .env (gere com `python api/scripts/gen_vapid.py`) e HTTPS (ou localhost). Notificações > "Ativar neste aparelho"; gere uma notificação (ex.: pergunta respondida) e confira o aviso no sistema. Sem as chaves o botão nem aparece.
- [ ] **Idioma**: seletor PT/EN/ES no cabeçalho troca menu, busca, rodapé e modo escuro; a escolha é lembrada. (As telas internas ainda estão só em português.)

## 13. Responsividade (celular 375px, tablet 768px, desktop)
- [ ] Sem rolagem horizontal em: Home, Evento, Login, Cadastro, Pratique, Planos, Perfil, Meus ingressos, Admin.
- [ ] Formulários de grupo, lotes, transferir e perguntas usáveis no celular (botões clicáveis, texto não corta).
- [ ] Modo claro e escuro legíveis.

## Resultado dos testes automáticos (11/12/2026)
- Backend: ruff limpo, 633 testes passando, cobertura >= 95%.
- Frontend: vue-tsc limpo, 55 testes (vitest), build de produção OK.
- Navegador (páginas públicas, 375/768/desktop): sem overflow horizontal, sem erros de console; troca de idioma verificada.
- Não verificado em navegador logado (precisa das suas credenciais): perfil, meus ingressos, admin, envio de fotos, push real.
