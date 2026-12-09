"""Regras de senha: tamanho, senhas comuns e dados pessoais. Levanta ValueError com mensagem em português."""

MIN_LENGTH = 8

COMMON = {
    "12345678", "123456789", "1234567890", "12345678910", "11111111", "00000000", "12341234", "87654321",
    "password", "password1", "password123", "passw0rd", "qwertyui", "qwerty123", "qwertyuiop", "asdfghjk",
    "abc12345", "abcd1234", "iloveyou", "admin123", "administrador", "letmein1", "welcome1", "monkey123",
    "senha123", "senha1234", "senha12345", "senhasenha", "minhasenha", "mudar123", "brasil123", "brasileiro",
    "corinthians", "palmeiras", "flamengo1", "saopaulo1", "santos123", "futebol123", "futebol10", "sportagora",
    "sportagora123", "123mudar", "teste123", "teste1234", "usuario123", "meunome123", "amoreterno", "te amo123",
}


def check_strength(password: str, *, email: str | None = None, name: str | None = None) -> None:
    if len(password) < MIN_LENGTH:
        raise ValueError(f"A senha precisa ter pelo menos {MIN_LENGTH} caracteres")
    lowered = password.lower().strip()
    if lowered in COMMON or len(set(lowered)) < 4:
        raise ValueError("Essa senha é muito comum ou previsível. Escolha outra")
    if email:
        local = email.split("@")[0].lower()
        if lowered == email.lower() or (len(local) >= 4 and local in lowered and len(lowered) <= len(local) + 4):
            raise ValueError("A senha não pode ser parecida com o seu e-mail")
    if name and len(name.strip()) >= 4 and lowered == name.strip().lower():
        raise ValueError("A senha não pode ser igual ao seu nome")
