"""Pagamento de ingressos: reserva, cobrança, confirmação (webhook/consulta) e estorno.

Regras:
- ingresso pago nasce "pendente" e fica reservado por `payment_hold_minutes`; passado esse prazo a
  reserva é desfeita e a vaga volta ao estoque;
- quem confirma o pagamento é sempre a CONSULTA ao provedor (nunca o corpo do webhook), conferindo
  a referência e o valor: um webhook forjado não libera ingresso;
- estorno: o organizador/admin pode a qualquer momento; o participante até `refund_deadline_hours`
  antes do evento. O provedor é chamado primeiro: se falhar, nada muda aqui.
"""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    InvalidCouponError,
    PaymentNotAllowedError,
    PaymentProviderError,
    RegistrationNotCancellableError,
    RegistrationNotFoundError,
)
from app.models import Event, Payment, Registration, Ticket, User
from app.models.payment import FAILED, PAID, PENDING, REFUNDED
from app.services import notifications, payment_providers, plans
from app.services.events import check_can_manage


def _now() -> datetime:
    return datetime.now(UTC)


def hold_until(registration: Registration) -> datetime:
    return registration.created_at + timedelta(minutes=settings.payment_hold_minutes)


def release_expired(db: Session, ticket_id: int | None = None) -> int:
    """Desfaz reservas pendentes vencidas (devolve a vaga). Chame com a linha do ingresso travada
    ou na inicialização."""
    cutoff = _now() - timedelta(minutes=settings.payment_hold_minutes)
    query = (
        select(Registration, Ticket)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .where(
            Registration.paid_at.is_(None),
            Registration.created_at < cutoff,
            Ticket.value > 0,
        )
        .with_for_update(of=Ticket)
    )
    if ticket_id is not None:
        query = query.where(Ticket.id == ticket_id)
    rows = db.execute(query).all()
    for registration, ticket in rows:
        for payment in db.scalars(select(Payment).where(Payment.registration_id == registration.id)):
            payment.registration_id = None
            if payment.status == PENDING:
                payment.status = FAILED
        ticket.sold -= 1
        _restore_referral_credit(db, registration)
        db.delete(registration)
    db.flush()
    from app.services import waitlist

    for ticket in {t.id: t for _, t in rows}.values():
        waitlist.promote(db, ticket)  # a vaga devolvida vai para o próximo da fila
    return len(rows)


def own_pending(db: Session, user: User, registration_id: int) -> tuple[Registration, Ticket, Event]:
    row = db.execute(
        select(Registration, Ticket, Event)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .join(Event, Ticket.event_id == Event.id)
        .where(Registration.id == registration_id, Registration.user_id == user.id)
        .with_for_update(of=Registration)
    ).first()
    if row is None:
        raise RegistrationNotFoundError("Inscrição não encontrada")
    return tuple(row)


def start_payment(db: Session, user: User, registration_id: int) -> Payment | None:
    """Inicia a cobrança. Devolve None quando um cupom de 100% já deixou o ingresso pago."""
    from app.services import coupons
    from app.services.tickets import price_of

    registration, ticket, event = own_pending(db, user, registration_id)
    if registration.paid_at is not None or ticket.value <= 0:
        raise PaymentNotAllowedError("Esta inscrição já está paga")
    expires = hold_until(registration)
    if expires <= _now():
        raise PaymentNotAllowedError("A reserva expirou: faça a inscrição novamente")

    base_price = price_of(registration, ticket)
    amount = base_price
    if registration.coupon_id is not None:
        try:
            coupon = coupons.check_usable(db, registration.coupon, registration, event.id)
        except InvalidCouponError as exc:
            raise PaymentNotAllowedError(f"{exc}. Remova o cupom e tente de novo") from exc
        amount = coupons.discounted(base_price, coupon)
        if amount <= 0:  # 100% de desconto: não há o que cobrar, o ingresso já sai pago
            registration.paid_at = _now()
            registration.price_paid = Decimal(0)
            notifications.notify(
                db, user.id, "Inscrição confirmada",
                f"Você está inscrito em {event.title}. Seu QR code está em Meus ingressos.", "/me/registrations",
            )
            db.flush()
            return None

    # reaproveita a cobrança em aberto (o usuário pode voltar à página de pagamento)
    existing = db.scalar(
        select(Payment).where(Payment.registration_id == registration.id, Payment.status == PENDING)
    )
    if existing is not None and existing.checkout_url:
        return existing

    from app.services import referrals

    credit = referrals.available_credit(db, user.id)
    if credit is not None:
        amount -= min(credit.amount, amount)
        credit.consumed = True
        registration.referral_credit_id = credit.id
    if amount <= 0:  # o crédito cobriu o ingresso inteiro
        registration.paid_at = _now()
        registration.price_paid = Decimal(0)
        notifications.notify(
            db, user.id, "Inscrição confirmada",
            f"Você está inscrito em {event.title}. Seu QR code está em Meus ingressos.", "/me/registrations",
        )
        db.flush()
        return None

    payment = Payment(
        registration_id=registration.id,
        user_id=user.id,
        amount=amount,
        provider=settings.payment_provider,
    )
    db.add(payment)
    db.flush()
    checkout = payment_providers.get_provider().create_checkout(
        payment_id=payment.id,
        title=f"{event.title} - {ticket.name}",
        amount=payment.amount,
        payer_email=user.email,
        expires_at=expires,
    )
    payment.provider_ref = checkout.ref
    payment.checkout_url = checkout.url
    db.flush()
    return payment


