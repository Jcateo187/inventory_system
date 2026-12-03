import pydantic
import reflex as rx

if not hasattr(rx, "Base"):
    class Base(pydantic.BaseModel):
        pass
    rx.Base = Base
