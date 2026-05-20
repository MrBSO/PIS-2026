from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, Column, String, Integer, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

app = FastAPI(title="Auditorium Service")

DATABASE_URL = "postgresql://user:pass@postgres_auditoriums:5432/auditoriums"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class AuditoriumModel(Base):
    __tablename__ = "auditoriums"
    id = Column(String(50), primary_key=True)
    building = Column(String(50), nullable=False)
    floor = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)
    has_projector = Column(Boolean, default=False)

Base.metadata.create_all(engine)

@app.get("/api/auditoriums")
def list_auditoriums(building: str = None, min_capacity: int = None):
    session = SessionLocal()
    query = session.query(AuditoriumModel)
    
    if building:
        query = query.filter(AuditoriumModel.building == building)
    if min_capacity:
        query = query.filter(AuditoriumModel.capacity >= min_capacity)
    
    result = query.all()
    session.close()
    
    return [{
        "id": a.id,
        "building": a.building,
        "floor": a.floor,
        "capacity": a.capacity,
        "has_projector": a.has_projector
    } for a in result]

@app.get("/api/auditoriums/{auditorium_id}")
def get_auditorium(auditorium_id: str):
    session = SessionLocal()
    auditorium = session.query(AuditoriumModel).filter_by(id=auditorium_id).first()
    session.close()
    
    if not auditorium:
        raise HTTPException(404, "Auditorium not found")
    
    return {
        "id": auditorium.id,
        "building": auditorium.building,
        "floor": auditorium.floor,
        "capacity": auditorium.capacity,
        "has_projector": auditorium.has_projector
    }

@app.post("/api/auditoriums")
def create_auditorium(auditorium_id: str, building: str, floor: int, capacity: int, has_projector: bool = False):
    session = SessionLocal()
    auditorium = AuditoriumModel(
        id=auditorium_id,
        building=building,
        floor=floor,
        capacity=capacity,
        has_projector=has_projector
    )
    session.add(auditorium)
    session.commit()
    session.close()
    
    return {"id": auditorium_id, "status": "created"}

@app.get("/health")
def health():
    return {"status": "ok"}