def _mark_paid(db: Session, payment: Payment, provider_payment_id: str) -> None:
    payment.status = PAID
    payment.paid_at = _now()
    payment.provider_payment_id = provider_payment_id
    if payment.plan:
        plans.grant(db, payment)
        notifications.notify(db, payment.user_id, "Plano ativado", f"Seu plano {plans.PLANS[payment.plan].name} está ativo por {plans.DAYS} dias.", "/planos")
        db.flush()
        return
    registration = db.get(Registration, payment.registration_id) if payment.registration_id else None
    if registration is not None and registration.paid_at is None:
        registration.paid_at = payment.paid_at
        registration.price_paid = payment.amount
        notifications.notify(db, payment.user_id, "Pagamento confirmado", "Seu ingresso está liberado: abra Meus ingressos para ver o QR code.", "/me/registrations")
        from app.services import referrals

        referrals.reward_first_payment(db, payment.user_id)
    elif registration is None:
        # pagou depois de a reserva vencer: devolvemos o dinheiro em vez de ficar com ele sem ingresso
        try:
            payment_providers.get_provider().refund(provider_payment_id)
            payment.status = REFUNDED
            payment.refunded_at = _now()
        except PaymentProviderError:
            pass  # fica "pago" sem inscrição: aparece para o administrador resolver
    db.flush()


def apply_remote(db: Session, remote: payment_providers.RemotePayment) -> Payment | None:
    """Aplica o estado que o PROVEDOR informou (idempotente). Valor e referência são conferidos."""
    if not remote.external_reference.isdigit():
        return None
    payment = db.scalar(
        select(Payment).where(Payment.id == int(remote.external_reference)).with_for_update()
    )
    if payment is None or payment.provider != settings.payment_provider:
        return None
    if remote.amount != payment.amount:
        return None  # valor diferente do cobrado: ignora
    if remote.status == "approved" and payment.status in (PENDING, FAILED):  # FAILED: pagou depois de a reserva vencer
        _mark_paid(db, payment, remote.id)
    elif remote.status in ("refunded", "charged_back") and payment.status == PAID:
        payment.status = REFUNDED
        payment.refunded_at = _now()
        if payment.plan:
            plans.revoke(db, payment)
        registration = db.get(Registration, payment.registration_id) if payment.registration_id else None
        if registration is not None and registration.used_at is None:
            ticket = db.get(Ticket, registration.ticket_id)
            ticket.sold -= 1
            payment.registration_id = None
            _restore_referral_credit(db, registration)
            db.delete(registration)
            db.flush()
            from app.services import waitlist

            waitlist.promote(db, ticket)
        db.flush()
    elif remote.status in ("rejected", "cancelled") and payment.status == PENDING:
        payment.status = FAILED
        db.flush()
    return payment


