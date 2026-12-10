<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <article class="mx-auto max-w-3xl space-y-6 leading-relaxed text-ink">
    <header>
      <h1 class="text-3xl font-extrabold text-heading">Termos de uso</h1>
      <p class="mt-1 text-sm text-ink-mute">Versão 2026-12</p>
    </header>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">1. O que é o Sport Agora</h2>
      <p>
        O Sport Agora é uma plataforma para divulgar, encontrar e se inscrever em eventos esportivos. Pessoas
        organizadoras publicam eventos e ingressos; participantes se inscrevem neles.
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">2. Quem pode usar</h2>
      <p>
        É preciso ter pelo menos 14 anos e informar dados verdadeiros. Você é responsável por manter sua senha em
        segredo e por tudo que acontece na sua conta.
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">3. Regras de conduta</h2>
      <ul class="list-disc space-y-1 pl-6">
        <li>Não publique eventos falsos, enganosos ou ilegais.</li>
        <li>Não use o site para assediar, discriminar ou enganar outras pessoas.</li>
        <li>Não tente burlar a segurança, sobrecarregar o serviço ou acessar contas alheias.</li>
        <li>Imagens e textos que você envia devem ser seus ou ter autorização de uso.</li>
      </ul>
      <p>Conteúdo que viole estas regras pode ser removido e a conta pode ser desativada.</p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">4. Eventos e ingressos</h2>
      <p>
        Quem organiza o evento é o único responsável por ele: data, local, segurança, preço e entrega do que foi
        anunciado. O Sport Agora apenas intermedeia a divulgação e a inscrição. Ingressos pagos seguem as regras de
        cancelamento e estorno informadas no momento da compra.
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">5. Encerramento da conta</h2>
      <p>
        Você pode excluir sua conta a qualquer momento no seu perfil. Podemos suspender ou encerrar contas que
        descumpram estes termos.
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">6. Responsabilidade</h2>
      <p>
        O serviço é oferecido como está, sem garantia de disponibilidade contínua. Atividades físicas envolvem
        riscos: participe de acordo com sua condição de saúde.
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">7. Mudanças</h2>
      <p>
        Estes termos podem mudar. Quando houver alteração relevante, a versão acima é atualizada e pediremos novo
        aceite se necessário.
      </p>
    </section>

    <p class="text-sm text-ink-soft">
      Veja também a <RouterLink :to="{ name: 'privacy' }" class="font-semibold text-heading underline">Política de privacidade</RouterLink>.
    </p>
  </article>
</template>
