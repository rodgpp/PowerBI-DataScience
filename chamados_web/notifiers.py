from datetime import datetime


def notify(channel, subject, message, recipients):
    timestamp = datetime.utcnow().isoformat()
    recipients_text = ", ".join(recipients) if recipients else "(sem destinatarios)"
    log_line = (
        f"[{timestamp}] Canal={channel} Destinatarios={recipients_text} "
        f"Assunto={subject} Mensagem={message}"
    )
    print(log_line)