def sync_from_provider(db: Session, user: User, registration_id: int) -> None:
    """Chamado ao voltar do checkout (e útil quando o webhook não alcança a API, como em localhost).

    Quem manda é o NOSSO registro: consultamos a order guardada na cobrança desta inscrição, e não
    um identificador vindo do navegador."""
    registration, _, _ = own_pending(db, user, registration_id)
    payment = db.scalar(
        select(Payment)
        .where(Payment.registration_id == registration_id, Payment.user_id == user.id, Payment.provider_ref.is_not(None))
        .order_by(Payment.id.desc())
    )
    if payment is None:
        raise PaymentNotAllowedError("Pagamento não encontrado para esta inscrição")
    apply_remote(db, payment_providers.get_provider().fetch(payment.provider_ref))
    db.refresh(registration)


def sync_plan_payment(db: Session, user: User) -> None:
    """Confirma a compra de plano mais recente do usuário consultando o provedor."""
    payment = db.scalar(
        select(Payment)
        .where(Payment.user_id == user.id, Payment.plan.is_not(None), Payment.provider_ref.is_not(None))
        .order_by(Payment.id.desc())
    )
    if payment is None:
        raise PaymentNotAllowedError("Pagamento não encontrado")
    apply_remote(db, payment_providers.get_provider().fetch(payment.provider_ref))


def handle_webhook(db: Session, provider_payment_id: str) -> None:
    remote = payment_providers.get_provider().fetch(provider_payment_id)
    apply_remote(db, remote)


def simulate_approval(db: Session, user: User, payment_id: int) -> Payment:
    """Só com o provedor de teste: aprova a cobrança como se o pagamento tivesse acontecido."""
    if settings.payment_provider != "fake":
        raise PaymentNotAllowedError("Simulação indisponível")
    payment = db.scalar(select(Payment).where(Payment.id == payment_id, Payment.user_id == user.id).with_for_update())
    if payment is None:
        raise RegistrationNotFoundError("Pagamento não encontrado")
    if payment.status == PENDING:
        _mark_paid(db, payment, f"fake-{payment.id}")
    return payment


def _restore_referral_credit(db: Session, registration: Registration) -> None:
    if registration.referral_credit_id is None:
        return
    from app.models import ReferralCredit

    credit = db.get(ReferralCredit, registration.referral_credit_id)
    if credit is not None:
        credit.consumed = False


def refund_registration(db: Session, actor: User, registration_id: int) -> None:
    """Estorna e cancela uma inscrição paga (ou só cancela, se for grátis)."""
    row = db.execute(
        select(Registration, Ticket, Event)
        .join(Ticket, Registration.ticket_id == Ticket.id)
        .join(Event, Ticket.event_id == Event.id)
        .where(Registration.id == registration_id)
        .with_for_update(of=Registration)
    ).first()
    if row is None:
        raise RegistrationNotFoundError("Inscrição não encontrada")
    registration, ticket, event = row
    own = registration.user_id == actor.id
    if not own:
        try:
            check_can_manage(actor, event)
        except Exception as exc:  # de outra pessoa = "não encontrada"
            raise RegistrationNotFoundError("Inscrição não encontrada") from exc
    if registration.used_at is not None:
        raise RegistrationNotCancellableError("Ingresso já utilizado")
    if own and event.starts_at - _now() < timedelta(hours=settings.refund_deadline_hours):
        raise RegistrationNotCancellableError(
            f"O cancelamento com estorno vai até {settings.refund_deadline_hours} h antes do evento"
        )

    payment = db.scalar(
        select(Payment).where(Payment.registration_id == registration.id, Payment.status == PAID)
    )
    if registration.paid_at is not None and (registration.price_paid or 0) > 0:
        if payment is None or not payment.provider_payment_id:
            raise RegistrationNotCancellableError("Pagamento não localizado: peça o estorno ao suporte")
        payment_providers.get_provider().refund(payment.provider_payment_id)  # falhou = nada muda
        payment.status = REFUNDED
        payment.refunded_at = _now()
        notifications.notify(
            db, registration.user_id, "Ingresso estornado",
            f"A inscrição em {event.title} foi cancelada e o valor será devolvido pelo meio de pagamento.",
            "/me/registrations",
        )
    if payment is not None:
        payment.registration_id = None
    locked = db.scalar(select(Ticket).where(Ticket.id == ticket.id).with_for_update())
    locked.sold -= 1
    _restore_referral_credit(db, registration)
    db.delete(registration)
    db.flush()
    from app.services import waitlist

    waitlist.promote(db, locked)
