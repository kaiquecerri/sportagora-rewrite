class AppError(Exception):
    """Base de todas as exceções."""

class InvalidTokenError(AppError):
    """Token ausente, mal informado, adulterado ou expirado."""

class EmailAlreadyRegisteredError(AppError):
    """Já existe uma conta com este e-mail."""

class InvalidCredentialsError(AppError):
    """E-mail ou senha incorretos, ou conta inativa."""


class SportNotFoundError(AppError):
    """O esporte informado não existe."""


class EventNotFoundError(AppError):
    """Evento inexistente ou desativado."""


class NotEventOwnerError(AppError):
    """O usuário não é o dono do evento nem administrador."""


class EventAlreadyStartedError(AppError):
    """O evento já começou e não pode mais ser editado."""


class InvalidEventDatesError(AppError):
    """Datas do evento inconsistentes (fim antes do início)."""


class TicketNotFoundError(AppError):
    """Ingresso inexistente (ou de evento desativado)."""


class EventClosedError(AppError):
    """O evento já terminou: não aceita novos ingressos nem inscrições."""


class AlreadyRegisteredError(AppError):
    """A pessoa já tem inscrição neste evento."""


class NotSoldOutError(AppError):
    """Ainda há vagas: não precisa de lista de espera."""


class AlreadyWaitingError(AppError):
    """A pessoa já está na lista de espera deste ingresso."""


class SoldOutError(AppError):
    """Ingressos esgotados."""


class InvalidTicketQuantityError(AppError):
    """A nova quantidade é menor que a já vendida."""


class RegistrationNotFoundError(AppError):
    """Inscrição inexistente (ou de outra pessoa)."""


class PaymentProviderError(AppError):
    """O provedor de pagamento recusou ou não respondeu."""


class PaymentNotAllowedError(AppError):
    """Esta inscrição não precisa (ou não pode mais) de pagamento."""


class ReportNotFoundError(AppError):
    """Denúncia inexistente."""


class AlreadyReportedError(AppError):
    """A pessoa já denunciou este evento."""


class OwnEventReportError(AppError):
    """Ninguém denuncia o próprio evento."""


class PlanLimitError(AppError):
    """O plano atual não permite mais eventos ativos."""


class PlanNotFoundError(AppError):
    """Plano inexistente (ou gratuito, que não se compra)."""


class PlaceNotFoundError(AppError):
    """Local inexistente."""


class TicketNotPaidError(AppError):
    """O ingresso existe, mas o pagamento ainda não foi confirmado."""


class TicketAlreadyUsedError(AppError):
    """O ingresso já foi validado na portaria."""


class RegistrationNotCancellableError(AppError):
    """Inscrição já usada, paga ou de evento que já começou."""


class InvalidImageError(AppError):
    """O arquivo enviado não é uma imagem JPEG, PNG ou WebP válida."""


class ImageTooLargeError(AppError):
    """A imagem passa do tamanho máximo permitido."""


class EmailNotVerifiedError(AppError):
    """Senha correta, mas o e-mail da conta ainda não foi confirmado."""


class TooManyAttemptsError(AppError):
    """Limite de tentativas excedido; tente de novo depois de `retry_after` segundos."""

    def __init__(self, retry_after: int):
        super().__init__("Muitas tentativas")
        self.retry_after = retry_after


class WeakPasswordError(AppError):
    """Senha fraca ou parecida com os dados da conta (a mensagem explica o motivo)."""


class InvalidLinkError(AppError):
    """Link de e-mail inexistente, já usado ou expirado."""


class UserNotFoundError(AppError):
    """Usuário inexistente (ou já excluído)."""


class LastAdminError(AppError):
    """O único administrador tentou excluir a própria conta."""


class AdminSelfActionError(AppError):
    """O administrador tentou rebaixar, desativar ou excluir a própria conta."""


class SportNameTakenError(AppError):
    """Já existe um esporte com este nome."""


class SportInUseError(AppError):
    """O esporte tem eventos e não pode ser excluído."""


class ReviewNotAllowedError(AppError):
    """Só quem compareceu (check-in feito) a um evento já encerrado pode avaliá-lo."""


class InvalidCouponError(AppError):
    """Cupom inexistente, de outro evento, vencido, esgotado ou desativado."""


class CouponExistsError(AppError):
    """Já existe um cupom com este código neste evento."""


class PayoutNotAllowedError(AppError):
    """Repasse acima do saldo, antes da liberação ou para evento sem valor a receber."""


class CouponNotFoundError(AppError):
    """Cupom inexistente."""


class TransferNotAllowedError(AppError):
    """Ingresso não pago, já usado, evento já começado, destinatário sem conta ou já inscrito."""


class InvalidBatchesError(AppError):
    """Lotes inválidos: soma diferente da quantidade do ingresso, ou já tem venda."""


class SavedSearchLimitError(AppError):
    """Já tem o máximo de buscas salvas."""


class SavedSearchNotFoundError(AppError):
    """Busca salva inexistente ou de outra pessoa."""


class QuestionNotFoundError(AppError):
    """Pergunta inexistente ou de outro evento."""


class QuestionAlreadyAnsweredError(AppError):
    """Pergunta já respondida."""


class PhotoNotAllowedError(AppError):
    """Só quem fez check-in (ou o organizador) envia fotos, e só depois que o evento começou."""


class ExtraNotFoundError(AppError):
    """Patrocinador ou foto inexistente."""
