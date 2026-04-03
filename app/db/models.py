from sqlalchemy import Column, Integer, String, Text, ForeignKey, Float, DateTime, JSON
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    contracts = relationship("Contract", back_populates="owner", cascade="all, delete-orphan")


class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    filename = Column(String(512), nullable=False)
    file_path = Column(String(1024), nullable=False)
    raw_text = Column(Text)
    structured_json = Column(JSON)
    page_count = Column(Integer)
    status = Column(String(50), default="uploaded")  # uploaded, parsing, extracting, scoring, complete, failed
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="contracts")
    clauses = relationship("Clause", back_populates="contract", cascade="all, delete-orphan")
    risk_reports = relationship("RiskReport", back_populates="contract", cascade="all, delete-orphan")


class Clause(Base):
    __tablename__ = "clauses"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"))
    clause_type = Column(String(100), index=True)
    heading = Column(String(512))
    content = Column(Text, nullable=False)
    classification_confidence = Column(Float)
    metadata_tags = Column(JSON)
    section_index = Column(Integer)

    contract = relationship("Contract", back_populates="clauses")
    reports = relationship("RiskReport", back_populates="clause", cascade="all, delete-orphan")


class RiskReport(Base):
    __tablename__ = "risk_reports"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"))
    clause_id = Column(Integer, ForeignKey("clauses.id", ondelete="CASCADE"))
    risk_level = Column(String(50), index=True)
    risk_explanation = Column(Text)
    counter_proposal = Column(Text)
    deviation_score = Column(Float)
    fair_clause_reference = Column(Text)
    arabic_translation = Column(Text)
    mena_compliance_note = Column(Text)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())

    contract = relationship("Contract", back_populates="risk_reports")
    clause = relationship("Clause", back_populates="reports")


class ApprovedClause(Base):
    __tablename__ = "approved_clauses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    clause_category = Column(String(100), index=True)
    clause_text = Column(Text, nullable=False)
    embedding = Column(JSON)  # Stores the embedding vector as a JSON list
    approved_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", backref="approved_clauses")
