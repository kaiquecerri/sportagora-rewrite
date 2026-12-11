<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { RouterLink } from 'vue-router'
</script>

<template>
  <article class="mx-auto max-w-3xl space-y-6 leading-relaxed text-ink">
    <header>
      <h1 class="text-3xl font-extrabold text-heading">{{ tt('Política de privacidade') }}</h1>
      <p class="mt-1 text-sm text-ink-mute">{{ tt('Versão 2026-12 · Lei Geral de Proteção de Dados (LGPD)') }}</p>
    </header>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('1. Quais dados coletamos') }}</h2>
      <ul class="list-disc space-y-1 pl-6">
        <li><strong>{{ tt('Cadastro:') }}</strong> {{ tt('nome, e-mail, data de nascimento e senha (guardada apenas como hash irreversível).') }}</li>
        <li><strong>{{ tt('Perfil:') }}</strong> {{ tt('foto e banner, se você enviar.') }}</li>
        <li><strong>{{ tt('Uso:') }}</strong> {{ tt('eventos que você cria e inscrições que você faz.') }}</li>
        <li><strong>{{ tt('Segurança:') }}</strong> {{ tt('registros de tentativas de login e do endereço IP, para impedir ataques de força bruta.') }}</li>
        <li><strong>{{ tt('Consentimento:') }}</strong> {{ tt('quando e qual versão destes documentos você aceitou.') }}</li>
      </ul>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('2. Para que usamos') }}</h2>
      <p>
        {{ tt('Para criar e proteger sua conta, permitir inscrições em eventos, enviar e-mails do serviço (confirmação de cadastro, recuperação de senha, avisos de segurança) e cumprir obrigações legais. Não vendemos seus dados e não enviamos propaganda.') }}
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('3. Base legal') }}</h2>
      <p>
        {{ tt('Execução do serviço que você solicitou ao criar a conta, legítimo interesse na segurança da plataforma e, quando aplicável, seu consentimento.') }}
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('4. Com quem compartilhamos') }}</h2>
      <p>
        {{ tt('O nome de quem organiza um evento aparece publicamente na página dele. Quem organiza vê o necessário sobre os inscritos. Usamos provedores de infraestrutura e de envio de e-mail apenas para operar o serviço.') }}
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('5. Por quanto tempo guardamos') }}</h2>
      <p>
        {{ tt('Enquanto sua conta existir. Ao excluí-la, apagamos seus dados pessoais; ficam apenas registros anônimos de inscrições pagas ou já utilizadas, necessários ao histórico financeiro dos eventos.') }}
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('6. Seus direitos') }}</h2>
      <p>
        {{ tt('Você pode confirmar que tratamos seus dados, corrigi-los, baixar uma cópia, e excluir sua conta. Tudo isso está no seu') }} <RouterLink :to="{ name: 'profile' }" class="font-semibold text-heading underline">{{ tt('perfil') }}</RouterLink>{{ tt(', em "Seus dados e privacidade".') }}
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('7. Segurança') }}</h2>
      <p>
        {{ tt('Senhas com hash forte, comunicação criptografada (HTTPS), confirmação de e-mail, bloqueio temporário após tentativas de login repetidas e links de uso único para recuperar a senha.') }}
      </p>
    </section>

    <section class="space-y-2">
      <h2 class="text-xl font-bold text-heading">{{ tt('8. Menores de idade') }}</h2>
      <p>{{ tt('O uso é permitido a partir dos 14 anos. Não coletamos dados de quem tenha menos que isso.') }}</p>
    </section>

    <p class="text-sm text-ink-soft">
      {{ tt('Veja também os') }} <RouterLink :to="{ name: 'terms' }" class="font-semibold text-heading underline">{{ tt('Termos de uso') }}</RouterLink>.
    </p>
  </article>
</template>
