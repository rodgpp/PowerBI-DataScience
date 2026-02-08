from datetime import datetime

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    requester_name = db.Column(db.String(120), nullable=False)
    requester_department = db.Column(db.String(120), nullable=False)
    requester_email = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=False)
    attachment_names = db.Column(db.Text, nullable=True)
    approver_one = db.Column(db.String(120), nullable=False)
    approver_two = db.Column(db.String(120), nullable=False)
    due_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(60), nullable=False, default="Aguardando aprovacao")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    started_at = db.Column(db.DateTime, nullable=True)
    finished_at = db.Column(db.DateTime, nullable=True)
    requester_feedback = db.Column(db.Text, nullable=True)

    def attachments_list(self):
        if not self.attachment_names:
            return []
        return [name for name in self.attachment_names.split(";") if name]

    def approvals_required(self):
        return 2


class Approval(db.Model):
    __tablename__ = "approvals"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    approver_name = db.Column(db.String(120), nullable=False)
    decision = db.Column(db.String(40), nullable=False)
    comment = db.Column(db.Text, nullable=True)
    decided_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    ticket = db.relationship("Ticket", backref=db.backref("approvals", lazy=True))
