# Sistema de chamados (demo)

Este prototipo implementa um fluxo basico de chamados com aprovacao dupla, notificacoes simuladas e relatorios.
Foi pensado para rodar em intranet e pode ser conectado a Oracle, SharePoint ou planilhas futuramente.

## Recursos
- Cadastro de chamados com anexos
- Dois aprovadores com decisao (aprovado/reprovado)
- Status do atendimento (em atendimento, finalizado, ajustes, concluido)
- Relatorio consolidado
- Notificacoes simuladas (Teams/Email) via log

## Como executar
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Acesse `http://localhost:5000`.

## Proximos passos sugeridos
- Integrar Microsoft Teams via webhook ou Microsoft Graph
- Enviar e-mails via SMTP corporativo
- Conectar com Oracle usando SQLAlchemy + cx_Oracle
- Armazenar anexos em SharePoint ou object storage
