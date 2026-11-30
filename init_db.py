from db import Base, engine

Base.metadata.create_all(bind=engine)
print("Database tables ready")
