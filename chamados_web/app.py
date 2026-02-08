from datetime import datetime
from pathlib import Path

from flask import Flask, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename

from models import Approval, Ticket, db
from notifiers import notify


UPLOAD_FOLDER = Path(__file__).parent / "uploads"
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "doc", "docx", "xls", "xlsx", "txt"}


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///chamados.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.route("/")
    def index():
        tickets = Ticket.query.order_by(Ticket.created_at.desc()).all()
        return render_template("index.html", tickets=tickets)

    @app.route("/tickets/new", methods=["GET", "POST"])
    def new_ticket():
        if request.method == "POST":
            requester_name = request.form["requester_name"].strip()
            requester_department = request.form["requester_department"].strip()
            requester_email = request.form.get("requester_email") or None
            description = request.form["description"].strip()
            approver_one = request.form["approver_one"].strip()
            approver_two = request.form["approver_two"].strip()
            due_date_raw = request.form.get("due_date")
            due_date = datetime.strptime(due_date_raw, "%Y-%m-%d").date() if due_date_raw else None

            attachments = request.files.getlist("attachments")
            saved_names = []
            for attachment in attachments:
                if not attachment or not attachment.filename:
                    continue
                filename = secure_filename(attachment.filename)
                if "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS:
                    attachment.save(UPLOAD_FOLDER / filename)
                    saved_names.append(filename)

            ticket = Ticket(
                requester_name=requester_name,
                requester_department=requester_department,
                requester_email=requester_email,
                description=description,
                attachment_names=";".join(saved_names),
                approver_one=approver_one,
                approver_two=approver_two,
                due_date=due_date,
            )
            db.session.add(ticket)
            db.session.commit()

            notify(
                channel="Teams/Email",
                subject="Novo chamado aguardando aprovacao",
                message=f"Chamado #{ticket.id} criado por {ticket.requester_name}.",
                recipients=[ticket.approver_one, ticket.approver_two],
            )
            return redirect(url_for("ticket_detail", ticket_id=ticket.id))

        return render_template("new_ticket.html")

    @app.route("/tickets/<int:ticket_id>")
    def ticket_detail(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        approvals = Approval.query.filter_by(ticket_id=ticket.id).all()
        return render_template("ticket_detail.html", ticket=ticket, approvals=approvals)

    @app.route("/tickets/<int:ticket_id>/approve", methods=["POST"])
    def approve_ticket(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        approver_name = request.form["approver_name"].strip()
        decision = request.form["decision"].strip()
        comment = request.form.get("comment")

        approval = Approval(
            ticket_id=ticket.id,
            approver_name=approver_name,
            decision=decision,
            comment=comment,
        )
        db.session.add(approval)
        db.session.commit()

        approvals = Approval.query.filter_by(ticket_id=ticket.id).all()
        approved_count = sum(1 for item in approvals if item.decision == "Aprovado")
        rejected_count = sum(1 for item in approvals if item.decision == "Reprovado")

        if rejected_count > 0:
            ticket.status = "Reprovado"
        elif approved_count >= ticket.approvals_required():
            ticket.status = "Aprovado"
        else:
            ticket.status = "Aguardando aprovacao"

        db.session.commit()

        notify(
            channel="Teams/Email",
            subject=f"Decisao do aprovador ({decision})",
            message=f"Chamado #{ticket.id} recebeu decisao de {approver_name}.",
            recipients=[ticket.requester_name],
        )

        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.route("/tickets/<int:ticket_id>/start", methods=["POST"])
    def start_ticket(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        ticket.status = "Em atendimento"
        ticket.started_at = datetime.utcnow()
        db.session.commit()

        notify(
            channel="Teams/Email",
            subject="Atendimento iniciado",
            message=f"Chamado #{ticket.id} esta em atendimento.",
            recipients=[ticket.requester_name],
        )
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.route("/tickets/<int:ticket_id>/finish", methods=["POST"])
    def finish_ticket(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        ticket.status = "Aguardando confirmacao do solicitante"
        ticket.finished_at = datetime.utcnow()
        db.session.commit()

        notify(
            channel="Teams/Email",
            subject="Atendimento finalizado",
            message=f"Chamado #{ticket.id} finalizado, aguardando confirmacao.",
            recipients=[ticket.requester_name],
        )
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.route("/tickets/<int:ticket_id>/requester-approve", methods=["POST"])
    def requester_approve(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        ticket.status = "Concluido"
        ticket.requester_feedback = request.form.get("feedback")
        db.session.commit()

        notify(
            channel="Teams/Email",
            subject="Chamado aprovado pelo solicitante",
            message=f"Chamado #{ticket.id} concluido com sucesso.",
            recipients=[ticket.approver_one, ticket.approver_two],
        )
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.route("/tickets/<int:ticket_id>/requester-reject", methods=["POST"])
    def requester_reject(ticket_id):
        ticket = Ticket.query.get_or_404(ticket_id)
        ticket.status = "Necessita ajustes"
        ticket.requester_feedback = request.form.get("feedback")
        db.session.commit()

        notify(
            channel="Teams/Email",
            subject="Chamado devolvido para ajustes",
            message=f"Chamado #{ticket.id} devolvido. Motivo: {ticket.requester_feedback}",
            recipients=[ticket.approver_one, ticket.approver_two],
        )
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.route("/reports")
    def reports():
        tickets = Ticket.query.order_by(Ticket.created_at.desc()).all()
        return render_template("report.html", tickets=tickets)

    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000, debug=True)
