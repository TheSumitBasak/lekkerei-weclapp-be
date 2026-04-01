from pydantic import BaseModel

class AccessBase(BaseModel):
    name: str

class AccessInDB(AccessBase):
    id: int
    url: str

    class Config:
        from_attributes = True